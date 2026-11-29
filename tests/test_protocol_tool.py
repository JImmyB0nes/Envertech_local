"""The read-only protocol script builds frames and stays executable."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "protocol" / "read_inverter.py"


def test_help_lists_the_read_commands() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    for name in ("discover", "read", "watch", "frame"):
        assert name in result.stdout


def test_frame_command_prints_the_known_request_without_a_socket() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "frame", "--sn", "12345678"],
        capture_output=True,
        text=True,
        check=True,
    )
    text = result.stdout
    assert "680020681077123456780000000000000000000000000000000000000000E016" in text
    assert "6800166810411234567800000000000000000000A016" in text
    assert "0x1137" in text


def test_frame_command_rejects_a_short_serial() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "frame", "--sn", "1234"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
