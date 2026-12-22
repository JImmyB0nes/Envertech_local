"""Envertech inverter wire protocol (stdlib only, no third-party dependency).

All frame handling is done with the standard library so the integration can be
installed on any Home Assistant OS release, including builds on Python 3.12+
where C extensions that were last released years ago cannot be built at all.

The helpers below cover command building, the additive frame checksum, module
data parsing, and the short command exchanges used for status reads and
power-limit writes.
"""

from __future__ import annotations

import logging

from .power import panel_limit, watts_for_code

_LOGGER = logging.getLogger(__name__)

CONTROL_DATA_REQUEST = 4215
CONTROL_BREAK = 4161
CONTROL_POWER_CONTROL = 4407
CONTROL_DATA_RESPONSE = 4177
CONTROL_ACK = 4102
# Telemetry some units push on their own (0x1004). Same input blocks as 0x1051.
CONTROL_TELEMETRY = 4100
DATA_CODES = (CONTROL_DATA_RESPONSE, CONTROL_TELEMETRY)

END_BYTE = 0x16
CHECKSUM_SALT = 85


def check_cs(byte_array: bytes | bytearray | list[int]) -> int:
    """Return the frame checksum (simple additive checksum with salt)."""
    return (sum(byte_array) + CHECKSUM_SALT) & 0xFF


def frame_checksum_ok(raw: bytes | bytearray | list[int]) -> bool:
    """True when ``raw`` is a whole frame whose checksum and end byte match.

    A bad frame is ignored. Accepting it would publish a nonsense total and
    the period sensors would treat that as a counter reset.
    """
    if raw is None or len(raw) < 8:
        return False
    if raw[0] != 0x68 or raw[3] != 0x68 or raw[-1] != END_BYTE:
        return False
    return check_cs(raw[:-2]) == raw[-2]


def encode_tx(frame: bytes) -> bytes:
    """Encode a command frame for the wire.

    The inverter expects every command as uppercase ASCII hex (``0x68`` goes
    out as the two characters ``68``) and answers in raw binary. The checksum
    is part of the binary frame and is calculated before this step.
    """
    return frame.hex().upper().encode("ascii")


def build_inverter_command(
    current_id_hex: str,
    control_code_int: int,
    payload: bytes = b"",
    payload_padding: int = 0,
) -> bytes:
    """Build a protocol-compliant inverter command frame.

    ``current_id_hex`` is the 8-character hex serial of the inverter, e.g.
    ``"9A1B2C3D"``. Returns ``b""`` for malformed input so a bad serial can
    never crash a running stream.
    """
    if len(current_id_hex) != 8:
        _LOGGER.error(
            "Inverter ID hex string must be exactly 8 characters long, got %s",
            len(current_id_hex),
        )
        return b""
    try:
        control_code_bytes = control_code_int.to_bytes(2, "big")
    except OverflowError:
        _LOGGER.error("Control code %s is out of range", control_code_int)
        return b""

    data = bytearray()
    data.append(0x68)
    data.append(0x00)
    data.append(0x00)
    data.append(0x68)
    data += control_code_bytes
    try:
        data += bytes.fromhex(current_id_hex)
    except ValueError:
        _LOGGER.error("Inverter ID %r is not valid hex", current_id_hex)
        return b""
    data += payload
    data += bytes([0x00] * payload_padding)

    total_length = len(data) + 2
    data[1] = (total_length >> 8) & 0xFF
    data[2] = total_length & 0xFF

    data.append(check_cs(data))
    data.append(END_BYTE)
    return bytes(data)


def build_inverter_request(current_id_hex: str) -> bytes:
    """Data request (control code 4215 / 0x1077)."""
    return build_inverter_command(
        current_id_hex=current_id_hex,
        control_code_int=CONTROL_DATA_REQUEST,
        payload_padding=20,
    )


def build_inverter_break_command(current_id_hex: str) -> bytes:
    """Disconnect/break command (control code 4161 / 0x1041)."""
    return build_inverter_command(
        current_id_hex=current_id_hex,
        control_code_int=CONTROL_BREAK,
        payload_padding=10,
    )


