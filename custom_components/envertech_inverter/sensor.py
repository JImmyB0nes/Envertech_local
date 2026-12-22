"""Sensor platform for Envertech Local."""

from __future__ import annotations

import logging
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
    PERCENTAGE,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoredExtraData, RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    DEVICE_NAME,
    DOMAIN,
    EMETER_TYPE_LABELS,
    MANUFACTURER,
    MI_PHASE_LABELS,
)
from .coordinator import InverterSocketCoordinator
from .daily_peak import next_peak
from .earnings import CURRENCY_EUR, earnings_from_energy, price_per_kwh
from .panels import (
    panel_indices,
    panel_sensor_keys,
    panel_sensor_keys_from_unique_ids,
    panel_setup_selection,
    panel_value,
)
from .period_energy import compute_period_energy, period_marker_for, restored_offset
from .power import device_model, rated_watts

_LOGGER = logging.getLogger(__name__)

SENSOR_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="input_voltage",
        translation_key="input_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.VOLTAGE,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="power",
        translation_key="power",
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.POWER,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="energy",
        translation_key="energy",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="temperature",
        translation_key="temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.TEMPERATURE,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="grid_voltage",
        translation_key="grid_voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.VOLTAGE,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="frequency",
        translation_key="frequency",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.FREQUENCY,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="mi_sn",
        translation_key="module_serial",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)

SENSOR_TYPES_SINGLE: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="firmware_version",
        translation_key="firmware_version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorEntityDescription(
        key="total_energy",
        translation_key="total_energy",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="total_power",
        translation_key="total_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.POWER,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="energy_daily",
        translation_key="energy_daily",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="energy_monthly",
        translation_key="energy_monthly",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="energy_yearly",
        translation_key="energy_yearly",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=2,
    ),
)

DIAGNOSTIC_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="emeter_type",
        translation_key="emeter_type",
        device_class=SensorDeviceClass.ENUM,
        options=list(EMETER_TYPE_LABELS.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="mi_phase",
        translation_key="mi_phase",
        device_class=SensorDeviceClass.ENUM,
        options=list(MI_PHASE_LABELS.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)

LIMIT_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="max_power",
        translation_key="max_power",
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.POWER,
    ),
    SensorEntityDescription(
        key="power_percentage",
        translation_key="power_percentage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
)

EARNINGS_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="earnings_total",
        translation_key="earnings_total",
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
    ),
    SensorEntityDescription(
        key="earnings_today",
        translation_key="earnings_today",
        state_class=SensorStateClass.TOTAL,
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
    ),
)

PEAK_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="peak_power_daily",
        translation_key="peak_power_daily",
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        device_class=SensorDeviceClass.POWER,
        suggested_display_precision=1,
    ),
)

PEAK_DESCRIPTION = PEAK_TYPES[0]

PERIOD_KEYS = {"energy_daily", "energy_monthly", "energy_yearly"}


def _is_cumulative(description: SensorEntityDescription) -> bool:
    """True for counters that only ever move forward.

    A counter does not become wrong when the inverter stops answering. It keeps
    the last value it reported, and that is what the user expects to read at
    night. Instantaneous values (power, voltage, temperature) are not
    cumulative and are correctly marked unavailable instead.
    """
    return description.state_class in (
        SensorStateClass.TOTAL_INCREASING,
        SensorStateClass.TOTAL,
    )

PANEL_KEYS = tuple(description.key for description in SENSOR_TYPES)
PANEL_DESCRIPTIONS = {description.key: description for description in SENSOR_TYPES}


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


