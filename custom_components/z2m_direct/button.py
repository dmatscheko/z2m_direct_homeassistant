"""Button platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct buttons."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("button", [])
    async_add_entities([Z2MDirectButton(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectButton(Z2MDirectEntity, ButtonEntity):
    """A Zigbee2MQTT Direct button."""

    async def async_press(self) -> None:
        """Press the button."""
        values = self.descriptor.get("values")
        value = values[0] if isinstance(values, list) and values else "PRESS"
        await self.async_send_property(value)
