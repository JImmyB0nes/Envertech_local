"""English, German and Polish cover the same user-facing strings."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from tests._loader import load

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "custom_components" / "envertech_inverter"
CARD = PKG / "www" / "envertech-inverter-card.js"


def _flatten(value: object, prefix: str = "") -> set[str]:
    if not isinstance(value, dict):
        return {prefix}
    found: set[str] = set()
    for key, item in value.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        found |= _flatten(item, path)
    return found


def _strings(name: str) -> dict:
    path = PKG / "strings.json" if name == "strings" else PKG / "translations" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_translation_files_share_every_key() -> None:
    """A missing key would fall back to English for that one string."""
    reference = _flatten(_strings("strings"))
    for language in ("en", "de", "pl"):
        assert _flatten(_strings(language)) == reference


def test_diagnostic_states_are_translation_keys() -> None:
    """Meter and phase states are keys, so each language can name them."""
    const = load("const")
    strings = _strings("strings")
    meter = strings["entity"]["sensor"]["emeter_type"]["state"]
    phase = strings["entity"]["sensor"]["mi_phase"]["state"]
    assert set(const.EMETER_TYPE_LABELS.values()) == set(meter)
    assert set(const.MI_PHASE_LABELS.values()) - {"A", "B", "C"} == set(phase)
    for language in ("en", "de", "pl"):
        translated = _strings(language)["entity"]["sensor"]
        assert set(translated["emeter_type"]["state"]) == set(meter)
        assert set(translated["mi_phase"]["state"]) == set(phase)


def test_card_languages_share_every_key() -> None:
    """The card offers the same sentences in English, German and Polish."""
    node = shutil.which("node")
    if not node:
        return
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    script = (
        f"{head}\n"
        "const codes = ['en', 'de', 'pl'];"
        "const sets = codes.map((code) => Object.keys(TEXT[code]).sort().join('|'));"
        "const empty = codes.flatMap((code) => Object.entries(TEXT[code])"
        ".filter(([, value]) => !String(value).trim()).map(([key]) => code + ':' + key));"
        "console.log(sets[0] === sets[1] && sets[1] === sets[2] && !empty.length ? 'ok' : empty.join(','));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "ok"
