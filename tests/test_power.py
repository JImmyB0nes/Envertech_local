"""Unit tests for the power-limit code table (Home Assistant free).

The inverter's power-limit command (``0x1137``) exchanges a one-byte wire code
rather than a watt value, so the integration keeps a fixed code table. These
tests pin that table and its helpers so a wrong code cannot ship unnoticed:
the mapping is read from a real device, but a future edit could swap two bytes
and the tests would catch it.

The module itself has no Home Assistant imports.
"""

from __future__ import annotations

import pytest

from tests._loader import load

power = load("power")

WATT_LIMITS = (600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000)


def test_code_for_watts_known_values() -> None:
    assert power.code_for_watts(600) == 0x09
    assert power.code_for_watts(2000) == 0x00
    assert power.code_for_watts(1440) == 0x02


def test_code_for_watts_rejects_unselectable() -> None:
    assert power.code_for_watts(1000) is None
    assert power.code_for_watts(0) is None
    assert power.code_for_watts(2100) is None


def test_watts_for_code_known_values() -> None:
    assert power.watts_for_code(0x09) == 600
    assert power.watts_for_code(0x00) == 2000
    assert power.watts_for_code(0x01) == 1200


def test_watts_for_code_rejects_unknown_code() -> None:
    assert power.watts_for_code(0xFF) is None
    assert power.watts_for_code(None) is None


def test_limit_labels_format() -> None:
    assert power.limit_labels() == (
        "600 W",
        "800 W",
        "1200 W",
        "1400 W",
        "1440 W",
        "1600 W",
        "1640 W",
        "1800 W",
        "2000 W",
    )


def test_watts_from_label_parses_numbers() -> None:
    assert power.watts_from_label("600 W") == 600
    assert power.watts_from_label("600") == 600
    assert power.watts_from_label("1440 W") == 1440
    assert power.watts_from_label(" 2000 W ") == 2000


def test_watts_from_label_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        power.watts_from_label("not a number")


def test_limit_options_are_sorted_and_complete() -> None:
    assert power.LIMIT_OPTIONS == tuple(sorted(WATT_LIMITS))
    assert power.LIMIT_OPTIONS == WATT_LIMITS


def test_min_and_max_limit_values() -> None:
    assert power.MIN_LIMIT_WATTS == 600
    assert power.MAX_LIMIT_WATTS == 2000


def test_code_tables_are_consistent() -> None:
    for code, watts in power.CODE_TO_WATTS.items():
        assert power.WATT_CODES[watts] == code
        assert power.CODE_TO_WATTS[code] == watts
    assert set(power.WATT_CODES) == set(WATT_LIMITS)
    assert len(power.WATT_CODES) == 9


def test_watt_code_roundtrip() -> None:
    for watts in WATT_LIMITS:
        assert power.watts_for_code(power.code_for_watts(watts)) == watts


def test_label_watt_roundtrip() -> None:
    for label in power.limit_labels():
        assert power.watts_from_label(label) in WATT_LIMITS


def test_code_and_watt_dicts_are_two_way() -> None:
    assert power.WATT_CODES == {w: c for c, w in power.CODE_TO_WATTS.items()}


def test_watts_from_label_accepts_int_input() -> None:
    assert power.watts_from_label("600") == 600
