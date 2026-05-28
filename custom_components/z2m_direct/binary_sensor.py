"""Binary sensor platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct binary sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("binary_sensor", [])
    async_add_entities([Z2MDirectBinarySensor(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectBinarySensor(Z2MDirectEntity, BinarySensorEntity):
    """A Zigbee2MQTT Direct binary sensor."""

    @property
    def is_on(self) -> bool | None:
        value = self.native_value
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        return str(value).upper() in {"ON", "TRUE", "1", "OPEN", "DETECTED", "OCCUPIED"}

    @property
    def device_class(self) -> str | None:
        device_class = self.descriptor.get("device_class")
        return str(device_class) if device_class is not None else None
