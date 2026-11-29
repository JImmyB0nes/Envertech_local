"""Unit tests for period energy helpers.

Loads period_energy.py directly so Home Assistant is not required.
"""

from __future__ import annotations

import importlib.util
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

_MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "envertech_inverter"
    / "period_energy.py"
)
_SPEC = importlib.util.spec_from_file_location("period_energy", _MODULE_PATH)
assert _SPEC and _SPEC.loader
_PERIOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_PERIOD)

period_marker_for = _PERIOD.period_marker_for
compute_period_energy = _PERIOD.compute_period_energy
restored_offset = _PERIOD.restored_offset
ROLLBACK_CONFIRMATIONS = _PERIOD.ROLLBACK_CONFIRMATIONS

TZ = ZoneInfo("Europe/Berlin")


def test_period_marker_daily_monthly_yearly() -> None:
    now = datetime(2026, 9, 11, 10, 0, tzinfo=TZ)
    assert period_marker_for("energy_daily", now) == "2026-09-11"
    assert period_marker_for("energy_monthly", now) == "2026-09"
    assert period_marker_for("energy_yearly", now) == "2026"


def test_period_marker_rejects_unknown_key() -> None:
    now = datetime(2026, 9, 11, tzinfo=TZ)
    with pytest.raises(ValueError):
        period_marker_for("energy_weekly", now)


def test_compute_initializes_offset_on_first_read() -> None:
    now = datetime(2026, 9, 11, 10, 0, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_daily",
        current_total=100.0,
        offset=None,
        marker=None,
        now=now,
    )
    assert value == 0.0
    assert offset == 100.0
    assert marker == "2026-09-11"
    assert last_reset == now
    assert streak == 0


def test_compute_accumulates_within_same_period() -> None:
    now = datetime(2026, 9, 11, 15, 0, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_daily",
        current_total=112.5,
        offset=100.0,
        marker="2026-09-11",
        now=now,
    )
    assert value == 12.5
    assert offset == 100.0
    assert marker == "2026-09-11"
    assert last_reset is None
    assert streak == 0


def test_compute_resets_on_new_day() -> None:
    now = datetime(2026, 9, 12, 0, 5, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_daily",
        current_total=120.0,
        offset=100.0,
        marker="2026-09-11",
        now=now,
    )
    assert value == 0.0
    assert offset == 120.0
    assert marker == "2026-09-12"
    assert last_reset == now
    assert streak == 0


def test_compute_ignores_a_single_dip() -> None:
    now = datetime(2026, 9, 11, 12, 0, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_monthly",
        current_total=90.0,
        offset=100.0,
        marker="2026-09",
        now=now,
        low_reads=0,
    )
    assert value is None
    assert offset == 100.0
    assert marker == "2026-09"
    assert last_reset is None
    assert streak == 1


def test_compute_rolls_back_after_confirmed_dips() -> None:
    now = datetime(2026, 9, 11, 12, 0, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_monthly",
        current_total=90.0,
        offset=100.0,
        marker="2026-09",
        now=now,
        low_reads=ROLLBACK_CONFIRMATIONS - 1,
    )
    assert value == 0.0
    assert offset == 90.0
    assert marker == "2026-09"
    assert last_reset == now
    assert streak == 0


def test_compute_recovery_clears_the_dip_streak() -> None:
    now = datetime(2026, 9, 11, 12, 0, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_monthly",
        current_total=110.0,
        offset=100.0,
        marker="2026-09",
        now=now,
        low_reads=ROLLBACK_CONFIRMATIONS - 1,
    )
    assert value == 10.0
    assert offset == 100.0
    assert marker == "2026-09"
    assert last_reset is None
    assert streak == 0


def test_compute_no_rebase_for_small_variation() -> None:
    now = datetime(2026, 9, 11, 12, 0, tzinfo=TZ)
    value, offset, marker, last_reset, streak = compute_period_energy(
        key="energy_monthly",
        current_total=100.005,
        offset=100.0,
        marker="2026-09",
        now=now,
        low_reads=2,
    )
    assert value == 0.0
    assert offset == 100.0
    assert marker == "2026-09"
    assert last_reset is None
    assert streak == 0


def test_restored_offset_treats_a_missing_value_as_unanchored() -> None:
    assert restored_offset(None) is None
    assert restored_offset("") is None
    assert restored_offset("nope") is None
    assert restored_offset(0) == 0.0
    assert restored_offset("12.5") == 12.5
