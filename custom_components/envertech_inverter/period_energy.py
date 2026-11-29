"""Pure helpers for period energy sensors (daily/monthly/yearly)."""

from __future__ import annotations

from datetime import datetime


def period_marker_for(key: str, now: datetime) -> str:
    """Return the period marker string for a given energy sensor key."""
    if key == "energy_daily":
        return now.date().isoformat()
    if key == "energy_monthly":
        return now.strftime("%Y-%m")
    if key == "energy_yearly":
        return str(now.year)
    raise ValueError(f"Unsupported period key: {key}")


ROLLBACK_TOLERANCE = 0.01
# One low sample is not a reset. A replaced module or a cleared counter stays
# low, so the third sample in a row is what moves the offset.
ROLLBACK_CONFIRMATIONS = 3


def restored_offset(raw: object) -> float | None:
    """Offset stored on a previous state, or ``None`` when it was never anchored.

    A missing attribute must not become ``0``. That would treat the lifetime
    counter as energy produced in the current period.
    """
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, str) and not raw.strip():
        return None
    try:
        return float(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def compute_period_energy(
    *,
    key: str,
    current_total: float,
    offset: float | None,
    marker: str | None,
    now: datetime,
    low_reads: int = 0,
) -> tuple[float | None, float, str, datetime | None, int]:
    """Compute period energy and updated offset/marker/last_reset/low streak.

    Returns ``(value_kwh, new_offset, new_marker, last_reset, low_reads)``.
    ``value_kwh`` is ``None`` when this sample is a dip that has not been
    confirmed yet. The caller keeps the previous period value. ``last_reset``
    is set when the period rolls, the offset is first anchored, or a low
    total has been seen :data:`ROLLBACK_CONFIRMATIONS` times in a row.
    """
    current_marker = period_marker_for(key, now)
    last_reset: datetime | None = None
    new_offset = offset
    streak = 0

    if marker != current_marker or new_offset is None:
        new_offset = float(current_total)
        last_reset = now
    elif float(current_total) + ROLLBACK_TOLERANCE < new_offset:
        streak = max(0, int(low_reads)) + 1
        if streak < ROLLBACK_CONFIRMATIONS:
            return None, new_offset, current_marker, None, streak
        new_offset = float(current_total)
        last_reset = now
        streak = 0

    assert new_offset is not None
    value = round(max(0.0, float(current_total) - new_offset), 2)
    return value, new_offset, current_marker, last_reset, streak
