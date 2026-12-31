"""Expose period values on a registered device, without energy counter statistics."""

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import PERCENTAGE, UnitOfEnergy
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import DEFAULT, DOMAIN, NAME, SENSORS

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    selected = entry.options.get("sensors", DEFAULT)
    # Reload alone leaves unchecked sensors as unavailable registry entries.
    removed = {f"brunata_koeln_{key}" for key in SENSORS if key not in selected}
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.unique_id in removed:
            registry.async_remove(entity.entity_id)

    async_add_entities(
        BrunataSensor(entry.runtime_data, key)
        for key in selected
        if key in SENSORS
    )


class BrunataSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, "koeln")},
        name=NAME,
        manufacturer="BRUNATA-METRONA",
        model="Köln/Hürth · Heizung",
    )

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"brunata_koeln_{key}"
        self._attr_translation_key = key
        if key == "sync_at":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif key == "change_percent":
            self._attr_native_unit_of_measurement = PERCENTAGE
        elif key != "last_month_period":
            self._attr_device_class = SensorDeviceClass.ENERGY
            self._attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR

    @property
    def native_value(self):
        value = self.coordinator.data[self.key]
        if self.key == "sync_at" and value:
            return datetime.fromisoformat(value)
        return value

    @property
    def extra_state_attributes(self):
        return {
            "through": self.coordinator.data.get("through"),
            "forecast": self.key == "forecast_year",
        }
