"""Power-limit code table for Envertech inverters.

The inverter's power-limitation command (``0x1137``) does not accept a watt
value; it takes a one-byte code that the firmware maps to a fixed output cap.
The table below is the mapping the firmware uses: byte 14 of the ``0x1006``
status frame and byte 10 of the ``0x1137`` acknowledgement carry the code
currently in effect.

Kept as a pure data module (no Home Assistant import) so the mapping can be
unit-tested on its own.
"""

from __future__ import annotations

_LIMIT_CODES: tuple[tuple[int, int], ...] = (
    (600, 0x09),
    (800, 0x0A),
    (1200, 0x01),
    (1400, 0x0B),
    (1440, 0x02),
    (1600, 0x06),
    (1640, 0x0C),
    (1800, 0x07),
    (2000, 0x00),
)

WATT_CODES: dict[int, int] = {watts: code for watts, code in _LIMIT_CODES}

CODE_TO_WATTS: dict[int, int] = {code: watts for watts, code in _LIMIT_CODES}

LIMIT_OPTIONS: tuple[int, ...] = tuple(sorted(WATT_CODES))

MIN_LIMIT_WATTS: int = LIMIT_OPTIONS[0]
MAX_LIMIT_WATTS: int = LIMIT_OPTIONS[-1]


def code_for_watts(watts: int) -> int | None:
    """Return the wire code for ``watts`` or ``None`` if not selectable."""
    return WATT_CODES.get(int(watts))


def watts_for_code(code: int | None) -> int | None:
    """Return the watts a wire code stands for, or ``None`` if unknown.

    Unknown codes (a firmware that adds new steps, or a half-written frame)
    return ``None`` rather than raising, so a status read can never take the
    entity down.
    """
    if code is None:
        return None
    return CODE_TO_WATTS.get(int(code))


def limit_labels() -> tuple[str, ...]:
    """The ``select`` entity options, e.g. ``("600 W", "800 W", ...)``."""
    return tuple(f"{watts} W" for watts in LIMIT_OPTIONS)


def watts_from_label(label: str) -> int:
    """Inverse of :func:`limit_labels`.

    Parses the number out of a label so a user-edited option string with a
    stray space still works. Raises ``ValueError`` for a label that is not a
    plain number, which the select entity turns into a visible error.
    """
    return int(label.replace("W", "").strip())