def build_inverter_status_request(current_id_hex: str) -> bytes:
    """Status request (control code 4161 / 0x1041), answered by ``0x1006``.

    Same opcode as the break command above: the inverter answers a freshly
    opened connection that sends it with a status frame carrying the currently
    set power limit, while on an established live-data connection the same
    opcode closes the session. Keeping the clearer name here makes the call
    sites self-documenting.
    """
    return build_inverter_command(
        current_id_hex=current_id_hex,
        control_code_int=CONTROL_BREAK,
        payload_padding=10,
    )


def build_inverter_powercontrol_command(current_id_hex: str, level: int) -> bytes:
    """Power control command (control code 4407 / 0x1137)."""
    if not 0 <= level <= 255:
        _LOGGER.error("Level %s out of valid byte range (0-255).", level)
        return b""
    return build_inverter_command(
        current_id_hex=current_id_hex,
        control_code_int=CONTROL_POWER_CONTROL,
        payload=bytes([level]),
    )


def frame_serial(raw: bytes | bytearray | list[int]) -> str:
    """Inverter id of a frame as 8 uppercase hex characters."""
    return bytes(raw[6:10]).hex().upper()


def _frame_code(raw: list[int], index: int, control_code: int) -> int | None:
    """Return one code byte when the frame is long enough and has that control code."""
    if not raw or len(raw) <= index:
        return None
    if int.from_bytes(raw[4:6], "big") != control_code:
        return None
    return int(raw[index])


def status_limit_code(raw: list[int]) -> int | None:
    """Wire code in byte 14 of a ``0x1006`` status frame, or ``None``."""
    return _frame_code(raw, 14, CONTROL_ACK)


def ack_limit_code(raw: list[int]) -> int | None:
    """Wire code echoed in byte 10 of a ``0x1137`` acknowledgement, or ``None``."""
    return _frame_code(raw, 10, CONTROL_POWER_CONTROL)


def parse_status_response(
    raw: list[int], firmware: str | None = None, serial: str | None = None
) -> int | None:
    """Return the currently set power limit in watts from a ``0x1006`` frame.

    The inverter replies to the status request (``0x1041``) with a 32-byte
    ``0x1006`` frame whose byte 14 is the watt code currently in effect. Byte
    10 of the same frame shape is always ``0x00`` and is *not* the code.
    ``serial`` picks the watt table. ``firmware`` is the fallback when the
    serial has no table.

    ``None`` is returned for frames that are too short, carry a different
    control code or hold a code this table does not describe, so a status
    read never raises and the entity simply keeps its last known value.
    """
    return watts_for_code(status_limit_code(raw), firmware, serial)


def parse_power_control_ack(
    raw: list[int], firmware: str | None = None, serial: str | None = None
) -> int | None:
    """Return the watts confirmed by a ``0x1137`` acknowledgement frame.

    The inverter answers the power-limit command with the same control code and
    echoes the applied code in byte 10, so the reply can be verified against
    what was sent instead of trusting that the write went through.
    """
    return watts_for_code(ack_limit_code(raw), firmware, serial)


def _to_int16(byte1: int, byte2: int) -> int:
    return byte1 * 256 + byte2


def _to_int32(byte1: int, byte2: int, byte3: int, byte4: int) -> int:
    return (byte1 << 24) + (byte2 << 16) + (byte3 << 8) + byte4


def parse_module_data(raw: list[int], offset: dict[str, int]) -> dict[str, object] | None:
    """Parse one 32-byte module block; ``None`` if the block is truncated."""
    try:
        return {
            "mi_sn": "".join(
                f"{raw[offset['mi_sn'] + i]:02x}" for i in range(4)
            ),
            "input_voltage": _to_int16(
                raw[offset["input_voltage"]], raw[offset["input_voltage"] + 1]
            )
            * 64
            / 32768,
            "power": _to_int16(raw[offset["power"]], raw[offset["power"] + 1])
            * 512
            / 32768,
            "energy": _to_int32(
                raw[offset["energy"]],
                raw[offset["energy"] + 1],
                raw[offset["energy"] + 2],
                raw[offset["energy"] + 3],
            )
            * 4
            / 32768,
            "temperature": _to_int16(
                raw[offset["temperature"]], raw[offset["temperature"] + 1]
            )
            * 256
            / 32768
            - 40,
            "grid_voltage": _to_int16(
                raw[offset["grid_voltage"]], raw[offset["grid_voltage"] + 1]
            )
            * 512
            / 32768,
            "frequency": _to_int16(raw[offset["frequency"]], raw[offset["frequency"] + 1])
            * 128
            / 32768,
        }
    except IndexError:
        return None


