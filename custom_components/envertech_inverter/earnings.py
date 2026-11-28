"""Pure helpers for earnings sensors (Home Assistant free).

Earnings are simply produced energy multiplied by the configured price per
kWh. Keeping the calculation here, rather than inline in the entities, means
the price handling (rounding, missing or bogus option values) is testable
without Home Assistant, exactly like :mod:`.daily_peak` and
:mod:`.period_energy`.

The two sensors built on this differ only in which energy they take:

* total earnings -> lifetime ``total_energy`` (state class ``total_increasing``);
* today's earnings -> the daily figure, which resets at local midnight.
"""

from __future__ import annotations

CURRENCY_EUR = "EUR"

DEFAULT_PRICE_PER_KWH = 0.30


def price_per_kwh(option_value: object) -> float:
    """Return a usable price from a raw config-entry option value.

    Anything that is not a finite number falls back to
    :data:`DEFAULT_PRICE_PER_KWH`, so a bad option never raises inside a
    sensor property (which would make the entity ``unavailable`` without a
    clear reason). A negative price is clamped to 0: no user should be shown
    a negative earnings figure.
    """
    try:
        value = float(option_value)
    except (TypeError, ValueError):
        return DEFAULT_PRICE_PER_KWH
    if value != value or value in (float("inf"), float("-inf")):
        return DEFAULT_PRICE_PER_KWH
    return max(0.0, value)


def earnings_from_energy(energy_kwh: float | None, price: float) -> float | None:
    """Round energy * price to two decimals, or ``None`` without a reading.

    ``None`` propagates so the sensor reports ``unknown`` while the inverter is
    offline, rather than a misleading ``0.00`` that would look like a zero-yield
    day.
    """
    if energy_kwh is None:
        return None
    return round(float(energy_kwh) * price, 2)