class InverterSensor(CoordinatorEntity[InverterSocketCoordinator], SensorEntity):
    """Sensor for per-panel or global inverter values."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: InverterSocketCoordinator,
        description: SensorEntityDescription,
        module_index: int | None = None,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._module_index = module_index
        self._attr_translation_key = description.translation_key

        if module_index is not None:
            self._attr_unique_id = (
                f"{DEVICE_NAME}_{coordinator.sn}_P{module_index}_{description.key}"
            )
            self._attr_translation_placeholders = {"index": str(module_index + 1)}
        else:
            self._attr_unique_id = f"{DEVICE_NAME}_{coordinator.sn}_{description.key}"
        self._retained_value: float | None = None

    @property
    def native_value(self):
        if self._module_index is not None:
            value = panel_value(
                self.coordinator.data, self._module_index, self.entity_description.key
            )
        else:
            value = self.coordinator.data.get(self.entity_description.key)
        if not _is_cumulative(self.entity_description):
            return value
        if value is None:
            return self._retained_value
        self._retained_value = value
        return value

    @property
    def extra_state_attributes(self) -> dict:
        if self._module_index is not None:
            return {
                "serial_number": panel_value(
                    self.coordinator.data, self._module_index, "mi_sn"
                )
            }
        return {}

    @property
    def device_info(self) -> DeviceInfo:
        return _device_info(self.coordinator)

    @property
    def available(self) -> bool:
        if self.coordinator.connected and self.coordinator.last_update_success:
            return True
        return (
            _is_cumulative(self.entity_description)
            and self._retained_value is not None
        )


class InverterPeriodEnergySensor(
    CoordinatorEntity[InverterSocketCoordinator], SensorEntity, RestoreEntity
):
    """Daily / monthly / yearly energy derived from total_energy."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: InverterSocketCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{DEVICE_NAME}_{coordinator.sn}_{description.key}"
        self._attr_translation_key = description.translation_key
        self._offset: float | None = None
        self._period_marker: str | None = None
        self._last_reset: datetime | None = None
        self._low_reads = 0
        self._last_value: float | None = None
        self._computed_revision: int | None = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if not last_state:
            return
        try:
            self._offset = restored_offset(last_state.attributes.get("offset"))
            self._period_marker = last_state.attributes.get("period_marker")
            reset_str = last_state.attributes.get("last_reset")
            if reset_str:
                parsed = dt_util.parse_datetime(reset_str)
                if parsed:
                    self._last_reset = parsed
        except (TypeError, ValueError) as exc:
            _LOGGER.warning("Failed to restore %s: %s", self.entity_id, exc)
        try:
            self._last_value = float(last_state.state)
        except (TypeError, ValueError):
            self._last_value = None

    def _recompute(self) -> None:
        """Fold one lifetime reading into the period value.

        Called once per new sample rather than on every state read. The
        rollback streak is what decides whether a low reading is a counter
        reset, so reading it twice from the same sample must not move it.
        An absent reading (offline inverter, dropped panel) changes nothing:
        the period value stays what it was, and the period offset is never
        re-anchored from a value that is not current.
        """
        current_total = self.coordinator.data.get("total_energy")
        revision = getattr(self.coordinator, "data_revision", None)
        fresh = current_total is not None and (revision is None or revision != self._computed_revision)
        if fresh:
            self._computed_revision = revision
            value, self._offset, self._period_marker, reset, self._low_reads = (
                compute_period_energy(
                    key=self.entity_description.key,
                    current_total=float(current_total),
                    offset=self._offset,
                    marker=self._period_marker,
                    now=dt_util.now(),
                    low_reads=self._low_reads,
                )
            )
            if reset is not None:
                self._last_reset = reset
            if value is not None:
                self._last_value = value
            return

        # Nothing new to fold in. Holding the last value is right for a counter,
        # but not across midnight: yesterday's figure is not today's. The period
        # marker is deliberately left untouched so the first real sample
        # re-anchors the offset instead of carrying yesterday's into today.
        if self._period_marker is not None and (
            period_marker_for(self.entity_description.key, dt_util.now())
            != self._period_marker
        ):
            self._last_value = 0.0

    @property
    def native_value(self) -> float | None:
        self._recompute()
        return self._last_value

    @property
    def extra_state_attributes(self) -> dict:
        attrs = {
            "offset": self._offset,
            "period_marker": self._period_marker,
        }
        if self._last_reset is not None:
            attrs["last_reset"] = dt_util.as_local(self._last_reset).isoformat()
        return attrs

    @property
    def device_info(self) -> DeviceInfo:
        return _device_info(self.coordinator)

    @property
    def available(self) -> bool:
        if self.coordinator.connected and self.coordinator.last_update_success:
            return True
        return self._last_value is not None


