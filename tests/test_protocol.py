"""Unit tests for the dependency-free protocol helpers.

Pins the byte-exact and value-exact behaviour of the frame helpers so a
future change cannot silently alter what the sensors report.
"""

from __future__ import annotations

from tests._loader import load

protocol = load("protocol")

SN = "12345678"


def _frame(panels: int, control_code: int = 4177) -> list[int]:
    """Build a synthetic data-response frame with ``panels`` module blocks."""
    raw = [
        0x68,
        0x00,
        0x16,
        0x68,
        (control_code >> 8) & 0xFF,
        control_code & 0xFF,
        0x9A,
        0x1B,
        0x2C,
        0x3D,
        12,
        34,
        56,
        78,
        0,
        0,
        0,
        0,
        0,
        0,
    ]
    for i in range(panels):
        block = [0] * 32
        block[0:4] = [0xAA, 0xBB, 0xCC, 0xDD]
        block[6:8] = [(i * 10 + 5) >> 8 & 0xFF, (i * 10 + 5) & 0xFF]
        block[8:10] = [(i * 100 + 11) >> 8 & 0xFF, (i * 100 + 11) & 0xFF]
        block[10:14] = [0, 0, (i * 1000 + 12) >> 8 & 0xFF, (i * 1000 + 12) & 0xFF]
        block[14:16] = [0, 60]
        block[16:18] = [(i * 7 + 200) >> 8 & 0xFF, (i * 7 + 200) & 0xFF]
        block[18:20] = [0, 50]
        raw += block
    raw += [0, protocol.END_BYTE]
    total = len(raw)
    raw[1] = (total >> 8) & 0xFF
    raw[2] = total & 0xFF
    raw[-2] = protocol.check_cs(raw[:-2])
    return raw


def test_request_frame_matches_the_protocol_spec() -> None:
    frame = protocol.build_inverter_request(SN)
    assert frame[0] == 0x68 and frame[3] == 0x68
    assert frame[4:6] == b"\x10\x77"
    assert frame[6:10].hex() == SN.lower()
    assert frame[-1] == 0x16
    assert int.from_bytes(frame[1:3], "big") == len(frame)


def test_break_frame_and_length_field() -> None:
    frame = protocol.build_inverter_break_command(SN)
    assert frame[4:6] == b"\x10\x41"
    assert frame[-1] == 0x16
    assert int.from_bytes(frame[1:3], "big") == len(frame)


def test_checksum_is_additive_with_salt() -> None:
    assert protocol.check_cs(bytearray([0, 0, 0])) == 85
    assert protocol.check_cs(bytearray([1, 2, 3])) == (6 + 85) & 0xFF


def test_tx_encoding_is_uppercase_ascii_hex() -> None:
    assert protocol.encode_tx(bytes([0x68, 0x00, 0x16, 0x0A])) == b"6800160A"


def test_three_glued_live_frames_are_not_thirteen_panels() -> None:
    """Three frames stuck together fail the checksum, so they are not one frame.

    Parsing that buffer as a single frame used to invent 13 panels. Each frame
    on its own still describes four panels.
    """
    command = load("command")
    one = protocol.build_inverter_command(SN, 4177, payload=bytes(138))
    assert len(one) == 150
    glued = one + one + one
    assert protocol.parse_inverter_response(list(glued)) == ({}, None, None)
    frames, rest = command.split_frames(glued)
    assert rest == b""
    assert len(frames) == 3
    for frame in frames:
        data, count, code = protocol.parse_inverter_response(list(frame))
        assert code == 4177
        assert count == 4
        assert "0_power" in data
        assert "4_power" not in data


def test_invalid_input_yields_empty_frame_instead_of_raising() -> None:
    assert protocol.build_inverter_request("1234567") == b""
    assert protocol.build_inverter_request("ZZZZZZZZ") == b""
    assert protocol.build_inverter_command(SN, 70000) == b""
    assert protocol.build_inverter_powercontrol_command(SN, 300) == b""


def test_power_control_frame_carries_the_level() -> None:
    frame = protocol.build_inverter_powercontrol_command(SN, 42)
    assert frame[4:6] == b"\x11\x37"
    assert 42 in frame


def test_parse_reads_all_panel_values_and_totals() -> None:
    data, panels, control_code = protocol.parse_inverter_response(_frame(2))

    assert panels == 2
    assert control_code == 4177
    assert data["0_mi_sn"] == "aabbccdd"
    assert data["0_input_voltage"] == round(5 * 64 / 32768, 2)
    assert data["0_power"] == round(11 * 512 / 32768, 2)
    assert data["1_energy"] == round(1012 * 4 / 32768, 2)
    assert data["1_temperature"] == round(60 * 256 / 32768 - 40, 2)
    assert data["1_grid_voltage"] == round(207 * 512 / 32768, 2)
    assert data["1_frequency"] == round(50 * 128 / 32768, 2)
    assert data["total_power"] == round(data["0_power"] + data["1_power"], 2)
    assert data["total_energy"] == round(data["0_energy"] + data["1_energy"], 2)
    assert data["firmware_version"] == "12/56"


