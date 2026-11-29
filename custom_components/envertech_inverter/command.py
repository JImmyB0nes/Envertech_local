"""One-shot command exchange for status reads and setting the power limit.

The live data stream keeps its own long-lived socket. The inverter answers one
command per request on a given connection, so interleaving a ``0x1041`` status
read or a ``0x1137`` power-limit write into that socket would make the next
``0x1051`` data response ambiguous and could disturb the stream. A separate,
short-lived socket avoids that, and the streaming socket is never blocked by it.

``exchange`` opens, sends, and reads until the expected reply frame arrives.
Retries open a fresh socket each time, matching how the gateway itself handles
the status command. The caller passes the built frame and the control code it
expects back, so this module stays protocol-agnostic.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Awaitable

from .protocol import encode_tx, frame_checksum_ok

_LOGGER = logging.getLogger(__name__)

_START = 0x68
_DEFAULT_CONNECT_TIMEOUT = 10.0
_DEFAULT_RESPONSE_TIMEOUT = 15.0
_DEFAULT_RETRIES = 7
_DEFAULT_RETRY_DELAY = 8.0
_DEFAULT_CLOSE_TIMEOUT = 2.0
_READ_CHUNK = 4096
_MAX_FRAME = 2048
_MIN_FRAME = 8


def _control_code(frame: bytes) -> int | None:
    """Return the control code carried by a frame, or ``None`` if too short."""
    if len(frame) < 6:
        return None
    return int.from_bytes(frame[4:6], "big")


def split_frames(buffer: bytes) -> tuple[list[bytes], bytes]:
    """Return ``(frames, trailing_incomplete)`` from a raw buffer.

    Scans for the start byte, trusts the big-endian length field (the total
    frame length including checksum and end byte) and consumes exactly that
    many bytes. A length outside the sane range or a missing second start byte
    resyncs one byte forward so garbage cannot stall the caller forever.
    """
    frames: list[bytes] = []
    offset = 0
    size = len(buffer)
    while True:
        start = buffer.find(_START, offset)
        if start < 0:
            return frames, b""
        if size - start < 3:
            return frames, buffer[start:]
        total = int.from_bytes(buffer[start + 1 : start + 3], "big")
        if total < _MIN_FRAME or total > _MAX_FRAME:
            offset = start + 1
            continue
        if size - start < total:
            return frames, buffer[start:]
        if buffer[start + 3] != _START:
            offset = start + 1
            continue
        frames.append(buffer[start : start + total])
        offset = start + total


async def exchange(
    ip: str,
    port: int,
    request: bytes,
    expected_code: int,
    *,
    skip_codes: tuple[int, ...] = (),
    connect_timeout: float = _DEFAULT_CONNECT_TIMEOUT,
    response_timeout: float = _DEFAULT_RESPONSE_TIMEOUT,
    retries: int = _DEFAULT_RETRIES,
    retry_delay: float = _DEFAULT_RETRY_DELAY,
    open_connection: Callable[..., Awaitable[tuple]] = asyncio.open_connection,
) -> bytes | None:
    """Send ``request`` and return the first frame whose control code matches.

    ``request`` is a binary frame. It is written as uppercase ASCII hex, which
    is the encoding the inverter accepts; the reply stays binary.

    Frames whose code is in ``skip_codes`` (unsolicited data or break echoes)
    are ignored and the reader keeps waiting until ``response_timeout``. A
    socket that never delivers the expected frame, or a connection that dies
    mid-exchange, is retried on a fresh socket, up to ``retries`` attempts.
    The status read in particular answers on only a fraction of fresh
    connections, so a single quiet attempt must not give up. ``None`` is
    returned when no matching frame arrived, so the caller can surface a soft
    error rather than an exception.
    """
    for attempt in range(retries):
        if attempt:
            await asyncio.sleep(retry_delay)
        reader: asyncio.StreamReader | None = None
        writer: asyncio.StreamWriter | None = None
        try:
            reader, writer = await asyncio.wait_for(
                open_connection(ip, port), timeout=connect_timeout
            )
            writer.write(encode_tx(request))
            await asyncio.wait_for(writer.drain(), timeout=connect_timeout)
            buffer = b""
            loop = asyncio.get_event_loop()
            deadline = loop.time() + response_timeout
            while True:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    break
                try:
                    chunk = await asyncio.wait_for(
                        reader.read(_READ_CHUNK), timeout=remaining
                    )
                except asyncio.TimeoutError:
                    break
                if not chunk:
                    break
                buffer += chunk
                frames, buffer = split_frames(buffer)
                for frame in frames:
                    if not frame_checksum_ok(frame):
                        continue
                    code = _control_code(frame)
                    if code == expected_code:
                        return frame
                    if code in skip_codes:
                        continue
        except (OSError, asyncio.TimeoutError) as err:
            _LOGGER.debug(
                "Command attempt %d/%d to %s:%s failed: %s",
                attempt + 1,
                retries,
                ip,
                port,
                err,
            )
        finally:
            if writer is not None:
                try:
                    writer.close()
                    await asyncio.wait_for(
                        writer.wait_closed(), timeout=_DEFAULT_CLOSE_TIMEOUT
                    )
                except (OSError, asyncio.TimeoutError):
                    pass
    return None
