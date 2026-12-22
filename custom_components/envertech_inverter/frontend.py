"""Serve the bundled Lovelace card and load it in the frontend."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_FILENAME = "envertech-inverter-card.js"
URL_BASE = f"/{DOMAIN}"
_FRONTEND_DIR = Path(__file__).parent / "www"
_FLAG = f"{DOMAIN}_card_registered"
_ATTEMPTS = f"{DOMAIN}_card_register_attempts"
_MAX_ATTEMPTS = 30


def integration_version() -> str:
    """Version from the integration manifest, used to bust the card cache."""
    manifest = Path(__file__).parent / "manifest.json"
    return str(json.loads(manifest.read_text(encoding="utf-8"))["version"])


def card_url(version: str) -> str:
    """Frontend URL of the card module for one integration version."""
    return f"{URL_BASE}/{CARD_FILENAME}?v={version}"


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card and register it once the frontend is ready.

    ``add_extra_js_url`` needs the frontend component's URL manager, which is
    created during frontend setup. Config entries can be set up before that,
    so this waits and retries instead of failing the integration.
    """
    if hass.data.get(_FLAG):
        return

    async def _attempt(_now: datetime | None = None) -> None:
        if hass.data.get(_FLAG):
            return
        if DATA_EXTRA_MODULE_URL not in hass.data:
            attempts = int(hass.data.get(_ATTEMPTS, 0)) + 1
            hass.data[_ATTEMPTS] = attempts
            if attempts >= _MAX_ATTEMPTS:
                _LOGGER.warning(
                    "Envertech card was not registered; the frontend did not start"
                )
                return
            async_call_later(hass, 2, _attempt)
            return
        try:
            await hass.http.async_register_static_paths(
                [StaticPathConfig(URL_BASE, str(_FRONTEND_DIR), False)]
            )
        except RuntimeError:
            _LOGGER.debug("Envertech card path is already registered")
        # Reading the manifest is file I/O, which must not run in the event loop.
        version = await hass.async_add_executor_job(integration_version)
        add_extra_js_url(hass, card_url(version))
        hass.data[_FLAG] = True

    await _attempt()
