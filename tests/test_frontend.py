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


def test_series_names_follow_the_panel_index() -> None:
    """A panel dropped from the chart must not shift the names of the others.

    multiChart only draws series with more than one point, so a panel that was
    offline for most of the day disappears from the result. _nameSeries used to
    re-label by array position, which shifted every later name onto the wrong
    input. The fix carries the original panel index through the chart metadata.
    """
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    assert "panelIndex: item.panelIndex," in text, "multiChart must keep panelIndex"
    assert "panelIndex: index === 0 ? undefined : index - 1," in text
    assert "item.panelIndex !== undefined" in text, "_nameSeries must key off panelIndex"

    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const meta = multiChart(["
        "{color:'#f6b21a',wide:true,name:'Gesamt',points:[{t:0,v:0},{t:1e6,v:5}]},"
        "{color:'#111',wide:false,name:'alt',points:[{t:0,v:1},{t:1e6,v:2}],panelIndex:0},"
        "{color:'#222',wide:false,name:'x',points:[{t:0,v:1}],panelIndex:1},"
        "{color:'#333',wide:false,name:'alt',points:[{t:0,v:1},{t:1e6,v:4}],panelIndex:2},"
        "], 'de').meta;"
        "console.log(meta.series.map((s) => String(s.panelIndex)).join(','));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    # The one-point panel is dropped; the survivor keeps its own index 2.
    assert result.stdout.strip() == "undefined,0,2"


def test_bars_and_gauge_use_the_rated_watts() -> None:
    """Bars fill against the hardware rating, and the gauge adds one rating per inverter."""
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const rows = ["
        "shareWidth(304.92, INVERTER_WATTS).toFixed(2),"
        "shareWidth(85.36, PANEL_WATTS).toFixed(2),"
        "shareWidth(0, INVERTER_WATTS),"
        "shareWidth(2500, INVERTER_WATTS),"
        "ratedWatts(4),"
        "ratedWatts(1),"
        "].join('|');"
        "console.log(rows);"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "15.25|17.07|0|100|8000|2000"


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
    version = frontend.integration_version()
    assert url.endswith(f"envertech-inverter-card.js?v={version}")
