"""Unit tests for the earnings helpers (no Home Assistant needed).

 ``earnings.price_per_kwh`` turns a raw config-entry option into a usable price
and ``earnings_from_energy`` turns energy plus a price into the money value on
the sensor. Both run without Home Assistant, so a misconfigured price can be
verified to never raise inside a sensor property and never show a negative
figure.
"""

from __future__ import annotations

import math

import pytest

from tests._loader import load

earnings = load("earnings")

price_per_kwh = earnings.price_per_kwh
earnings_from_energy = earnings.earnings_from_energy

DEFAULT = earnings.DEFAULT_PRICE_PER_KWH


def test_default_price_is_thirty_cents() -> None:
    assert DEFAULT == 0.30
    assert earnings.CURRENCY_EUR == "EUR"


def test_missing_price_falls_back_to_the_default() -> None:
    assert price_per_kwh(None) == 0.30


def test_numeric_string_price_is_parsed() -> None:
    assert price_per_kwh("0.25") == 0.25


def test_int_price_is_parsed() -> None:
    assert price_per_kwh(1) == 1.0


def test_negative_price_is_clamped_to_zero() -> None:
    assert price_per_kwh(-5) == 0.0


def test_negative_string_price_is_clamped_to_zero() -> None:
    assert price_per_kwh("-2.5") == 0.0


def test_nan_price_falls_back_to_the_default() -> None:
    assert price_per_kwh(float("nan")) == 0.30


def test_infinity_falls_back_to_the_default() -> None:
    assert price_per_kwh(float("inf")) == 0.30


def test_negative_infinity_falls_back_to_the_default() -> None:
    assert price_per_kwh(float("-inf")) == 0.30


def test_garbage_string_falls_back_to_the_default() -> None:
    assert price_per_kwh("abc") == 0.30


def test_empty_string_falls_back_to_the_default() -> None:
    assert price_per_kwh("") == 0.30


def test_boolean_price_is_accepted_as_a_number() -> None:
    assert price_per_kwh(True) == 1.0


def test_list_price_falls_back_to_the_default() -> None:
    assert price_per_kwh([0.25]) == 0.30


def test_result_is_always_a_float() -> None:
    assert isinstance(price_per_kwh(0), float)
    assert isinstance(price_per_kwh("abc"), float)
    assert isinstance(price_per_kwh(None), float)


def test_nan_never_survives_the_fallback() -> None:
    assert not math.isnan(price_per_kwh(float("nan")))


def test_no_energy_propagates_none() -> None:
    assert earnings_from_energy(None, 0.3) is None


def test_energy_multiplies_by_the_price() -> None:
    assert earnings_from_energy(10.0, 0.3) == 3.0


def test_zero_energy_is_zero_earnings() -> None:
    assert earnings_from_energy(0.0, 0.3) == 0.0


def test_result_is_rounded_to_two_decimals() -> None:
    assert earnings_from_energy(1.005, 2) == 2.01


def test_long_fraction_is_rounded() -> None:
    assert earnings_from_energy(1.23456, 1.5) == 1.85


def test_zero_price_yields_zero_earnings() -> None:
    assert earnings_from_energy(120.0, 0.0) == 0.0


def test_int_energy_is_accepted() -> None:
    assert earnings_from_energy(3, 0.3) == 0.9


def test_none_energy_never_touches_the_price() -> None:
    assert earnings_from_energy(None, float("nan")) is None
