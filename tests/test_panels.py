"""Unit tests for per-panel helpers (no Home Assistant needed)."""

from __future__ import annotations

from tests._loader import load

panels = load("panels")

KEYS = ("input_voltage", "power", "energy", "temperature", "mi_sn")


def test_panel_indices_numeric_and_p_style() -> None:
    data = {
        "0_power": 1.0,
        "1_power": 2.0,
        "P3_power": 3.0,
        "total_power": 6.0,
        "firmware_version": "1/2",
        "P0_bogus": 1,
    }
    assert panels.panel_indices(data) == {0, 1, 2}


def test_panel_indices_empty_packet() -> None:
    assert panels.panel_indices({}) == set()


def test_panel_value_prefers_numeric_key() -> None:
    data = {"0_power": 10.0, "P1_power": 99.0, "P2_power": 20.0}
    assert panels.panel_value(data, 0, "power") == 10.0
    assert panels.panel_value(data, 1, "power") == 20.0
    assert panels.panel_value(data, 5, "power") is None


def test_panel_sensor_keys_only_existing_values() -> None:
    data = {"0_power": 1.0, "0_mi_sn": "abcd", "1_power": 2.0, "total_energy": 3}
    assert panels.panel_sensor_keys(data, KEYS) == {
        (0, "power"),
        (0, "mi_sn"),
        (1, "power"),
    }


def test_panel_sensor_keys_from_unique_ids() -> None:
    prefix = "Envertech API_12345678_"
    unique_ids = [
        "Envertech API_12345678_P0_input_voltage",
        "Envertech API_12345678_P1_mi_sn",
        "Envertech API_12345678_total_energy",
        "Envertech API_87654321_P0_power",
        "Envertech API_12345678_P2_unknown_key",
        None,
    ]
    assert panels.panel_sensor_keys_from_unique_ids(unique_ids, prefix, KEYS) == {
        (0, "input_voltage"),
        (1, "mi_sn"),
    }


def test_live_data_wins_over_the_registry() -> None:
    """A panel that no longer answers is not resurrected from the registry.

    Until 1.5.19 the setup merged the registry into the live set, so every
    panel ever registered came back on every restart. One frame carrying
    thirteen inputs had registered nine phantoms, and they reappeared for the
    rest of the life of the entry.
    """
    data = {"0_power": 100, "1_power": 100, "2_power": 100, "3_power": 100}
    known = {(index, "power") for index in range(13)}
    indices, keys = panels.panel_setup_selection(data, known, ("power",))
    assert indices == {0, 1, 2, 3}
    assert keys == {(index, "power") for index in range(4)}


def test_registry_is_the_fallback_only_while_the_inverter_is_silent() -> None:
    """With no data at all the known panels are kept, so counters survive."""
    known = {(index, "power") for index in range(4)}
    indices, keys = panels.panel_setup_selection({}, known, ("power",))
    assert indices == {0, 1, 2, 3}
    assert keys == known
