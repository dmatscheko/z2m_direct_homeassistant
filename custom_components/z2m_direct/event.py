"""Event platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform, state_value


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct event entities."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("event", [])
    async_add_entities([Z2MDirectEvent(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectEvent(Z2MDirectEntity, EventEntity):
    """A Zigbee2MQTT Direct event entity."""

    def __init__(self, coordinator, descriptor):
        super().__init__(coordinator, descriptor)
        values = descriptor.get("values")
        self._attr_event_types = [str(value) for value in values] if isinstance(values, list) and values else ["action"]
        self._last_value = state_value(self.descriptor, self.coordinator.states)

    @callback
    def _handle_coordinator_update(self) -> None:
        value = state_value(self.descriptor, self.coordinator.states)
        if value is not None and value != self._last_value:
            self._trigger_event(str(value))
            self._last_value = value
        super()._handle_coordinator_update()
