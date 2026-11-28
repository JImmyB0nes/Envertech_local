"""Pure helpers for daily peak-power sensors (Home Assistant free).

The inverter only reports instantaneous power; it has no "maximum today"
register. A peak sensor therefore tracks the running maximum itself and has to
reset it at local midnight. The logic here is deliberately free of Home
Assistant so it can be unit tested without any framework, mirroring
``period_energy.py``.

Two things matter for correctness:

* the peak must survive a Home Assistant restart (restored from the previous
  state, not recomputed from an inverter that never stored it);
* the reset must be date-based, not a wall-clock match, so a restart at 00:00
  or a skipped poll never leaves a stale peak from the previous day.
"""

from __future__ import annotations

from datetime import datetime

_EPSILON = 1e-9


def next_peak(
    *,
    current_power: float | None,
    peak: float | None,
    peak_date: str | None,
    now: datetime,
) -> tuple[float | None, str]:
    """Return ``(peak, peak_date)`` after folding in one power reading.

    ``peak_date`` is the ISO date the peak belongs to. When ``now`` is on a
    later date the old peak is discarded before the new reading is considered,
    so the value never crosses a day boundary. A missing reading (inverter
    offline at night) keeps the existing peak untouched rather than zeroing it,
    which would lose the day's maximum during a short reconnect.

    The returned date is always the current date, ready to be stored.
    """
    today = now.date().isoformat()
    running = peak if peak_date == today else None

    if current_power is None:
        return running, today

    value = round(float(current_power), 1)
    if running is None or value > running + _EPSILON:
        return value, today
    return running, today
