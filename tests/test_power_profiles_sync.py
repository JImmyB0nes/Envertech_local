"""The card and the integration must agree on the watt tables.

``power.py`` picks the selectable steps and the model name from the serial
number (first and third digit). The overview card does the same for the
"share of rated power" bars and the model chip, because it has to draw them
before any entity state is read. The two tables live in different languages,
so nothing at runtime notices when one of them is updated and the other is
not. A new hardware family would then show the wrong rating on the card while
the integration writes the correct limit - silently.

These tests are the contract. They read the JavaScript as text and compare it
with the Python source of truth.
"""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
from pathlib import Path

from tests._loader import load

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "custom_components" / "envertech_inverter" / "www" / "envertech-inverter-card.js"

power = load("power")


def _js_object(text: str, name: str) -> dict[str, object]:
    """Evaluate one top-level ``const NAME = {...};`` literal in the card."""
    match = re.search(rf"const {name} = (\{{.*?\n\}});", text, re.DOTALL)
    assert match, f"{name} is no longer a plain object literal in the card"
    return ast.literal_eval(match.group(1))


def _js_steps(text: str) -> dict[str, list[int]]:
    return {key: list(value) for key, value in _js_object(text, "LIMIT_PROFILES").items()}


def _js_models(text: str) -> dict[str, str]:
    return dict(_js_object(text, "PROFILE_MODELS"))


def test_card_step_tables_match_the_integration() -> None:
    """Same families, same steps, same order."""
    text = CARD.read_text(encoding="utf-8")
    card_steps = _js_steps(text)

    assert set(card_steps) == set(power._PROFILES), (
        "the card and power.py disagree on which serial families exist"
    )
    for key, steps in card_steps.items():
        integration = sorted(watts for _code, watts in power._PROFILES[key])
        assert steps == integration, f"family {key} differs: card {steps} != {integration}"


def test_card_model_names_match_the_integration() -> None:
    text = CARD.read_text(encoding="utf-8")
    card_models = _js_models(text)

    assert set(card_models) == set(power._PROFILE_MODELS)
    for key, model in card_models.items():
        assert model == power._PROFILE_MODELS[key], f"family {key} model differs"


def test_card_rating_is_the_last_step_of_the_family() -> None:
    """The card reads the rating as the last entry, so it must be the maximum.

    A table that is not sorted would otherwise hand the card a rating below a
    selectable step, making the share-of-rated bar exceed 100 %.
    """
    text = CARD.read_text(encoding="utf-8")
    for key, steps in _js_steps(text).items():
        assert steps == sorted(steps), f"family {key} is not ordered"
        assert steps[-1] == max(steps)
        assert power.rated_watts(serial=f"{key[0]}x{key[1]}") == steps[-1]


def test_every_family_resolves_through_the_public_helpers() -> None:
    """A family the helpers cannot reach would fall back to 2000 W on the card."""
    for key in power._PROFILES:
        serial = f"{key[0]}x{key[1]}0000"
        steps = list(power.limit_options(serial=serial))
        assert steps, f"family {key} has no steps"
        assert power.device_model(serial=serial) == power._PROFILE_MODELS[key]
        for watts in steps:
            code = power.code_for_watts(watts, serial=serial)
            assert code is not None, f"family {key} cannot encode {watts} W"
            assert power.watts_for_code(code, serial=serial) == watts


def test_card_prefers_the_published_rating_over_its_own_table() -> None:
    """A newer family known only to power.py must not fall back to 2000 W.

    The card reads ``rated_power`` from the max-power entity. Only when that
    attribute is missing (an older integration version, a device that never
    answered) may it use its own table.
    """
    text = CARD.read_text(encoding="utf-8")
    head = text[: text.index("class EnvertechInverterCard")]
    node = shutil.which("node")
    if not node:
        return
    script = (
        f"{head}\n"
        "const published = {states: {"
        "'sensor.x_max': {state: '2000', attributes: {rated_power: 2500}}"
        "}};"
        "const legacy = {states: {"
        "'sensor.x_max': {state: '2000', attributes: {}}"
        "}};"
        "const device = {serial: '30719248', map: {max_power: 'sensor.x_max'}};"
        "console.log(["
        "deviceRatedWatts(published, device),"
        "deviceRatedWatts(legacy, device),"
        "deviceRatedWatts({states: {}}, device),"
        "ratedWatts([device], published)"
        "].join('|'));"
    )
    result = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    # 2500 from the attribute, 1000 from the serial table, 1000 without hass,
    # and the overview sums the same published value.
    assert result.stdout.strip() == "2500|1000|1000|2500"
