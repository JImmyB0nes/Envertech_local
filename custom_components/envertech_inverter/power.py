"""Power-limit code table for Envertech inverters.

The inverter's power-limitation command (``0x1137``) does not accept a watt
value; it takes a one-byte code that the firmware maps to a fixed output cap.
Byte 14 of the ``0x1006`` status frame and byte 10 of the ``0x1137``
acknowledgement carry that code.

Firmware ``164/125`` is the EVT2000SE (four inputs, 2000 W). Firmware
``127/125`` is the EVT1000 (two inputs, 1000 W). Both use the same wire
codes; the EVT1000 reads each code as half the watts.

Unknown firmware keeps the EVT2000SE table, which is what the integration
used before the two models were distinguished.

Kept as a pure data module (no Home Assistant import) so the mapping can be
unit-tested on its own.
"""

from __future__ import annotations

FIRMWARE_EVT1000 = "127/125"
FIRMWARE_EVT2000SE = "164/125"
MODEL_EVT1000 = "EVT1000"
MODEL_EVT2000SE = "EVT2000SE"
RATED_WATTS_EVT1000 = 1000
RATED_WATTS_EVT2000SE = 2000

# Wire code, EVT2000SE watts, EVT1000 watts. The compact steps are half.
_LIMIT_CODES: tuple[tuple[int, int, int], ...] = (
    (0x09, 600, 300),
    (0x0A, 800, 400),
    (0x01, 1200, 600),
    (0x0B, 1400, 700),
    (0x02, 1440, 720),
    (0x06, 1600, 800),
    (0x0C, 1640, 820),
    (0x07, 1800, 900),
    (0x00, 2000, 1000),
)

WATT_CODES: dict[int, int] = {evt2000: code for code, evt2000, _evt1000 in _LIMIT_CODES}

CODE_TO_WATTS: dict[int, int] = {code: evt2000 for code, evt2000, _evt1000 in _LIMIT_CODES}

LIMIT_OPTIONS: tuple[int, ...] = tuple(sorted(WATT_CODES))

MIN_LIMIT_WATTS: int = LIMIT_OPTIONS[0]
MAX_LIMIT_WATTS: int = LIMIT_OPTIONS[-1]


def is_evt1000(firmware: str | None) -> bool:
    """True when the live firmware string is the 1000 W model."""
    return firmware == FIRMWARE_EVT1000


def device_model(firmware: str | None) -> str:
    """Product name stored on the device, or the generic label until firmware arrives."""
    if firmware == FIRMWARE_EVT1000:
        return MODEL_EVT1000
    if firmware == FIRMWARE_EVT2000SE:
        return MODEL_EVT2000SE
    return "Microinverter"


def rated_watts(firmware: str | None) -> int:
    """Hardware rating used to scale the overview bars and gauge."""
    if is_evt1000(firmware):
        return RATED_WATTS_EVT1000
    return RATED_WATTS_EVT2000SE


def _watt_column(firmware: str | None) -> int:
    return 2 if is_evt1000(firmware) else 1


def limit_options(firmware: str | None = None) -> tuple[int, ...]:
    """Selectable watt steps for this firmware, lowest first."""
    column = _watt_column(firmware)
    return tuple(sorted(row[column] for row in _LIMIT_CODES))


def code_for_watts(watts: int, firmware: str | None = None) -> int | None:
    """Return the wire code for ``watts`` or ``None`` if not selectable.

    ``600`` is a step on both models, but it is a different code: ``0x09`` on
    the EVT2000SE and ``0x01`` on the EVT1000. The firmware argument decides
    which column is searched.
    """
    column = _watt_column(firmware)
    wanted = int(watts)
    for code, evt2000, evt1000 in _LIMIT_CODES:
        if (evt1000 if column == 2 else evt2000) == wanted:
            return code
    return None


def watts_for_code(code: int | None, firmware: str | None = None) -> int | None:
    """Return the watts a wire code stands for, or ``None`` if unknown.

    Unknown codes (a firmware that adds new steps, or a half-written frame)
    return ``None`` rather than raising, so a status read can never take the
    entity down. Without a recognised compact firmware the EVT2000SE watts
    are used.
    """
    if code is None:
        return None
    column = _watt_column(firmware)
    for row in _LIMIT_CODES:
        if row[0] == int(code):
            return row[column]
    return None


def limit_labels(firmware: str | None = None) -> tuple[str, ...]:
    """The ``select`` entity options, e.g. ``("600 W", "800 W", ...)``."""
    return tuple(f"{watts} W" for watts in limit_options(firmware))


def watts_from_label(label: str) -> int:
    """Inverse of :func:`limit_labels`.

    Parses the number out of a label so a user-edited option string with a
    stray space still works. Raises ``ValueError`` for a label that is not a
    plain number, which the select entity turns into a visible error.
    """
    return int(str(label).replace("W", "").strip())
