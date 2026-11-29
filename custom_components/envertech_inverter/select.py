"""Power-limit select platform for Envertech inverters."""

from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_NAME, DOMAIN, MANUFACTURER
from .coordinator import InverterSocketCoordinator
from .power import device_model, limit_labels, limit_options, watts_from_label

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the power-limit select entity for one inverter."""
    coordinator: InverterSocketCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PowerLimitSelect(coordinator)])


class PowerLimitSelect(
    CoordinatorEntity[InverterSocketCoordinator], SelectEntity
):
    """Dropdown to read and set the inverter output cap."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:flash"
    _attr_translation_key = "power_limit"

    def __init__(self, coordinator: InverterSocketCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{DEVICE_NAME}_{coordinator.sn}_power_limit"

    def _firmware(self) -> str | None:
        version = self.coordinator.data.get("firmware_version")
        return version if isinstance(version, str) else None

    def _serial(self) -> str | None:
        serial = getattr(self.coordinator, "sn", None)
        return serial if isinstance(serial, str) else None

    @property
    def options(self) -> list[str]:
        """Steps for this serial. An unknown serial keeps the firmware fallback."""
        return list(limit_labels(self._firmware(), self._serial()))

    @property
    def available(self) -> bool:
        """Show the entity once the inverter has answered the status read."""
        return self.coordinator.power_limit is not None

    @property
    def current_option(self) -> str | None:
        if self.coordinator.power_limit is None:
            return None
        return f"{self.coordinator.power_limit} W"

    async def async_select_option(self, option: str) -> None:
        """Apply a new limit and only report success when it is confirmed."""
        watts = watts_from_label(option)
        if watts not in limit_options(self._firmware(), self._serial()):
            _LOGGER.error("Unsupported power limit option %r", option)
            return
        if await self.coordinator.async_set_power_limit(watts):
            self.async_write_ha_state()
        else:
            _LOGGER.error(
                "Power limit %s was not confirmed by the inverter", option
            )

    async def async_added_to_hass(self) -> None:
        """Read the current limit so the dropdown starts populated."""
        await super().async_added_to_hass()
        await self.coordinator.async_read_power_limit()
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, f"{DEVICE_NAME}_{self.coordinator.sn}")},
            name=f"{DEVICE_NAME} {self.coordinator.sn}",
            manufacturer=MANUFACTURER,
            model=device_model(self._firmware(), self._serial()),
            sw_version=self.coordinator.data.get("firmware_version"),
        )