class InverterPeakPowerSensor(
    CoordinatorEntity[InverterSocketCoordinator], SensorEntity, RestoreEntity
):
    """Highest power seen today, reset at local midnight.

    The inverter has no maximum register, so the running maximum is tracked
    here and restored after a Home Assistant restart. The reset is date-based
    rather than tied to a wall-clock poll, so neither a restart at 00:00 nor a
    reconnect gap can leave yesterday's peak standing.
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: InverterSocketCoordinator,
        module_index: int | None = None,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = PEAK_DESCRIPTION
        self._module_index = module_index
        if module_index is None:
            self._attr_unique_id = f"{DEVICE_NAME}_{coordinator.sn}_peak_power_daily"
            self._attr_translation_key = PEAK_DESCRIPTION.translation_key
        else:
            self._attr_unique_id = (
                f"{DEVICE_NAME}_{coordinator.sn}_P{module_index}_peak_power_daily"
            )
            self._attr_translation_key = "panel_peak_power_daily"
            self._attr_translation_placeholders = {"index": str(module_index + 1)}
        self._peak: float | None = None
        self._peak_date: str | None = None

    async def async_added_to_hass(self) -> None:
        """Restore the peak so a restart does not silently zero it."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state:
            try:
                self._peak = float(last_state.state)
            except (TypeError, ValueError):
                self._peak = None
            self._peak_date = last_state.attributes.get("peak_date")
        if self._peak is None and (extra := await self.async_get_last_extra_data()):
            stored = extra.as_dict()
            if isinstance(stored.get("peak"), (int, float)):
                self._peak = float(stored["peak"])
                self._peak_date = stored.get("peak_date")

    @property
    def extra_restore_state_data(self) -> RestoredExtraData:
        """Peak kept apart from the state, which is unavailable while offline."""
        return RestoredExtraData({"peak": self._peak, "peak_date": self._peak_date})

    def _current_power(self) -> float | None:
        if self._module_index is None:
            return self.coordinator.data.get("total_power")
        return panel_value(self.coordinator.data, self._module_index, "power")

    @property
    def native_value(self) -> float | None:
        self._peak, self._peak_date = next_peak(
            current_power=self._current_power(),
            peak=self._peak,
            peak_date=self._peak_date,
            now=dt_util.now(),
        )
        return self._peak

    @property
    def extra_state_attributes(self) -> dict:
        return {"peak_date": self._peak_date}

    @property
    def device_info(self) -> DeviceInfo:
        return _device_info(self.coordinator)

    @property
    def available(self) -> bool:
        return self.coordinator.connected and self.coordinator.last_update_success


