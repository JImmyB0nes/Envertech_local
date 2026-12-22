"""Config flow for Envertech Local."""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import network
from homeassistant.const import CONF_IP_ADDRESS, CONF_PORT, CONF_UNIQUE_ID
from homeassistant.data_entry_flow import FlowResult

from .command import exchange, split_frames
from .const import (
    CONF_POLL_INTERVAL,
    CONF_PRICE_PER_KWH,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_PORT,
    DEFAULT_PRICE_PER_KWH,
    DISCOVERY_TIMEOUT,
    INTEGRATION_NAME,
    POLL_INTERVAL_CHOICES,
    DOMAIN,
)
from .discovery import discover_devices
from .protocol import (
    CONTROL_ACK,
    DATA_CODES,
    build_inverter_break_command,
    build_inverter_request,
    build_inverter_status_request,
    frame_serial,
    parse_inverter_response,
)
from .stream import stream_inverter
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorMode,
)

_LOGGER = logging.getLogger(__name__)


def _currency_unit(flow: config_entries.OptionsFlow) -> str:
    """Home Assistant currency, written as a price per kWh."""
    hass = getattr(flow, "hass", None)
    config = getattr(hass, "config", None)
    currency = getattr(config, "currency", None)
    if isinstance(currency, str) and currency.strip():
        return f"{currency.strip()}/kWh"
    return "kWh"


def _poll_choice(value: object) -> str:
    """Stored poll interval as one of the dropdown values."""
    try:
        choice = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        choice = DEFAULT_POLL_INTERVAL
    if choice not in POLL_INTERVAL_CHOICES:
        choice = DEFAULT_POLL_INTERVAL
    return str(choice)


class InverterMonitorOptionsFlow(config_entries.OptionsFlow):
    """Options flow for Envertech Local (poll interval and price)."""

    async def async_step_init(self, user_input: dict | None = None) -> FlowResult:
        """Handle the options flow."""
        if user_input is not None:
            user_input[CONF_POLL_INTERVAL] = int(_poll_choice(user_input[CONF_POLL_INTERVAL]))
            return self.async_create_entry(title="", data=user_input)

        current = _poll_choice(
            self.config_entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)
        )
        price = self.config_entry.options.get(CONF_PRICE_PER_KWH, DEFAULT_PRICE_PER_KWH)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_POLL_INTERVAL, default=current): SelectSelector(
                        {
                            "options": [str(choice) for choice in POLL_INTERVAL_CHOICES],
                            "mode": SelectSelectorMode.DROPDOWN,
                            "translation_key": "poll_interval",
                        }
                    ),
                    vol.Required(CONF_PRICE_PER_KWH, default=price): NumberSelector(
                        {
                            "min": 0,
                            "max": 100,
                            # A numeric step below 0.001 is rejected while the
                            # form is built, so the dialog never opens (HTTP 400).
                            # "any" still keeps a price such as 0.3155.
                            "step": "any",
                            "mode": NumberSelectorMode.BOX,
                            "unit_of_measurement": _currency_unit(self),
                        }
                    ),
                }
            ),
        )


def _validate_ip(value: str) -> str:
    """Validate an IPv4 address; return the normalised string."""
    try:
        return str(ipaddress.IPv4Address(value.strip()))
    except (ipaddress.AddressValueError, ValueError) as exc:
        raise vol.Invalid("Not a valid IPv4 address") from exc


