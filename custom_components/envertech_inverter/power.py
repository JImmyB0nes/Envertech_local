"""Power-limit tables for Envertech inverters.

The power-limit command (``0x1137``) does not accept a watt value. It takes a
one-byte code. EnverView 4.1.23 (``PowerControlActivity.loadList``) picks the
table from the serial number: the first digit and the third digit. ``0x00``
is the top step of that table, which is 1000 W or 2000 W only for some
families.

A matching serial wins over the firmware. Without a matching serial, firmware
``127/125`` uses the EVT1000 table (digits ``3`` and ``7``). Any other
firmware, including none, keeps the 2000 W table (digits ``3`` and ``8``).

``WATT_CODES``, ``CODE_TO_WATTS`` and ``LIMIT_OPTIONS`` stay the 2000 W table
so callers that do not pass a serial keep the previous default.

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

# One input of a micro-inverter contributes this much. Used to bound how many
# inputs a frame may plausibly carry.
PANEL_WATTS = 500

# Code, watts. Order is the app order. Families 3/6 and 3/8 share this table.
_EVT2000_STEPS: tuple[tuple[int, int], ...] = (
    (0x09, 600),
    (0x0A, 800),
    (0x01, 1200),
    (0x0B, 1400),
    (0x02, 1440),
    (0x06, 1600),
    (0x0C, 1640),
    (0x07, 1800),
    (0x00, 2000),
)

# Key is serial[0] + serial[2]. The app has no "EVT2000SE" string; that name
# is kept here for the 2000 W hardware. Every other name follows the app.
_PROFILES: dict[str, tuple[tuple[int, int], ...]] = {
    "34": ((0x09, 150), (0x0A, 200), (0x01, 300), (0x0B, 350), (0x02, 360), (0x00, 400)),
    "35": ((0x09, 300), (0x0A, 400), (0x01, 600), (0x0B, 700), (0x02, 720), (0x00, 800)),
    "36": _EVT2000_STEPS,
    "37": (
        (0x09, 300),
        (0x0A, 400),
        (0x01, 600),
        (0x0B, 700),
        (0x02, 720),
        (0x03, 800),
        (0x0C, 820),
        (0x0D, 900),
        (0x00, 1000),
    ),
    "38": _EVT2000_STEPS,
    "39": (
        (0x09, 150),
        (0x0A, 200),
        (0x01, 300),
        (0x0B, 350),
        (0x02, 360),
        (0x03, 400),
        (0x0C, 410),
        (0x0D, 450),
        (0x00, 500),
    ),
    "40": ((0x09, 600), (0x0A, 800), (0x01, 1200), (0x0B, 1400), (0x02, 1440), (0x00, 1600)),
    "41": (
        (0x09, 600),
        (0x0A, 800),
        (0x01, 1200),
        (0x0B, 1400),
        (0x02, 1440),
        (0x03, 1600),
        (0x0C, 1640),
        (0x00, 1800),
    ),
    "42": (
        (0x09, 600),
        (0x0A, 800),
        (0x01, 1200),
        (0x0B, 1400),
        (0x02, 1440),
        (0x06, 1600),
        (0x0C, 1640),
        (0x07, 1800),
        (0x04, 2000),
        (0x00, 2400),
    ),
    "43": ((0x09, 150), (0x0A, 200), (0x01, 300), (0x00, 350)),
    "44": (
        (0x09, 150),
        (0x0A, 200),
        (0x01, 300),
        (0x0B, 350),
        (0x02, 360),
        (0x03, 400),
        (0x00, 410),
    ),
    "45": (
        (0x09, 150),
        (0x0A, 200),
        (0x01, 300),
        (0x0B, 350),
        (0x02, 360),
        (0x03, 400),
        (0x0C, 410),
        (0x00, 450),
    ),
    "46": (
        (0x09, 600),
        (0x0A, 800),
        (0x01, 1200),
        (0x0B, 1400),
        (0x02, 1440),
        (0x06, 1600),
        (0x0C, 1640),
        (0x07, 1800),
        (0x04, 2000),
        (0x08, 2400),
        (0x00, 2500),
    ),
}

_PROFILE_MODELS: dict[str, str] = {
    "34": "EVT400",
    "35": "EVT800",
    "36": MODEL_EVT2000SE,
    "37": MODEL_EVT1000,
    "38": MODEL_EVT2000SE,
    "39": "EVT500",
    "40": "EVT1600",
    "41": "EVT1800",
    "42": "EVT2400",
    "43": "EVT350",
    "44": "EVT410",
    "45": "EVT450",
    "46": "EVT2500",
}

WATT_CODES: dict[int, int] = {watts: code for code, watts in _EVT2000_STEPS}
CODE_TO_WATTS: dict[int, int] = {code: watts for code, watts in _EVT2000_STEPS}
LIMIT_OPTIONS: tuple[int, ...] = tuple(sorted(WATT_CODES))
MIN_LIMIT_WATTS: int = LIMIT_OPTIONS[0]
MAX_LIMIT_WATTS: int = LIMIT_OPTIONS[-1]


def _profile_key(serial: str | None) -> str | None:
    """Return the two-digit family key, or ``None`` when the serial has none.

    Only the first and the third character count. Other characters are left
    in place so a cleaned digit string cannot shift the index.
    """
    if not isinstance(serial, str):
        return None
    text = serial.strip()
    if len(text) < 3:
        return None
    key = text[0] + text[2]
    if key in _PROFILES:
        return key
    return None


def _steps(firmware: str | None, serial: str | None) -> tuple[tuple[int, int], ...]:
    """Steps for this serial, or the firmware fallback when the serial is unknown."""
    key = _profile_key(serial)
    if key is None and firmware == FIRMWARE_EVT1000:
        key = "37"
    if key is None:
        key = "38"
    return _PROFILES[key]


def is_evt1000(firmware: str | None) -> bool:
    """True when the live firmware string is the 1000 W fallback model."""
    return firmware == FIRMWARE_EVT1000


def device_model(firmware: str | None = None, serial: str | None = None) -> str:
    """Product name stored on the device.

    A matching serial wins. Otherwise firmware ``127/125`` is an EVT1000 and
    ``164/125`` is an EVT2000SE. Anything else stays the generic label until
    one of those is known.
    """
    key = _profile_key(serial)
    if key is not None:
        return _PROFILE_MODELS[key]
    if firmware == FIRMWARE_EVT1000:
        return MODEL_EVT1000
    if firmware == FIRMWARE_EVT2000SE:
        return MODEL_EVT2000SE
    return "Microinverter"


def rated_watts(firmware: str | None = None, serial: str | None = None) -> int:
    """Hardware rating used to scale the overview bars and gauge."""
    return max(watts for _code, watts in _steps(firmware, serial))


def limit_options(firmware: str | None = None, serial: str | None = None) -> tuple[int, ...]:
    """Selectable watt steps for this inverter, lowest first."""
    return tuple(sorted(watts for _code, watts in _steps(firmware, serial)))


def code_for_watts(
    watts: int, firmware: str | None = None, serial: str | None = None
) -> int | None:
    """Return the wire code for ``watts`` or ``None`` if it is not a step.

    ``600`` is a step on both of the known models, but it is a different code:
    ``0x09`` on the 2000 W table and ``0x01`` on the EVT1000 table. On an
    EVT1000, 800 W is ``0x03`` and 900 W is ``0x0D``.
    """
    wanted = int(watts)
    for code, step in _steps(firmware, serial):
        if step == wanted:
            return code
    return None


def watts_for_code(
    code: int | None, firmware: str | None = None, serial: str | None = None
) -> int | None:
    """Return the watts a wire code stands for, or ``None`` if it is not a step.

    A code from another family (``0x06`` on an EVT1000) is unknown. The select
    then keeps its last value instead of showing a watt figure from the wrong
    table.
    """
    if code is None:
        return None
    wanted = int(code)
    for step_code, watts in _steps(firmware, serial):
        if step_code == wanted:
            return watts
    return None


def panel_limit(serial: str | None) -> int | None:
    """Highest plausible number of inputs for this serial, or ``None`` if unknown.

    Every step table tops out at the hardware rating, and one input contributes
    at most 500 W, so the rating divided by that, rounded up, bounds the number
    of inputs. Rounding down would drop every frame of the models whose inputs
    are smaller: an EVT800 has two inputs, an EVT1600 and an EVT1800 have four.
    A frame claiming more is a corrupted or concatenated reply.

    ``None`` means the serial matches no known family. Without that match the
    rating is only a guess, and guessing wrong would drop real panels, so no
    limit is applied then.
    """
    if _profile_key(serial) is None:
        return None
    rating = max(watts for _code, watts in _steps(None, serial))
    return -(-rating // PANEL_WATTS)


def limit_labels(firmware: str | None = None, serial: str | None = None) -> tuple[str, ...]:
    """The ``select`` entity options, e.g. ``("600 W", "800 W", ...)``."""
    return tuple(f"{watts} W" for watts in limit_options(firmware, serial))


def watts_from_label(label: str) -> int:
    """Inverse of :func:`limit_labels`.

    Parses the number out of a label so a user-edited option string with a
    stray space still works. Raises ``ValueError`` for a label that is not a
    plain number, which the select entity turns into a visible error.
    """
    return int(str(label).replace("W", "").strip())