class InverterEarningsSensor(
    CoordinatorEntity[InverterSocketCoordinator], SensorEntity, RestoreEntity
):
    """Money produced, using the electricity price set in the options.

    ``earnings_total`` multiplies the lifetime energy counter, ``earnings_today``
    the derived daily figure (which resets at local midnight, so this value is
    re-derived from the same offset logic and its own reset follows along).
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: InverterSocketCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{DEVICE_NAME}_{coordinator.sn}_{description.key}"
        self._attr_translation_key = description.translation_key
        self._offset: float | None = None
        self._period_marker: str | None = None
        self._last_reset: datetime | None = None
        self._low_reads = 0
        self._last_value: float | None = None
        self._computed_revision: int | None = None
        self._last_energy: float | None = None

    async def async_added_to_hass(self) -> None:
        """Keep the daily earnings offset across restarts."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if not last_state:
            return
        try:
            self._offset = restored_offset(last_state.attributes.get("offset"))
            self._period_marker = last_state.attributes.get("period_marker")
            reset_str = last_state.attributes.get("last_reset")
            if reset_str:
                parsed = dt_util.parse_datetime(reset_str)
                if parsed:
                    self._last_reset = parsed
        except (TypeError, ValueError) as exc:
            _LOGGER.warning("Failed to restore %s: %s", self.entity_id, exc)
        try:
            self._last_value = float(last_state.state)
        except (TypeError, ValueError):
            self._last_value = None

    @property
    def native_unit_of_measurement(self) -> str:
        """Use Home Assistant's configured currency, not a hard-coded one.

        The earnings depend on the electricity price the user enters, so the
        number is only meaningful in the currency of the price; falling back to
        EUR is safe when the entity is queried before Home Assistant is ready.
        """
        if self.hass is not None and self.hass.config.currency:
            return self.hass.config.currency
        return CURRENCY_EUR

    @property
    def native_value(self) -> float | None:
        price = price_per_kwh(self.coordinator.price)
        if self.entity_description.key == "earnings_total":
            total = self.coordinator.data.get("total_energy")
            if total is None:
                return self._last_value
            self._last_value = earnings_from_energy(total, price)
            return self._last_value

        # The daily figure is derived, so it is folded in once per packet like
        # the period energy sensors. A quiet inverter leaves it standing rather
        # than dropping it out of the overview.
        current_total = self.coordinator.data.get("total_energy")
        revision = getattr(self.coordinator, "data_revision", None)
        if current_total is not None and (
            revision is None or revision != self._computed_revision
        ):
            self._computed_revision = revision
            energy, self._offset, self._period_marker, reset, self._low_reads = (
                compute_period_energy(
                    key="energy_daily",
                    current_total=float(current_total),
                    offset=self._offset,
                    marker=self._period_marker,
                    now=dt_util.now(),
                    low_reads=self._low_reads,
                )
            )
            if reset is not None:
                self._last_reset = reset
            if energy is not None:
                self._last_energy = energy
        elif self._period_marker is not None and (
            period_marker_for("energy_daily", dt_util.now()) != self._period_marker
        ):
            # Same rule as the period energy sensors: yesterday's earnings are
            # not today's, so a held value is cleared when the day turns over.
            # The reset moves along, otherwise the statistics would read the
            # drop to zero as money lost.
            self._last_energy = 0.0
            midnight = dt_util.start_of_local_day()
            if self._last_reset is None or self._last_reset < midnight:
                self._last_reset = midnight
        # Priced on every read, so a new price also applies while nothing arrives.
        if self._last_energy is not None:
            self._last_value = earnings_from_energy(self._last_energy, price)
        return self._last_value

    @property
    def last_reset(self) -> datetime | None:
        """Start of the current day's sum. The lifetime sum never resets."""
        if self.entity_description.key == "earnings_total":
            return None
        return self._last_reset

    @property
    def extra_state_attributes(self) -> dict:
        attrs: dict = {"price_per_kwh": self.coordinator.price}
        if self.entity_description.key != "earnings_total":
            attrs["offset"] = self._offset
            attrs["period_marker"] = self._period_marker
        return attrs

    @property
    def device_info(self) -> DeviceInfo:
        return _device_info(self.coordinator)

    @property
    def available(self) -> bool:
        if self.coordinator.connected and self.coordinator.last_update_success:
            return True
        return self._last_value is not None


class InverterLimitSensor(InverterSensor):
    """Output cap and utilisation, read from the device rather than configured.

    The limit is a property of the inverter itself (status frame ``0x1006``),
    so it is exposed read-only here and changed through the select entity. The
    percentage says how close the current power is to that cap.

    The hardware rating is published as ``rated_power`` next to the cap. The
    card needs it for the share-of-rated bars and would otherwise have to keep
    a copy of the serial tables, which drift apart the moment a new family is
    added to one side only.
    """

    @property
    def extra_state_attributes(self) -> dict:
        if self.entity_description.key != "max_power":
            return {}
        version = self.coordinator.data.get("firmware_version")
        return {
            "rated_power": rated_watts(
                version if isinstance(version, str) else None, self.coordinator.sn
            )
        }

    @property
    def native_value(self) -> float | None:
        limit = self.coordinator.power_limit
        if limit is None:
            return None
        if self.entity_description.key == "max_power":
            return float(limit)
        power = self.coordinator.data.get("total_power")
        if power is None:
            return None
        return round(float(power) / limit * 100, 1)

    @property
    def available(self) -> bool:
        if self.coordinator.power_limit is None:
            return False
        if self.entity_description.key == "max_power":
            return True
        return (
            self.coordinator.connected
            and self.coordinator.last_update_success
            and self.coordinator.data.get("total_power") is not None
        )