def _normalize_serial(value: object) -> str | None:
    """8 hex characters, or ``None``.

    The wire id is exactly those 8 characters. Anything else makes every
    command frame empty, so the stream never receives data.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if len(text) != 8:
        return None
    try:
        bytes.fromhex(text)
    except ValueError:
        return None
    return text.upper()


PROBE_ATTEMPTS = 3
PROBE_CONNECT_TIMEOUT = 3.0
PROBE_RESPONSE_TIMEOUT = 3.0
PROBE_RETRY_DELAY = 0.5
PROBE_DATA_TIMEOUT = 15.0


async def _probe_live_data(ip: str, port: int, serial: str) -> bool:
    """True when the live stream delivers a data frame of this very inverter.

    Some units never answer the status read but do send data (issue #27). This
    opens the same stream the integration uses later, so a pass here means the
    entities will get values.
    """

    def _parse(raw: list[int]) -> dict:
        if frame_serial(raw) != serial:
            return {}
        return parse_inverter_response(raw, serial)[0]

    async def _first_frame() -> bool:
        stream = stream_inverter(
            ip,
            port,
            serial,
            build_request=build_inverter_request,
            build_break=build_inverter_break_command,
            parse=_parse,
            split=split_frames,
            connect_timeout=PROBE_CONNECT_TIMEOUT,
        )
        async with contextlib.aclosing(stream):
            async for _data in stream:
                return True
        return False

    try:
        return await asyncio.wait_for(_first_frame(), timeout=PROBE_DATA_TIMEOUT)
    except (OSError, TimeoutError):
        _LOGGER.debug("No live data from %s:%s", ip, port, exc_info=True)
        return False


async def probe_inverter(ip: str, port: int, serial: str) -> bool:
    """True when a fresh status read is answered or live data arrives.

    A few short tries rather than one: the status opcode answers on only part
    of the fresh connections (see :mod:`.command`), so a single quiet attempt
    would report a working inverter as unreachable. Each attempt opens its own
    socket, which is what the gateway itself relies on. On a new socket the
    opcode is a read and does not change the power limit.
    """
    request = build_inverter_status_request(serial)
    if not request:
        return False
    try:
        frame = await exchange(
            ip,
            port,
            request,
            CONTROL_ACK,
            skip_codes=DATA_CODES,
            connect_timeout=PROBE_CONNECT_TIMEOUT,
            response_timeout=PROBE_RESPONSE_TIMEOUT,
            retries=PROBE_ATTEMPTS,
            retry_delay=PROBE_RETRY_DELAY,
        )
    except Exception:
        _LOGGER.debug("Inverter probe failed for %s:%s", ip, port, exc_info=True)
        return False
    if frame is not None:
        return True
    return await _probe_live_data(ip, port, serial.upper())


PORT_VALIDATOR = vol.All(vol.Coerce(int), vol.Range(min=1, max=65535))

MANUAL_ENTRY = "manual"


def _discovered_selector(devices: list[dict]) -> SelectSelector:
    """Dropdown of discovered inverters plus the translated manual-entry choice."""
    options: list[dict[str, str]] = [
        {
            "value": device["ip"],
            "label": f"{device['ip']} — {device['serial_number']}",
        }
        for device in devices
    ]
    options.append({"value": MANUAL_ENTRY, "label": MANUAL_ENTRY})
    return SelectSelector(
        {
            "options": options,
            "mode": SelectSelectorMode.DROPDOWN,
            "translation_key": "discovered_inverter",
        }
    )


async def _async_source_ips(hass) -> list[str]:
    """IPv4 addresses of the adapters enabled in Home Assistant's network settings."""
    try:
        adapters = await network.async_get_adapters(hass)
    except Exception:
        _LOGGER.debug("Could not read network adapters", exc_info=True)
        return []
    return [
        address["address"]
        for adapter in adapters
        if adapter.get("enabled")
        for address in adapter.get("ipv4", [])
    ]


class InverterMonitorConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Envertech Local."""

    VERSION = 1

    def __init__(self) -> None:
        self.discovered_devices: list[dict] = []

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> InverterMonitorOptionsFlow:
        """Return the options flow handler."""
        return InverterMonitorOptionsFlow()

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        """Handle the initial step with discovery."""
        errors: dict[str, str] = {}

        if user_input is None:
            try:
                self.discovered_devices = await discover_devices(
                    timeout=DISCOVERY_TIMEOUT,
                    source_ips=await _async_source_ips(self.hass),
                )
            except Exception:
                _LOGGER.exception("Device discovery failed")
                self.discovered_devices = []

        existing_entries = self.hass.config_entries.async_entries(DOMAIN)
        existing_ids = {
            entry.data[CONF_UNIQUE_ID]
            for entry in existing_entries
            if CONF_UNIQUE_ID in entry.data
        }

        filtered_devices = [
            device
            for device in self.discovered_devices
            if device.get("serial_number") not in existing_ids
        ]
        ip_to_sn = {d["ip"]: d["serial_number"] for d in filtered_devices}

        if user_input is not None:
            selected_ip = user_input[CONF_IP_ADDRESS]

            if selected_ip == MANUAL_ENTRY:
                return await self.async_step_manual()

            raw_sn = ip_to_sn.get(selected_ip)
            sn = _normalize_serial(raw_sn)
            if not sn:
                errors["base"] = "invalid_serial" if raw_sn else "cannot_connect"
            else:
                await self.async_set_unique_id(sn)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"{INTEGRATION_NAME} {sn}",
                    data={
                        CONF_IP_ADDRESS: selected_ip,
                        CONF_UNIQUE_ID: sn,
                        CONF_PORT: user_input[CONF_PORT],
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_IP_ADDRESS): _discovered_selector(filtered_devices),
                    vol.Required(CONF_PORT, default=DEFAULT_PORT): PORT_VALIDATOR,
                }
            ),
            errors=errors,
            description_placeholders={
                "discovered_devices": ", ".join(
                    f"{d['ip']} — {d['serial_number']}"
                    for d in self.discovered_devices
                )
                or "—"
            },
        )

    async def async_step_manual(self, user_input: dict | None = None) -> FlowResult:
        """Handle manual entry of device details."""
        errors: dict[str, str] = {}

        if user_input is not None:
            sn = _normalize_serial(user_input[CONF_UNIQUE_ID])
            try:
                ip_address = _validate_ip(user_input[CONF_IP_ADDRESS])
            except vol.Invalid:
                errors[CONF_IP_ADDRESS] = "invalid_ip"
            else:
                if sn is None:
                    errors[CONF_UNIQUE_ID] = "invalid_serial"
                elif not await probe_inverter(
                    ip_address, int(user_input[CONF_PORT]), sn
                ):
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(sn)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=f"{INTEGRATION_NAME} {sn}",
                        data={
                            CONF_IP_ADDRESS: ip_address,
                            CONF_UNIQUE_ID: sn,
                            CONF_PORT: user_input[CONF_PORT],
                        },
                    )

        defaults = user_input or {}
        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_IP_ADDRESS, default=defaults.get(CONF_IP_ADDRESS, vol.UNDEFINED)
                    ): str,
                    vol.Required(
                        CONF_UNIQUE_ID, default=defaults.get(CONF_UNIQUE_ID, vol.UNDEFINED)
                    ): str,
                    vol.Required(
                        CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)
                    ): PORT_VALIDATOR,
                }
            ),
            errors=errors,
        )
