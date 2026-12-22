"""The Envertech Local integration."""

from __future__ import annotations

import logging
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_IP_ADDRESS, CONF_PORT, CONF_UNIQUE_ID, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change

from .const import (
    CONF_POLL_INTERVAL,
    CONF_PRICE_PER_KWH,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_PRICE_PER_KWH,
    DOMAIN,
)
from .coordinator import InverterSocketCoordinator
from .frontend import async_register_card

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.SELECT]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the Envertech Local component."""
    await async_register_card(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Envertech Local from a config entry."""
    _LOGGER.debug("Setting up envertech_inverter entry %s", entry.entry_id)

    ip = entry.data[CONF_IP_ADDRESS]
    sn = entry.data[CONF_UNIQUE_ID]
    port = entry.data[CONF_PORT]

    await async_register_card(hass)
    coordinator = InverterSocketCoordinator(hass, ip, port, sn)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_start(entry)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    @callback
    def _async_new_day(_now: datetime) -> None:
        """Refresh at midnight, when a sleeping inverter sends nothing."""
        coordinator.async_update_listeners()

    entry.async_on_unload(
        async_track_time_change(hass, _async_new_day, hour=0, minute=0, second=0)
    )
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply options changes (poll interval, price) without a full re-setup.

    The options flow triggers this listener when the entry's options change.
    Restart the stream with the new poll interval and hand the new electricity
    price to the coordinator, so both take effect live and only the affected
    entities refresh.
    """
    coordinator: InverterSocketCoordinator = hass.data[DOMAIN][entry.entry_id]
    coordinator.async_set_poll_interval(
        entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)
    )
    coordinator.async_set_price(
        entry.options.get(CONF_PRICE_PER_KWH, DEFAULT_PRICE_PER_KWH)
    )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: InverterSocketCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return unload_ok