def test_zero_serial_block_is_not_a_panel() -> None:
    """An all-zero module block is padding, not a connected input.

    The gateway pads a data response beyond the real input count, and two
    readers on one port concatenate their replies. Either way the surplus
    blocks carry a serial of ``00000000``. Treating them as panels registers
    phantom inputs and sums their garbage energy into the totals, which is
    what turned a single frame into a 192.872 kWh jump on 29.11.
    """
    raw = _frame(6)
    for i in range(4, 6):
        base = 20 + i * 32
        raw[base : base + 32] = [0] * 32
    raw[-2] = protocol.check_cs(raw[:-2])

    data, panels, _ = protocol.parse_inverter_response(raw)

    assert "3_mi_sn" in data
    assert "4_mi_sn" not in data
    assert "5_mi_sn" not in data
    # only the real blocks reach panel_indices(), so no phantom entity is added
    assert panels == 4
    assert data["total_energy"] == round(
        sum(data[f"{i}_energy"] for i in range(4)), 2
    )
    assert data["total_power"] == round(sum(data[f"{i}_power"] for i in range(4)), 2)


def test_parse_handles_ack_short_and_unknown_frames() -> None:
    assert protocol.parse_inverter_response([0x68, 0]) == ({}, None, None)
    assert protocol.parse_inverter_response([]) == ({}, None, None)

    ack = _frame(1, control_code=4102)
    assert protocol.parse_inverter_response(ack) == ({}, None, 4102)

    unknown = _frame(1, control_code=999)
    assert protocol.parse_inverter_response(unknown) == ({}, None, 999)


def test_status_code_is_half_the_watts_on_evt1000() -> None:
    """Byte 14 of 0x1006 is the wire code. Without a serial, firmware picks the watts."""
    raw = [0] * 16
    raw[4] = 0x10
    raw[5] = 0x06
    raw[14] = 0x00
    assert protocol.status_limit_code(raw) == 0x00
    assert protocol.parse_status_response(raw) == 2000
    assert protocol.parse_status_response(raw, "164/125") == 2000
    assert protocol.parse_status_response(raw, "127/125") == 1000

    assert protocol.status_limit_code([0x10, 0x06]) is None


def test_serial_overrides_firmware_on_the_status_code() -> None:
    """A matching serial wins, including 800 W as 0x03 on an EVT1000."""
    raw = [0] * 16
    raw[4] = 0x10
    raw[5] = 0x06
    raw[14] = 0x00
    assert protocol.parse_status_response(raw, "164/125", "30719248") == 1000
    assert protocol.parse_status_response(raw, "127/125", "30852268") == 2000
    raw[14] = 0x03
    assert protocol.parse_status_response(raw, "164/125", "30719248") == 800
    assert protocol.parse_status_response(raw, "127/125", "30852268") is None


def test_ack_code_maps_600_w_differently_per_firmware() -> None:
    """0x01 is 1200 W on the EVT2000SE and 600 W on the EVT1000."""
    raw = [0] * 12
    raw[4] = 0x11
    raw[5] = 0x37
    raw[10] = 0x01
    assert protocol.ack_limit_code(raw) == 0x01
    assert protocol.parse_power_control_ack(raw) == 1200
    assert protocol.parse_power_control_ack(raw, "127/125") == 600
    raw[10] = 0x0D
    assert protocol.parse_power_control_ack(raw, "164/125", "30719248") == 900
    assert protocol.parse_power_control_ack(raw, "127/125", "30852268") is None


def test_truncated_frame_is_ignored() -> None:
    """A cut-off frame fails the checksum and must not publish a zero total."""
    raw = _frame(1)[: 20 + 32]
    assert protocol.parse_inverter_response(raw) == ({}, None, None)


def test_bad_checksum_is_ignored() -> None:
    raw = _frame(1)
    raw[-2] ^= 0xFF
    assert protocol.parse_inverter_response(raw) == ({}, None, None)


def test_frame_beyond_the_hardware_input_count_is_dropped() -> None:
    """A frame with more inputs than the box can have is not half real.

    Two readers on one port made the gateway answer twice over, and the two
    replies arrived as one frame with thirteen blocks. Publishing that sums
    unreadable energy into the lifetime counter, which is what turned into the
    192.872 kWh jump on 29.11. The frame is dropped whole and the next poll
    answers normally.
    """
    serial = "30852268"  # 2000 W hardware, four inputs
    data, count, code = protocol.parse_inverter_response(_frame(5), serial)
    assert data == {} and count is None and code == protocol.CONTROL_DATA_RESPONSE
    # the same frame without a known serial is kept, because there is nothing
    # to compare the input count against
    assert protocol.parse_inverter_response(_frame(5))[1] == 5
    assert protocol.parse_inverter_response(_frame(4), serial)[1] == 4


def test_pushed_telemetry_0x1004_is_read_like_a_data_reply() -> None:
    """Issue #27: some units only push 0x1004. Its header is not documented."""
    reply, panels, _ = protocol.parse_inverter_response(_frame(2))
    pushed, pushed_panels, code = protocol.parse_inverter_response(_frame(2, 0x1004))
    assert code == protocol.CONTROL_TELEMETRY
    assert pushed_panels == panels == 2
    assert pushed["total_energy"] == reply["total_energy"]
    assert "emeter_type" not in pushed
