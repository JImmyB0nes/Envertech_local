"""Every config/options flow form must be serialisable for the frontend.

Home Assistant 2026.11 serialises ``data_schema`` before sending a form to the
browser and raises ``ValueError: unable to serialize schema`` for any plain
Python function used as a validator. The user sees
*"500 Internal Server Error - Der Konfigurationsfluss konnte nicht geladen
werden"* and cannot set the integration up (issues #4 and #5: the custom
``_validate_port`` was the actual cause).

The flow module is loaded with lightweight stubs for the few Home Assistant
names it imports, so the test runs without Home Assistant installed. The schema
is serialised with ``voluptuous_serialize``, which rejects plain functions the
same way.
"""

from __future__ import annotations

import asyncio
import sys
import types
from typing import Any

import pytest

vol = pytest.importorskip("voluptuous")
voluptuous_serialize = pytest.importorskip("voluptuous_serialize")


class _AbortFlow(Exception):
    pass


class _FlowBase:
    def async_show_form(self, **kwargs: Any) -> dict:
        return {"type": "form", **kwargs}

    def async_create_entry(self, **kwargs: Any) -> dict:
        return {"type": "create_entry", **kwargs}


class _ConfigFlow(_FlowBase):
    def __init_subclass__(cls, domain: str | None = None, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)

    async def async_set_unique_id(self, unique_id: str) -> None:
        self.unique_id = unique_id

    def _abort_if_unique_id_configured(self) -> None:
        return None


class _OptionsFlow(_FlowBase):
    pass


