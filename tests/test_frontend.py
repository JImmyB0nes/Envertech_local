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
    input. The fix carries the hardware panel index through the chart metadata,
    so a hidden input does not renumber the series that remain.
    """
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    assert "panelIndex: item.panelIndex," in text, "multiChart must keep panelIndex"
    assert "panel.hardwareIndex" in text
    assert "panelIndex: index === 0 ? undefined : hw," in text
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


def test_overview_rating_follows_each_inverter_serial() -> None:
    """One EVT1000 plus three EVT2000SE is 7000 W. An unknown serial stays 2000 W."""
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    assert "ratedWatts(devices, hass)" in text
    assert "deviceRatedWatts(hass, item)" in text
    assert "attributes.rated_power" in text, "the card must prefer the published rating"
    assert "serialFromUniqueId" in text
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const hass = {states: {"
        "'sensor.a_fw': {state: '164/125'},"
        "'sensor.b_fw': {state: '164/125'},"
        "'sensor.c_fw': {state: 'unknown'},"
        "'sensor.d_fw': {state: 'unavailable'},"
        "}};"
        "const devices = ["
        "{serial: '30719248', map: {firmware_version: 'sensor.a_fw'}},"
        "{serial: '30852268', map: {firmware_version: 'sensor.b_fw'}},"
        "{serial: '30852268', map: {firmware_version: 'sensor.b_fw'}},"
        "{serial: '30852268', map: {firmware_version: 'sensor.b_fw'}},"
        "];"
        "const unknown = [{map: {firmware_version: 'sensor.c_fw'}}];"
        "const offline = [{serial: '', map: {firmware_version: 'sensor.d_fw'}}];"
        "console.log(["
        "inverterWatts('30719248', '164/125'),"
        "inverterWatts('30852268', '127/125'),"
        "inverterWatts('', '127/125'),"
        "inverterWatts('', ''),"
        "inverterWatts('41234567', ''),"
        "ratedWatts(devices, hass),"
        "ratedWatts(unknown, hass),"
        "ratedWatts(offline, hass),"
        "ratedWatts(4),"
        "serialFromUniqueId('Envertech API_30852268_firmware_version'),"
        "serialFromUniqueId('Envertech API_30719248_P0_power'),"
        "].join('|'));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == (
        "1000|2000|1000|2000|2400|7000|2000|2000|8000|30852268|30719248"
    )


def test_card_hides_inputs_without_live_power() -> None:
    """Ghost inputs stay in the registry, but the card drops them while others report."""
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const panels = [0,1,2,3,4,5,6,7,8,9,10,11,12].map((i) => ({i}));"
        "const live = new Set([0,1,2,3]);"
        "const shown = livePanels(panels, (panel) => live.has(panel.i));"
        "const offline = livePanels(panels, () => false);"
        "const partial = livePanels(panels, (panel) => panel.i !== 1 && panel.i < 4);"
        "console.log([shown.map((p) => p.i).join(','), offline.length, partial.map((p) => p.hardwareIndex).join(',')].join('|'));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "0,1,2,3|0|0,2,3"


def test_card_shows_nothing_when_no_input_reports() -> None:
    """A silent inverter must not make the input count follow the registry.

    Until 1.5.19 the card fell back to every registered panel once none of
    them answered. A phantom that only ever existed in the entity registry
    then showed up every night and disappeared at sunrise, which looked like
    an intermittent fault. Showing nothing is the honest answer while the box
    is dark.
    """
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const panels = [0,1,2,3,4,5,6,7,8,9,10,11,12].map((i) => ({i}));"
        "console.log(livePanels(panels, () => false).length);"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "0"


def test_panel_index_survives_a_gap_in_the_registry() -> None:
    """A removed panel must not renumber the ones after it.

    Panels are built from a Map keyed by the registry index, so a gap from a
    deleted input shifts the array position of everything behind it. The card
    carries the registry index along as ``panelIndex`` and prefers it, so the
    name, colour and chart series of an input stay on that input.
    """
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const panels = [{panelIndex: 0}, {panelIndex: 1}, {panelIndex: 3}];"
        "const shown = livePanels(panels, () => true);"
        "console.log(shown.map((p) => p.hardwareIndex).join(','));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "0,1,3"


def test_overview_row_shows_each_power_limit() -> None:
    """The combined view labels every inverter with the limit that is set."""
    text = CARD.read_text(encoding="utf-8")
    assert 'data-slot="pcap-${index}"' in text
    assert 'data-slot="pmodel-${index}"' in text
    assert 'class="src-meta"' in text
    assert "item.map.power_limit" in text
    assert "cap.hidden = text === \"—\"" in text
    assert "inverterModel(item.serial, firmwareOf(hass, item), item.model)" in text
    node = shutil.which("node")
    if not node:
        return
    head = text[: text.index("class EnvertechInverterCard")]
    script = (
        f"{head}\n"
        "console.log(["
        "inverterModel('30719248', '164/125', 'Microinverter'),"
        "inverterModel('30852268', '127/125', ''),"
        "inverterModel('', '127/125', 'Microinverter'),"
        "inverterModel('', '', 'Microinverter'),"
        "inverterModel('41234567', '', ''),"
        "].join('|'));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "EVT1000|EVT2000SE|EVT1000||EVT2400"


def test_row_mate_is_the_card_beside_this_one() -> None:
    """Two-column rows are pairs: 0 with 1, 2 with 3, and the last odd card is alone."""
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "console.log([rowMate(0, 4), rowMate(1, 4), rowMate(2, 4), rowMate(3, 4), String(rowMate(2, 3))].join('|'));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "1|0|3|2|null"
    assert "rowMate(index, count)" in text


def test_month_bars_cover_each_day_so_far() -> None:
    """The month chart is one bar per day from the 1st through today."""
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const now = new Date(2026, 10, 29, 15, 0, 0);"
        "const month = monthSoFar(now);"
        "const buckets = new Map([[new Date(2026, 10, 2).setHours(0,0,0,0), 1.5]]);"
        "const rows = daySeries(month.start, month.count, buckets, 'de', false);"
        "console.log([month.count, rows.length, rows[0].label, rows[1].value, rows[28].label].join('|'));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "29|29|1|1.5|29"


def test_quiet_row_shows_context_for_peak_month_and_year() -> None:
    """The three quiet tiles carry a second line and a meter, not just a number."""
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    for slot in ("peaksub", "monthsub", "yearsub", "peakbar", "monthbar", "yearbar"):
        assert f'data-slot="{slot}"' in text
    assert "_fillQuiet(hass, overview, devices, map, ratedCap)" in text
    script = (
        f"{head}\n"
        "const now = new Date(2026, 10, 29, 15, 0, 0);"
        "const monthStart = monthSoFar(now).start;"
        "const yearStart = new Date(now.getFullYear(), 0, 1);"
        "const days = [daysInto(monthStart, now), daysInto(yearStart, now)];"
        "const midnight = new Date(2026, 10, 29).getTime();"
        "const at = new Date(2026,10,29,13,12).getTime();"
        "const peak = peakSince([{t: midnight - 60000, v: 5000}, {t: midnight, v: 900}, {t: at, v: 2240}], midnight);"
        "const same = peakMoment(2240, 2240, at, 800) === at;"
        "const newer = peakMoment(2300, 2240, at, 2300);"
        "const dropped = peakMoment(2300, 2240, at, 800);"
        "const waiting = peakMoment(2240, null, null, 2240);"
        "const stale = freshPeak(2240, midnight - 60000, midnight);"
        "const kept = freshPeak(2240, at, midnight);"
        "console.log(days.join('|') + '|' + peak.v + '|' + clockLabel(peak.t, 'de') + '|' + [same, newer !== null && newer > at, dropped === null, waiting === null, stale === null, kept && kept.value === 2240].join(','))"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "29|333|2240|13:12|true,true,true,true,true,true"


def test_register_card_serves_the_module_once() -> None:
    """Setup adds one static path and one extra module URL."""
    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager

    frontend = load("frontend")
    async def _executor(func, *args):
        return func(*args)

    hass = SimpleNamespace(async_add_executor_job=_executor)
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
