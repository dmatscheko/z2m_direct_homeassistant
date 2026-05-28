"""Sensor platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("sensor", [])
    async_add_entities([Z2MDirectSensor(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectSensor(Z2MDirectEntity, SensorEntity):
    """A Zigbee2MQTT Direct sensor."""

    @property
    def native_unit_of_measurement(self) -> str | None:
        unit = self.descriptor.get("unit")
        return str(unit) if unit is not None else None

    @property
    def device_class(self) -> str | None:
        device_class = self.descriptor.get("device_class")
        return str(device_class) if device_class is not None else None
