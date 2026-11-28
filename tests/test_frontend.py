"""The Lovelace card is registered with the frontend and is valid JavaScript."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

from tests._loader import load

ROOT = Path(__file__).resolve().parents[1]
CARD = (
    ROOT
    / "custom_components"
    / "envertech_inverter"
    / "www"
    / "envertech-inverter-card.js"
)


def test_card_script_defines_the_picker_entry() -> None:
    """The module must register itself, or it never shows up as a card."""
    text = CARD.read_text(encoding="utf-8")
    assert 'customElements.define("envertech-inverter-card"' in text
    assert 'type: "envertech-inverter-card"' in text
    node = shutil.which("node")
    if node:
        subprocess.run([node, "--check", str(CARD)], check=True)


def test_register_card_serves_the_module_once() -> None:
    """Setup adds one static path and one extra module URL."""
    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager

    frontend = load("frontend")
    hass = SimpleNamespace()
    hass.data = {DATA_EXTRA_MODULE_URL: UrlManager(lambda *_args: None, [])}
    calls: list[object] = []

    async def _register(paths: object) -> None:
        calls.append(paths)

    hass.http = SimpleNamespace(async_register_static_paths=_register)

    async def _run() -> None:
        await frontend.async_register_card(hass)
        await frontend.async_register_card(hass)

    asyncio.run(_run())
    assert len(calls) == 1
    url = frontend.card_url(frontend.integration_version())
    assert url in hass.data[DATA_EXTRA_MODULE_URL].urls
    assert url.endswith("envertech-inverter-card.js?v=1.5.4")