class InverterDiagnosticSensor(InverterSensor):
    """Config flags from the live-data header, shown as readable labels.

    These are the inverter's own settings (connected energy meter type, the
    phase it is measuring on, feed-in limitation on/off), which are otherwise
    only visible in the raw frame bytes.
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> str | None:
        value = self.coordinator.data.get(self.entity_description.key)
        if value is None:
            return None
        labels = (
            EMETER_TYPE_LABELS
            if self.entity_description.key == "emeter_type"
            else MI_PHASE_LABELS
        )
        return labels.get(int(value))


def _limit_entities(coordinator: InverterSocketCoordinator) -> list[SensorEntity]:
    """Build the limit/utilisation sensors; they exist before any data."""
    return [
        InverterLimitSensor(coordinator, description)
        for description in LIMIT_TYPES
    ]


def _diagnostic_entities(coordinator: InverterSocketCoordinator) -> list[SensorEntity]:
    """Build the header-flag sensors, which are disabled by default."""
    return [
        InverterDiagnosticSensor(coordinator, description)
        for description in DIAGNOSTIC_TYPES
    ]


def _earnings_entities(coordinator: InverterSocketCoordinator) -> list[SensorEntity]:
    """Build the money sensors; they exist before any data."""
    return [
        InverterEarningsSensor(coordinator, description) for description in EARNINGS_TYPES
    ]


def _global_entities(coordinator: InverterSocketCoordinator) -> list[SensorEntity]:
    """Build inverter-wide sensors (created immediately, before any data)."""
    entities: list[SensorEntity] = []
    for description in SENSOR_TYPES_SINGLE:
        if description.key in PERIOD_KEYS:
            entities.append(InverterPeriodEnergySensor(coordinator, description))
        else:
            entities.append(InverterSensor(coordinator, description))
    entities.append(InverterPeakPowerSensor(coordinator))
    entities.extend(_limit_entities(coordinator))
    entities.extend(_earnings_entities(coordinator))
    entities.extend(_diagnostic_entities(coordinator))
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Envertech Local sensors without waiting for the inverter.

    Entities are created right away (unavailable until data arrives):
    inverter-wide sensors always, per-panel sensors for every panel already
    known from the entity registry or current data. Panels that show up later
    in the stream are added dynamically, so a late first packet (inverter
    offline at night, network not ready at boot, ...) no longer results in
    missing entities.
    """
    coordinator: InverterSocketCoordinator = hass.data[DOMAIN][entry.entry_id]

    registry = er.async_get(hass)
    known = panel_sensor_keys_from_unique_ids(
        (
            reg_entry.unique_id
            for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id)
        ),
        f"{DEVICE_NAME}_{coordinator.sn}_",
        PANEL_KEYS,
    )
    added: set[tuple[int, str]] = set()
    added_peaks: set[int] = set()
    firmware: dict[str, str | None] = {"value": None}

    def _panel_entities(keys: set[tuple[int, str]]) -> list[SensorEntity]:
        new = sorted(keys - added)
        added.update(new)
        return [
            InverterSensor(coordinator, PANEL_DESCRIPTIONS[key], module_index=index)
            for index, key in new
        ]

    def _peak_panel_entities(indices: set[int]) -> list[SensorEntity]:
        new = sorted(indices - added_peaks)
        added_peaks.update(new)
        return [
            InverterPeakPowerSensor(coordinator, module_index=index) for index in new
        ]

    indices, keys = panel_setup_selection(coordinator.data, known, PANEL_KEYS)
    async_add_entities(
        _global_entities(coordinator)
        + _panel_entities(keys)
        + _peak_panel_entities(indices)
    )

    @callback
    def _async_on_coordinator_update() -> None:
        new_entities = _panel_entities(panel_sensor_keys(coordinator.data, PANEL_KEYS))
        new_entities += _peak_panel_entities(panel_indices(coordinator.data))
        if new_entities:
            _LOGGER.debug(
                "Adding %s new panel sensor(s) for %s",
                len(new_entities),
                coordinator.sn,
            )
            async_add_entities(new_entities)

        version = coordinator.data.get("firmware_version")
        if version and version != firmware["value"]:
            firmware["value"] = version
            dev_reg = dr.async_get(hass)
            identifier = (DOMAIN, f"{DEVICE_NAME}_{coordinator.sn}")
            get_by_identifier = getattr(
                dev_reg, "async_get_device_by_identifier", None
            )
            if get_by_identifier is not None:
                device = get_by_identifier(identifier, entry.entry_id)
            else:
                device = dev_reg.async_get_device(identifiers={identifier})
            model = device_model(
                version if isinstance(version, str) else None,
                coordinator.sn,
            )
            if device and (device.sw_version != version or device.model != model):
                dev_reg.async_update_device(
                    device.id, sw_version=version, model=model
                )

    entry.async_on_unload(coordinator.async_add_listener(_async_on_coordinator_update))
