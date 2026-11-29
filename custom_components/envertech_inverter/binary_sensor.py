"""Binary sensor platforms for Envertech inverters."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_NAME, DOMAIN, MANUFACTURER
from .coordinator import InverterSocketCoordinator
from .power import device_model


def _device_info(coordinator: InverterSocketCoordinator) -> DeviceInfo:
    """Device descriptor shared by every entity of one inverter."""
    return DeviceInfo(
        identifiers={(DOMAIN, f"{DEVICE_NAME}_{coordinator.sn}")},
        name=f"{DEVICE_NAME} {coordinator.sn}",
        manufacturer=MANUFACTURER,
        model=device_model(
            coordinator.data.get("firmware_version"),
            getattr(coordinator, "sn", None),
        ),
        sw_version=coordinator.data.get("firmware_version"),
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensors of one inverter."""
    coordinator: InverterSocketCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([InverterConnectivitySensor(coordinator)])


class InverterConnectivitySensor(
    CoordinatorEntity[InverterSocketCoordinator], BinarySensorEntity
):
    """Binary sensor showing whether the inverter stream is live.

    Home Assistant's connectivity class already renders on/offline correctly,
    so a plain ``is_on`` is all that is needed. This exists because the stream
    reconnects silently in the background: without it, a dropped connection
    looks like a sensor that simply stopped updating rather than an offline
    device.
    """

    _attr_has_entity_name = True
    _attr_icon = "mdi:wifi"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_translation_key = "online"

    def __init__(self, coordinator: InverterSocketCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{DEVICE_NAME}_{coordinator.sn}_online"

    @property
    def is_on(self) -> bool:
        """True while the live-data stream is delivering packets."""
        return self.coordinator.connected and self.coordinator.last_update_success

    @property
    def device_info(self) -> DeviceInfo:
        return _device_info(self.coordinator)
