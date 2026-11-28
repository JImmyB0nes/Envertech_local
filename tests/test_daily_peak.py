"""Unit tests for the running daily peak helper (no Home Assistant needed).

 ``daily_peak.next_peak`` folds one instantaneous power reading into the
running maximum of the day and re-dates it. The tests below pin the behaviour
that matters in production: the peak only rises when it is genuinely higher, a
stale peak from the previous day is discarded instead of being carried over, a
missing reading does not wipe out the day's maximum, and the stored value is
rounded to one decimal.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from tests._loader import load

daily_peak = load("daily_peak")

next_peak = daily_peak.next_peak

TZ = ZoneInfo("Europe/Berlin")
NOW = datetime(2026, 11, 28, 12, 30, tzinfo=TZ)
TODAY = "2026-11-28"
YESTERDAY = (NOW - timedelta(days=1)).date().isoformat()
TOMORROW = (NOW + timedelta(days=1)).date().isoformat()


def test_higher_power_raises_the_peak() -> None:
    assert next_peak(
        current_power=1600.0, peak=1000.0, peak_date=TODAY, now=NOW
    ) == (1600.0, TODAY)


def test_equal_power_keeps_the_peak() -> None:
    assert next_peak(
        current_power=1000.0, peak=1000.0, peak_date=TODAY, now=NOW
    ) == (1000.0, TODAY)


def test_lower_power_keeps_the_peak() -> None:
    assert next_peak(
        current_power=850.0, peak=1000.0, peak_date=TODAY, now=NOW
    ) == (1000.0, TODAY)


def test_within_epsilon_is_not_a_new_peak() -> None:
    assert next_peak(
        current_power=1000.0 + 1e-10,
        peak=1000.0,
        peak_date=TODAY,
        now=NOW,
    ) == (1000.0, TODAY)


def test_a_reading_beyond_epsilon_raises_the_peak() -> None:
    assert next_peak(
        current_power=1000.2, peak=1000.0, peak_date=TODAY, now=NOW
    ) == (1000.2, TODAY)


def test_new_date_resets_to_the_new_reading() -> None:
    assert next_peak(
        current_power=800.0, peak=1500.0, peak_date=YESTERDAY, now=NOW
    ) == (800.0, TODAY)


def test_a_later_day_also_resets() -> None:
    value, marker = next_peak(
        current_power=700.0, peak=1500.0, peak_date=TODAY, now=NOW.replace(
            year=2026, month=11, day=29, hour=0, minute=5
        )
    )
    assert (value, marker) == (700.0, TOMORROW)


def test_missing_reading_keeps_the_running_peak() -> None:
    assert next_peak(
        current_power=None, peak=1234.5, peak_date=TODAY, now=NOW
    ) == (1234.5, TODAY)


def test_missing_reading_re_dates_a_current_peak() -> None:
    value, marker = next_peak(
        current_power=None, peak=900.0, peak_date=TODAY, now=NOW
    )
    assert marker == TODAY
    assert value == 900.0


def test_stale_peak_without_reading_reports_none() -> None:
    assert next_peak(
        current_power=None, peak=1500.0, peak_date=YESTERDAY, now=NOW
    ) == (None, TODAY)


def test_peak_without_a_date_is_discarded() -> None:
    assert next_peak(
        current_power=300.0, peak=1500.0, peak_date=None, now=NOW
    ) == (300.0, TODAY)


def test_first_reading_of_the_day_seeds_the_peak() -> None:
    assert next_peak(
        current_power=42.0, peak=None, peak_date=None, now=NOW
    ) == (42.0, TODAY)


def test_no_reading_and_no_history_yields_none() -> None:
    assert next_peak(
        current_power=None, peak=None, peak_date=None, now=NOW
    ) == (None, TODAY)


def test_restored_peak_from_yesterday_is_replaced_today() -> None:
    restored = 1500.0
    first = next_peak(
        current_power=900.0, peak=restored, peak_date=YESTERDAY, now=NOW
    )
    assert first == (900.0, TODAY)
    second = next_peak(
        current_power=950.0, peak=first[0], peak_date=first[1], now=NOW
    )
    assert second == (950.0, TODAY)


def test_value_is_rounded_to_one_decimal() -> None:
    assert next_peak(
        current_power=100.04, peak=None, peak_date=None, now=NOW
    ) == (100.0, TODAY)


def test_rounding_up_at_one_decimal() -> None:
    assert next_peak(
        current_power=100.06, peak=None, peak_date=None, now=NOW
    ) == (100.1, TODAY)


def test_marker_is_the_iso_date_of_now() -> None:
    _, marker = next_peak(
        current_power=10.0, peak=None, peak_date=None, now=NOW
    )
    assert marker == NOW.date().isoformat()


def test_missing_keyword_arguments_are_rejected() -> None:
    with pytest.raises(TypeError):
        next_peak(10.0, None, None, NOW)
