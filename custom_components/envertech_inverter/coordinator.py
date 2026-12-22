"""Coordinator streaming Envertech inverter data over local TCP."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .command import exchange, split_frames
from .earnings import price_per_kwh
from .panels import panel_indices, panel_value
from .power import code_for_watts, watts_for_code
from .protocol import (
    CONTROL_ACK,
    CONTROL_POWER_CONTROL,
    DATA_CODES,
    ack_limit_code,
    build_inverter_break_command,
    build_inverter_powercontrol_command,
    build_inverter_request,
    build_inverter_status_request,
    parse_inverter_response,
    status_limit_code,
)
from .stream import run_with_reconnect, stream_inverter
from .const import (
    CONF_POLL_INTERVAL,
    CONF_PRICE_PER_KWH,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_PRICE_PER_KWH,
)

_LOGGER = logging.getLogger(__name__)

STALE_PACKET_LIMIT = 3


class InverterSocketCoordinator(DataUpdateCoordinator[dict]):
    """Keep a TCP stream to the inverter alive and push updates to entities."""

    def __init__(self, hass: HomeAssistant, ip: str, port: int, sn: str) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"envertech_inverter_{sn}",
            update_interval=None,
        )
        self.ip = ip
        self.port = port
        self.sn = sn
        self.data: dict = {}
        self.data_revision = 0
        self.number_of_panels = 0
        self.connected = False
        self.last_error: str | None = None
        self.last_loss: datetime | None = None
        self.reconnect_count = 0
        self.poll_interval = DEFAULT_POLL_INTERVAL
        self.price = DEFAULT_PRICE_PER_KWH
        self._entry: ConfigEntry | None = None
        self._stream_task: asyncio.Task | None = None
        self._stale_counters: dict[str, int] = {}
        self.power_limit: int | None = None
        self._power_limit_code: int | None = None
        self._command_lock = asyncio.Lock()
        self._limit_task: asyncio.Task | None = None
        # Last energy counter per input, and in how many packets it was seen.
        self._panel_energy: dict[int, tuple[float, int]] = {}

    async def _async_update_data(self) -> dict:
        """Return latest cached stream data for coordinator consumers."""
        return self.data

    @callback
    def async_start(self, entry: ConfigEntry) -> None:
        """Start the (self-reconnecting) stream as an entry background task.

        Using the entry's background task ensures Home Assistant cancels it on
        unload and on shutdown.
        """
        self._entry = entry
        self.poll_interval = int(
            entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)
        )
        self.price = price_per_kwh(
            entry.options.get(CONF_PRICE_PER_KWH, DEFAULT_PRICE_PER_KWH)
        )
        if self._stream_task and not self._stream_task.done():
            return
        self._stream_task = entry.async_create_background_task(
            self.hass,
            self._async_run(),
            f"envertech_inverter_stream_{self.sn}",
        )

    @callback
    def async_set_poll_interval(self, interval: int) -> None:
        """Apply a new poll interval and restart the stream with it.

        Called from the options flow. Cancels the running stream task and
        starts a fresh one so the new interval takes effect immediately.
        """
        interval = int(interval)
        # Saving the electricity price comes through here as well. Restarting
        # the socket for an unchanged interval drops the live stream.
        if (
            interval == self.poll_interval
            and self._stream_task is not None
            and not self._stream_task.done()
        ):
            return
        self.poll_interval = interval
        entry = self._entry
        task, self._stream_task = self._stream_task, None
        if task and not task.done():
            task.cancel()
        if entry is not None:
            self._stream_task = entry.async_create_background_task(
                self.hass,
                self._async_run(),
                f"envertech_inverter_stream_{self.sn}",
            )

    @callback
    def async_set_price(self, price: object) -> None:
        """Apply a new electricity price and push it to the earnings entities.

        Called from the options-flow update listener. The price is read back
        from the raw option value, so a bad or missing entry option never
        reaches an entity as a number and cannot make the earnings look wrong.
        """
        self.price = price_per_kwh(price)
        self.async_update_listeners()

    async def async_set_power_limit(self, watts: int | None) -> bool:
        """Ask the inverter to use ``watts`` as its output cap.

        Uses a short-lived socket (see :mod:`.command`) so the live-data stream
        keeps running undisturbed. The inverter acknowledges the write with the
        same opcode, echoing the applied code, so the result is verified rather
        than assumed. Returns ``True`` only when the inverter confirms the
        exact value; on failure the previous limit stays in effect.
        """
        code = (
            code_for_watts(watts, self._firmware(), self._serial())
            if watts is not None
            else None
        )
        if code is None:
            return False
        request = build_inverter_powercontrol_command(self.sn, code)
        if not request:
            return False

        async with self._command_lock:
            frame = await exchange(
                self.ip,
                self.port,
                request,
                CONTROL_POWER_CONTROL,
                skip_codes=(*DATA_CODES, CONTROL_ACK),
            )
        confirmed = ack_limit_code(frame or [])
        if confirmed is not None and confirmed == code:
            self._apply_limit_code(confirmed)
            self.async_update_listeners()
            return True
        return False

    async def async_read_power_limit(self) -> int | None:
        """Read the current output cap from the inverter.

        The status request is answered on a fresh connection with a status
        frame carrying the watt code; the live-data socket is never touched.
        The result is returned and cached so the select entity can offer it as
        the current choice. ``None`` means the inverter did not answer.
        """
        request = build_inverter_status_request(self.sn)
        if not request:
            return None
        async with self._command_lock:
            frame = await exchange(
                self.ip,
                self.port,
                request,
                CONTROL_ACK,
                skip_codes=DATA_CODES,
            )
        code = status_limit_code(frame or [])
        if code is not None:
            self._apply_limit_code(code)
            self.async_update_listeners()
        elif frame is None:
            _LOGGER.warning(
                "Inverter %s did not answer the power-limit status read",
                self.sn,
            )
        return self.power_limit

    async def async_shutdown(self) -> None:
        """Stop the background stream."""
        task, self._stream_task = self._stream_task, None
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self.connected = False
        parent_shutdown = getattr(super(), "async_shutdown", None)
        if parent_shutdown is not None:
            await parent_shutdown()

    def _open_stream(self):
        return stream_inverter(
            self.ip,
            self.port,
            self.sn,
            build_request=build_inverter_request,
            build_break=build_inverter_break_command,
            parse=lambda raw: parse_inverter_response(raw, self.sn),
            split=split_frames,
            interval=self.poll_interval,
        )

    async def _async_run(self) -> None:
        await run_with_reconnect(
            self._open_stream,
            on_data=self._handle_data,
            on_disconnect=self._handle_disconnect,
            name=f"Envertech inverter {self.sn} ({self.ip}:{self.port})",
        )

    @callback
    def _handle_data(self, update: dict) -> None:
        # One counter per received packet. Derived entities fold a lifetime
        # reading in exactly once per packet, so a state read that happens
        # twice for the same packet cannot move a rollback streak.
        self.data_revision = getattr(self, "data_revision", 0) + 1
        update = self._with_missing_energy(update)
        for key, val in update.items():
            self.data[key] = round(val, 2) if isinstance(val, float) else val
            self._stale_counters[key] = 0
        for key in [k for k, n in self._stale_counters.items() if k not in update]:
            self._stale_counters[key] += 1
            if self._stale_counters[key] >= STALE_PACKET_LIMIT:
                del self._stale_counters[key]
                self.data.pop(key, None)
        self.number_of_panels = len(panel_indices(self.data))
        just_connected = not self.connected
        self.connected = True
        self.last_error = None
        if just_connected and self.power_limit is None:
            self._schedule_limit_read()
        self._reread_power_limit()
        self.async_set_updated_data(self.data)

    def _with_missing_energy(self, update: dict) -> dict:
        """Keep the lifetime total steady while an input is not reported.

        The total is the sum over the inputs in one packet. An input that drops
        out for a moment would lower it by that input's whole lifetime energy.
        Home Assistant reads that as a counter reset and books the energy a
        second time once the input is back. Only an input seen in several
        packets is held, so one corrupt packet cannot stick to the total.
        """
        if "total_energy" not in update:
            return update
        present = panel_indices(update)
        for index in present:
            energy = panel_value(update, index, "energy")
            if isinstance(energy, (int, float)):
                seen = self._panel_energy.get(index, (0.0, 0))[1]
                self._panel_energy[index] = (float(energy), seen + 1)
        held = sum(
            energy
            for index, (energy, seen) in self._panel_energy.items()
            if index not in present and seen >= STALE_PACKET_LIMIT
        )
        if not held:
            return update
        return {**update, "total_energy": round(update["total_energy"] + held, 2)}

    @callback
    def _schedule_limit_read(self) -> None:
        """Read the power limit in the background once the inverter is there.

        The read may need minutes, and an inverter that was asleep when Home
        Assistant started has to be asked again after sunrise.
        """
        if self._entry is None or (self._limit_task and not self._limit_task.done()):
            return
        self._limit_task = self._entry.async_create_background_task(
            self.hass,
            self.async_read_power_limit(),
            f"envertech_inverter_limit_{self.sn}",
        )

    def _firmware(self) -> str | None:
        """Firmware string from the live stream, once a data frame has arrived."""
        version = self.data.get("firmware_version")
        return version if isinstance(version, str) else None

    def _serial(self) -> str | None:
        """Serial from the config entry. It is known before the first frame."""
        serial = getattr(self, "sn", None)
        return serial if isinstance(serial, str) else None

    def _apply_limit_code(self, code: int) -> None:
        """Store the wire code and the watts it means on the active table."""
        self._power_limit_code = int(code)
        watts = watts_for_code(self._power_limit_code, self._firmware(), self._serial())
        if watts is not None:
            self.power_limit = watts

    def _reread_power_limit(self) -> None:
        """Decode the stored code again when the profile can change.

        The serial is known from setup, so a matching serial already picks the
        table before the first data frame. Firmware only changes the reading
        when the serial has no table of its own.
        """
        code = getattr(self, "_power_limit_code", None)
        if code is None:
            return
        watts = watts_for_code(code, self._firmware(), self._serial())
        if watts is not None:
            self.power_limit = watts

    @callback
    def _handle_disconnect(self, error: BaseException | None) -> None:
        self.last_error = f"{type(error).__name__}: {error}" if error else None
        if self.connected:
            self.connected = False
            self.last_loss = dt_util.utcnow()
            self.reconnect_count += 1
            self.async_update_listeners()
