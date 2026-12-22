"""Unit tests for the coordinator cache/reconnect bookkeeping.

Home Assistant is stubbed so the coordinator module can run standalone,
matching the approach of the other tests in this package.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

from tests._loader import load

_PKG = Path(__file__).resolve().parents[1] / "custom_components" / "envertech_inverter"


def _install_ha_stubs() -> None:
    if "homeassistant.config_entries" in sys.modules:
        return

    def mod(name: str, **attrs) -> types.ModuleType:
        m = types.ModuleType(name)
        for key, val in attrs.items():
            setattr(m, key, val)
        sys.modules[name] = m
        return m

    class _Anything:
        def __init__(self, *args, **kwargs) -> None:
            pass

    class DataUpdateCoordinator:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, hass, logger, *, name, update_interval) -> None:
            self.hass = hass

    def callback(fn):
        return fn

    def _utcnow() -> datetime:
        return datetime.now(timezone.utc)

    mod("homeassistant")
    mod("homeassistant.config_entries", ConfigEntry=_Anything)
    mod("homeassistant.core", HomeAssistant=_Anything, callback=callback)
    mod(
        "homeassistant.helpers.update_coordinator",
        DataUpdateCoordinator=DataUpdateCoordinator,
    )
    dt = mod("homeassistant.util.dt", utcnow=_utcnow, now=_utcnow)
    mod("homeassistant.util", dt=dt)


def _make_coordinator() -> object:
    _install_ha_stubs()

    if "envertech_inverter" not in sys.modules:
        pkg = types.ModuleType("envertech_inverter")
        pkg.__path__ = [str(_PKG)]
        sys.modules["envertech_inverter"] = pkg
    panels = load("panels")
    sys.modules.setdefault("envertech_inverter.panels", panels)

    name = "envertech_inverter.coordinator"
    cached = sys.modules.get(name)
    if cached is None or not hasattr(cached, "InverterSocketCoordinator"):
        sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location(name, _PKG / "coordinator.py")
        assert spec and spec.loader
        coordinator_mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = coordinator_mod
        spec.loader.exec_module(coordinator_mod)
    else:
        coordinator_mod = cached

    cls = coordinator_mod.InverterSocketCoordinator
    coord = object.__new__(cls)
    coord.hass = object()
    coord.ip = "127.0.0.1"
    coord.port = 14889
    coord.sn = "12345678"
    coord.data = {}
    coord._stale_counters = {}
    coord._panel_energy = {}
    coord._entry = None
    coord._limit_task = None
    coord.power_limit = None
    coord.number_of_panels = 0
    coord.connected = False
    coord.last_error = None
    coord.last_loss = None
    coord.reconnect_count = 0
    coord.poll_interval = 5
    coord._entry = None
    coord._stream_task = None

    coord.async_set_updated_data = lambda data: data
    coord.async_update_listeners = lambda: None
    return coord


def test_stale_panel_values_are_dropped_after_missing_packets() -> None:
    coord = _make_coordinator()

    coord._handle_data({"0_power": 10.0, "1_power": 20.0, "total_power": 30.0})
    assert coord.data.get("0_power") == 10.0
    assert coord.data.get("1_power") == 20.0

    coord._handle_data({"1_power": 20.0, "total_power": 20.0})
    assert "0_power" in coord.data
    coord._handle_data({"1_power": 20.0, "total_power": 20.0})
    assert "0_power" in coord.data
    coord._handle_data({"1_power": 20.0, "total_power": 20.0})
    assert "0_power" not in coord.data
    assert coord.number_of_panels == 1

    coord._handle_data({"0_power": 15.0, "1_power": 20.0, "total_power": 35.0})
    assert coord.data.get("0_power") == 15.0
    assert coord.number_of_panels == 2


def test_disconnect_updates_reconnect_bookkeeping() -> None:
    coord = _make_coordinator()
    coord.connected = True

    assert coord.last_loss is None
    assert coord.reconnect_count == 0

    coord._handle_disconnect(TimeoutError("nope"))
    assert coord.connected is False
    assert coord.last_loss is not None
    assert coord.reconnect_count == 1
    assert "TimeoutError" in coord.last_error

    coord._handle_data({"total_power": 1.0})
    coord._handle_disconnect(None)
    assert coord.reconnect_count == 2


def test_stored_limit_code_follows_firmware_when_it_arrives() -> None:
    """Code 0x00 is 2000 W until firmware 127/125 says the unit is an EVT1000."""
    coord = _make_coordinator()
    coord._power_limit_code = 0x00
    coord.power_limit = 2000

    coord._handle_data({"firmware_version": "127/125", "total_power": 1.0})
    assert coord.power_limit == 1000

    coord._handle_data({"firmware_version": "164/125", "total_power": 2.0})
    assert coord.power_limit == 2000


def test_known_serial_decodes_the_limit_before_firmware() -> None:
    """30719248 is an EVT1000 even while the data frame is still missing."""
    coord = _make_coordinator()
    coord.sn = "30719248"
    coord._apply_limit_code(0x00)
    assert coord.power_limit == 1000
    coord._apply_limit_code(0x03)
    assert coord.power_limit == 800
    coord.power_limit = 1000
    coord._apply_limit_code(0x06)
    assert coord.power_limit == 1000

    coord._handle_data({"firmware_version": "164/125", "total_power": 1.0})
    assert coord.power_limit == 1000

    large = _make_coordinator()
    large.sn = "30852268"
    large._apply_limit_code(0x00)
    assert large.power_limit == 2000
    large._handle_data({"firmware_version": "127/125", "total_power": 1.0})
    assert large.power_limit == 2000


def _energy(*values: float | None) -> dict:
    """One packet; ``None`` is an input the inverter does not report."""
    data: dict = {f"{i}_energy": v for i, v in enumerate(values) if v is not None}
    data["total_energy"] = sum(v for v in values if v is not None)
    return data


def test_total_energy_holds_while_an_input_is_missing() -> None:
    """A gap must not look like a counter reset, which books the energy twice."""
    coord = _make_coordinator()
    for _ in range(3):
        coord._handle_data(_energy(100.0, 200.0))
    for _ in range(5):
        coord._handle_data(_energy(101.0, None))
        assert coord.data["total_energy"] == 301.0
    coord._handle_data(_energy(101.0, 201.0))
    assert coord.data["total_energy"] == 302.0


def test_an_input_seen_once_does_not_stick_to_the_total() -> None:
    coord = _make_coordinator()
    coord._handle_data(_energy(100.0, 99999.0))
    coord._handle_data(_energy(100.0, None))
    assert coord.data["total_energy"] == 100.0


def test_limit_is_read_again_after_a_night_start() -> None:
    coord = _make_coordinator()
    calls: list[int] = []
    coord._schedule_limit_read = lambda: calls.append(1)
    coord._handle_data(_energy(1.0))
    coord._handle_data(_energy(1.0))
    assert len(calls) == 1, "once per connection, not per packet"
    coord._handle_disconnect(None)
    coord._handle_data(_energy(1.0))
    assert len(calls) == 2
    coord.power_limit = 2000
    coord._handle_disconnect(None)
    coord._handle_data(_energy(1.0))
    assert len(calls) == 2