def _install_ha_stubs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Register the stubs for the duration of one test only."""
    ha = types.ModuleType("homeassistant")
    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigFlow = _ConfigFlow
    config_entries.OptionsFlow = _OptionsFlow
    config_entries.ConfigEntry = object
    const = types.ModuleType("homeassistant.const")
    const.CONF_IP_ADDRESS = "ip_address"
    const.CONF_PORT = "port"
    const.CONF_UNIQUE_ID = "unique_id"
    data_entry_flow = types.ModuleType("homeassistant.data_entry_flow")
    data_entry_flow.FlowResult = dict
    components = types.ModuleType("homeassistant.components")
    network = types.ModuleType("homeassistant.components.network")

    async def async_get_adapters(hass):
        return [
            {"enabled": True, "ipv4": [{"address": "192.168.1.2", "network_prefix": 24}]},
            {"enabled": False, "ipv4": [{"address": "10.9.9.9", "network_prefix": 8}]},
        ]

    network.async_get_adapters = async_get_adapters
    components.network = network
    core = types.ModuleType("homeassistant.core")
    core.callback = lambda func: func
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    selector = types.ModuleType("homeassistant.helpers.selector")

    class _SelectSelectorMode:
        DROPDOWN = "dropdown"

    class _NumberSelectorMode:
        BOX = "box"

    class _NumberSelector:
        def __init__(self, config: dict) -> None:
            # Home Assistant rejects a numeric step below 1e-3. That rejection
            # happens while the options form is built and the dialog answers 400.
            step = config.get("step", 1)
            if step != "any" and float(step) < 1e-3:
                raise vol.Invalid("step must be at least 0.001 or 'any'")
            self.config = config

        def __call__(self, data: Any) -> Any:
            value = float(data)
            low = self.config.get("min")
            high = self.config.get("max")
            if low is not None and value < low or high is not None and value > high:
                raise vol.Invalid("out of range")
            return value

        def serialize(self) -> dict:
            return {"selector": {"number": self.config}}

    class _SelectSelector:
        def __init__(self, config: dict) -> None:
            self.config = config

        def __call__(self, data: Any) -> Any:
            values = [
                option["value"] if isinstance(option, dict) else option
                for option in self.config["options"]
            ]
            if data not in values:
                raise vol.Invalid("invalid choice")
            return data

        def serialize(self) -> dict:
            return {"selector": {"select": self.config}}

    selector.SelectSelector = _SelectSelector
    selector.SelectSelectorMode = _SelectSelectorMode
    selector.NumberSelector = _NumberSelector
    selector.NumberSelectorMode = _NumberSelectorMode
    helpers.selector = selector
    ha.config_entries = config_entries
    ha.helpers = helpers
    for name, mod in {
        "homeassistant": ha,
        "homeassistant.config_entries": config_entries,
        "homeassistant.const": const,
        "homeassistant.data_entry_flow": data_entry_flow,
        "homeassistant.core": core,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.selector": selector,
        "homeassistant.components": components,
        "homeassistant.components.network": network,
    }.items():
        monkeypatch.setitem(sys.modules, name, mod)


def _load_config_flow(monkeypatch: pytest.MonkeyPatch, devices: list[dict]):
    _install_ha_stubs(monkeypatch)
    import importlib.util
    from pathlib import Path

    pkg_dir = (
        Path(__file__).resolve().parents[1] / "custom_components" / "envertech_inverter"
    )
    pkg_name = "envertech_inverter_flowtest"
    pkg = types.ModuleType(pkg_name)
    pkg.__path__ = [str(pkg_dir)]
    monkeypatch.setitem(sys.modules, pkg_name, pkg)
    for sub in ("config_flow", "const", "discovery", "protocol"):
        monkeypatch.delitem(sys.modules, f"{pkg_name}.{sub}", raising=False)

    module_name = f"{pkg_name}.config_flow"
    spec = importlib.util.spec_from_file_location(
        module_name, pkg_dir / "config_flow.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, module_name, module)
    spec.loader.exec_module(module)

    calls = {"n": 0}

    async def fake_discover(timeout: float, source_ips=None) -> list[dict]:
        calls["n"] += 1
        calls["source_ips"] = source_ips
        return list(devices)

    monkeypatch.setattr(module, "discover_devices", fake_discover)
    return module, calls


def _new_flow(module) -> Any:
    flow = module.InverterMonitorConfigFlow()
    flow.hass = types.SimpleNamespace(
        config_entries=types.SimpleNamespace(async_entries=lambda domain: [])
    )
    return flow


def _custom_serializer(schema: Any) -> Any:
    serialize = getattr(schema, "serialize", None)
    if callable(serialize):
        return serialize()
    return voluptuous_serialize.UNSUPPORTED


def _assert_serialisable(result: dict) -> None:
    assert result["type"] == "form"
    voluptuous_serialize.convert(result["data_schema"], custom_serializer=_custom_serializer)


def _ip_selector(result: dict) -> Any:
    for key, value in result["data_schema"].schema.items():
        if getattr(key, "schema", None) == "ip_address":
            return value
    raise AssertionError("ip field missing")


DEVICE = {"ip": "192.168.1.50", "serial_number": "9A1B2C3D"}


def test_user_step_form_is_serialisable(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [DEVICE])
    result = asyncio.run(_new_flow(module).async_step_user())
    _assert_serialisable(result)
    selector = _ip_selector(result)
    assert selector.config["translation_key"] == "discovered_inverter"
    assert selector.config["options"][0] == {
        "value": DEVICE["ip"],
        "label": "192.168.1.50 — 9A1B2C3D",
    }
    assert selector.config["options"][-1] == {"value": "manual", "label": "manual"}
    assert result["description_placeholders"]["discovered_devices"] == (
        "192.168.1.50 — 9A1B2C3D"
    )


def test_user_step_form_is_serialisable_without_devices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    result = asyncio.run(_new_flow(module).async_step_user())
    _assert_serialisable(result)
    assert _ip_selector(result).config["options"] == [
        {"value": "manual", "label": "manual"}
    ]
    assert result["description_placeholders"]["discovered_devices"] == "—"


def test_manual_step_form_is_serialisable(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    result = asyncio.run(_new_flow(module).async_step_manual())
    _assert_serialisable(result)


def test_options_form_is_serialisable(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    flow = module.InverterMonitorOptionsFlow()
    flow.config_entry = types.SimpleNamespace(options={"poll_interval": 10, "price_per_kwh": 0.3155})
    flow.hass = types.SimpleNamespace(config=types.SimpleNamespace(currency="EUR"))
    result = asyncio.run(flow.async_step_init())
    _assert_serialisable(result)
    fields = {
        getattr(key, "schema", None): value for key, value in result["data_schema"].schema.items()
    }
    assert fields["poll_interval"].config["translation_key"] == "poll_interval"
    assert fields["poll_interval"].config["mode"] == "dropdown"
    assert fields["price_per_kwh"].config["unit_of_measurement"] == "EUR/kWh"
    assert fields["price_per_kwh"].config["mode"] == "box"
    assert fields["price_per_kwh"].config["step"] == "any"
    assert fields["poll_interval"].config["options"] == ["5", "10", "30"]


def test_options_submit_stores_interval_as_int(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    flow = module.InverterMonitorOptionsFlow()
    flow.config_entry = types.SimpleNamespace(options={})
    flow.hass = types.SimpleNamespace(config=types.SimpleNamespace(currency=""))
    shown = asyncio.run(flow.async_step_init())
    fields = {
        getattr(key, "schema", None): value
        for key, value in shown["data_schema"].schema.items()
    }
    assert fields["price_per_kwh"].config["unit_of_measurement"] == "kWh"
    result = asyncio.run(
        flow.async_step_init({"poll_interval": "10", "price_per_kwh": 0.3155})
    )
    assert result["type"] == "create_entry"
    assert result["data"]["poll_interval"] == 10
    assert result["data"]["price_per_kwh"] == 0.3155


def test_port_validator_coerces_and_bounds(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    assert module.PORT_VALIDATOR("14889") == 14889
    for bad in (0, 65536, "abc"):
        with pytest.raises(vol.Invalid):
            module.PORT_VALIDATOR(bad)


def test_submit_uses_cached_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    module, calls = _load_config_flow(monkeypatch, [DEVICE])
    flow = _new_flow(module)

    async def run() -> dict:
        await flow.async_step_user()
        return await flow.async_step_user(
            {"ip_address": DEVICE["ip"], "port": 14889}
        )

    result = asyncio.run(run())
    assert calls["n"] == 1
    assert calls["source_ips"] == ["192.168.1.2"]
    assert result["type"] == "create_entry"
    assert result["data"]["unique_id"] == DEVICE["serial_number"]


def test_manual_step_rejects_invalid_ip(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    result = asyncio.run(
        _new_flow(module).async_step_manual(
            {"ip_address": "not-an-ip", "unique_id": "AB12CD34", "port": 14889}
        )
    )
    assert result["type"] == "form"
    assert result["errors"] == {"ip_address": "invalid_ip"}
    _assert_serialisable(result)


def test_manual_step_rejects_a_short_serial(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])
    result = asyncio.run(
        _new_flow(module).async_step_manual(
            {"ip_address": "192.168.1.7", "unique_id": " ABC ", "port": 14889}
        )
    )
    assert result["type"] == "form"
    assert result["errors"] == {"unique_id": "invalid_serial"}


def test_manual_step_reports_when_the_inverter_does_not_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module, _ = _load_config_flow(monkeypatch, [])

    async def _silent(*_args: object, **_kwargs: object) -> bool:
        return False

    monkeypatch.setattr(module, "probe_inverter", _silent)
    result = asyncio.run(
        _new_flow(module).async_step_manual(
            {"ip_address": "192.168.1.7", "unique_id": "ab12cd34", "port": 14889}
        )
    )
    assert result["type"] == "form"
    assert result["errors"] == {"base": "cannot_connect"}


def test_manual_step_creates_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])

    async def _answers(*_args: object, **_kwargs: object) -> bool:
        return True

    monkeypatch.setattr(module, "probe_inverter", _answers)
    result = asyncio.run(
        _new_flow(module).async_step_manual(
            {"ip_address": " 192.168.1.7 ", "unique_id": " ab12cd34 ", "port": 14889}
        )
    )
    assert result["type"] == "create_entry"
    assert result["data"] == {
        "ip_address": "192.168.1.7",
        "unique_id": "AB12CD34",
        "port": 14889,
    }


def test_probe_gives_the_status_read_more_than_one_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The status opcode answers on only part of the fresh connections.

    ``command.exchange`` documents this and retries on its own. A probe that
    passes ``retries=1`` reports a working inverter as unreachable, which is
    what made manual setup fail on a gateway that answers slowly.
    """
    module, _ = _load_config_flow(monkeypatch, [])
    seen: dict[str, object] = {}

    async def _answers_on_the_second_try(*_args: object, **kwargs: object) -> bytes:
        seen.update(kwargs)
        return b""

    monkeypatch.setattr(module, "exchange", _answers_on_the_second_try)
    assert asyncio.run(module.probe_inverter("192.168.1.7", 14889, "AB12CD34"))
    assert int(seen["retries"]) >= 2, "one attempt is not enough"


def test_probe_reports_failure_without_raising(monkeypatch: pytest.MonkeyPatch) -> None:
    module, _ = _load_config_flow(monkeypatch, [])

    async def _boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("connection refused")

    monkeypatch.setattr(module, "exchange", _boom)
    assert asyncio.run(module.probe_inverter("192.168.1.7", 14889, "AB12CD34")) is False
