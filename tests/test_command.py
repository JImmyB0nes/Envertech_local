"""Unit tests for the command socket (Home Assistant free).

The command socket reads raw bytes that may be a whole frame, several frames,
a partial tail or garbage. The framer has to find frame boundaries purely from
the protocol: start byte ``0x68`` at the beginning, a big-endian length field
in bytes 1..2 that gives the total frame length, a second start byte at offset
3, and a sane length range.

These tests pin that resynchronisation so a corrupted byte cannot stall the
caller forever. The framer has no Home Assistant imports and no network
dependency.
"""

from __future__ import annotations

import asyncio

from tests._loader import load

cmd = load("command")

_START = 0x68
_MIN = 8
_MAX = 2048


def frame(total: int, control: int = 0x1234, fill: bytes = b"\x00") -> bytes:
    """Build a valid frame of ``total`` bytes with a given control code."""
    protocol = load("protocol")
    body = bytearray([_START, (total >> 8) & 0xFF, total & 0xFF, _START])
    body += control.to_bytes(2, "big")
    body += fill
    while len(body) < total:
        body.append(0x01)
    body = body[:total]
    if total >= 2:
        body[-1] = protocol.END_BYTE
        body[-2] = protocol.check_cs(body[:-2])
    return bytes(body)


def test_empty_buffer_returns_nothing() -> None:
    assert cmd.split_frames(b"") == ([], b"")


def test_single_complete_frame() -> None:
    data = frame(16)
    assert cmd.split_frames(data) == ([data], b"")


def test_two_frames_are_separated() -> None:
    first = frame(10)
    second = frame(12)
    assert cmd.split_frames(first + second) == ([first, second], b"")


def test_partial_tail_is_kept_as_trailing() -> None:
    data = frame(16)
    assert cmd.split_frames(data + data[:5]) == ([data], data[:5])


def test_trailing_incomplete_only_frame() -> None:
    data = frame(20)
    assert cmd.split_frames(data[:9]) == ([], data[:9])


def test_garbage_before_frame_is_resynced() -> None:
    data = frame(14)
    assert cmd.split_frames(b"abc" + data) == ([data], b"")


def test_length_too_small_is_resynced() -> None:
    bad = bytearray(frame(16))
    bad[1] = 0x00
    bad[2] = 0x04
    good = frame(12)
    assert cmd.split_frames(bytes(bad) + good) == ([good], b"")


def test_length_too_large_is_resynced() -> None:
    bad = bytearray(frame(16))
    bad[1] = 0xFF
    bad[2] = 0xFF
    good = frame(12)
    assert cmd.split_frames(bytes(bad) + good) == ([good], b"")


def test_missing_second_start_byte_is_resynced() -> None:
    bad = bytearray(frame(16))
    bad[3] = 0x00
    good = frame(12)
    assert cmd.split_frames(bytes(bad) + good) == ([good], b"")


def test_leading_start_byte_with_wrong_length() -> None:
    good = frame(12)
    assert cmd.split_frames(bytes([_START]) + good) == ([good], b"")


def test_all_garbage_without_start_byte() -> None:
    assert cmd.split_frames(b"\x00\x01\x02") == ([], b"")


def test_control_code_helper() -> None:
    assert cmd._control_code(frame(16)) == 0x1234
    assert cmd._control_code(b"\x68") is None


def test_minimum_length_boundary() -> None:
    ok = frame(_MIN)
    assert cmd.split_frames(ok) == ([ok], b"")


def test_just_below_minimum_is_resynced() -> None:
    bad = bytearray(frame(10))
    bad[1] = 0x00
    bad[2] = _MIN - 1
    assert cmd.split_frames(bytes(bad)) == ([], b"")


class _Reader:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload
        self._sent = False

    async def read(self, _size: int) -> bytes:
        if self._sent:
            return b""
        self._sent = True
        return self._payload


class _Writer:
    def __init__(self, sent: list[bytes]) -> None:
        self._sent = sent

    def write(self, data: bytes) -> None:
        self._sent.append(bytes(data))

    async def drain(self) -> None:
        return None

    def close(self) -> None:
        return None

    async def wait_closed(self) -> None:
        return None


def test_exchange_sends_ascii_hex_and_retries_a_quiet_socket() -> None:
    """A fresh status socket often stays silent. That must not be the last try."""
    good = frame(16, control=0x1006)
    request = bytes.fromhex("68001668104112345678")
    opens = {"n": 0}
    sent: list[bytes] = []

    async def open_connection(_ip: str, _port: int):
        opens["n"] += 1
        payload = b"" if opens["n"] == 1 else good
        return _Reader(payload), _Writer(sent)

    async def run() -> bytes | None:
        return await cmd.exchange(
            "127.0.0.1",
            1,
            request,
            0x1006,
            retries=3,
            retry_delay=0,
            response_timeout=0.2,
            connect_timeout=0.2,
            open_connection=open_connection,
        )

    assert asyncio.run(run()) == good
    assert opens["n"] == 2
    encoded = request.hex().upper().encode("ascii")
    assert sent == [encoded, encoded]