def parse_inverter_response(
    raw: list[int], serial: str | None = None
) -> tuple[dict[str, object], int | None, int | None]:
    """Parse a raw response frame into ``(data, number_of_panels, control_code)``.

    Panel values are keyed ``"<index>_<key>"``. Totals are summed into
    ``total_power`` / ``total_energy``. Frames that carry no data (acknowledgements,
    unknown control codes) yield an empty dict.

    With a ``serial`` of a known family, a frame carrying more inputs than the
    hardware can have is dropped whole. Guessing which half is real would
    publish wrong totals either way, and one such frame is what turned into
    the 192.872 kWh jump on 29.11.
    """
    if not frame_checksum_ok(raw) or len(raw) < 22:
        return {}, None, None

    control_code = int.from_bytes(raw[4:6], "big")
    data: dict[str, object] = {}
    number_of_panels: int | None = None

    if control_code in DATA_CODES:
        number_of_panels = (len(raw) - 22) // 32
        blocks: list[tuple[int, dict[str, object]]] = []
        for i in range(number_of_panels):
            base = 20 + i * 32
            offset = {
                "mi_sn": base,
                "input_voltage": base + 6,
                "power": base + 8,
                "energy": base + 10,
                "temperature": base + 14,
                "grid_voltage": base + 16,
                "frequency": base + 18,
            }
            parsed = parse_module_data(raw, offset)
            if parsed:
                blocks.append((i, parsed))

        # A module block whose serial is empty is not a connected panel. The
        # gateway pads a response beyond the real input count, and two readers
        # on one port make it answer twice over, so the surplus blocks carry an
        # all-zero serial. Publishing those registers phantom inputs and sums
        # their unreadable energy into the totals, which is what turned a single
        # frame into a 192.872 kWh jump. A frame that carries no serial at all
        # is kept as it is, because then there is nothing to compare against.
        if any(parsed.get("mi_sn") != "0" * 8 for _, parsed in blocks):
            blocks = [
                (i, parsed) for i, parsed in blocks if parsed.get("mi_sn") != "0" * 8
            ]

        # A frame that carries more inputs than the hardware can have is not
        # half real panels: either half would publish wrong totals. With a
        # serial of a known family the rating is known, so the whole frame is
        # dropped and the next poll answers normally. This is the bound that
        # keeps one concatenated reply from becoming 13 inputs and a 192.872
        # kWh jump, and unlike dropping blocks by serial it cannot discard a
        # real panel that happens to report a serial equal to another.
        limit = panel_limit(serial)
        if limit is not None and len(blocks) > limit:
            _LOGGER.warning(
                "Frame from %s carries %s inputs, the hardware has at most %s; "
                "dropping the frame",
                serial,
                len(blocks),
                limit,
            )
            return {}, None, control_code

        number_of_panels = len(blocks)
        for index, parsed in blocks:
            for key, value in parsed.items():
                data[f"{index}_{key}"] = (
                    round(value, 2) if isinstance(value, (int, float)) else value
                )

        if blocks:
            for key in ("power", "energy"):
                total = sum(
                    data.get(f"{index}_{key}", 0) for index, _ in blocks
                )
                data[f"total_{key}"] = round(total, 2)

        if control_code == CONTROL_DATA_RESPONSE:
            data["firmware_version"] = f"{raw[10]}/{raw[12]}"
            data["emeter_type"] = raw[14]
            data["mi_phase"] = raw[15]
            data["anti_backfeed_enabled"] = raw[16] == 1
        elif blocks:
            # Only the input blocks of 0x1004 are known, not its header. Every
            # block repeats the firmware in bytes 4 and 5.
            base = 20 + blocks[0][0] * 32
            data["firmware_version"] = f"{raw[base + 4]}/{raw[base + 5]}"

    elif control_code == CONTROL_ACK:
        data = {}
        number_of_panels = None

    else:
        data = {}
        number_of_panels = None

    return data, number_of_panels, control_code
