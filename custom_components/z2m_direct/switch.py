"""Switch platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct switches."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("switch", [])
    async_add_entities([Z2MDirectSwitch(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectSwitch(Z2MDirectEntity, SwitchEntity):
    """A Zigbee2MQTT Direct switch."""

    @property
    def is_on(self) -> bool | None:
        value = self.native_value
        if value is None:
            return None
        return str(value).upper() == "ON"

    async def async_turn_on(self, **kwargs: object) -> None:
        """Turn the switch on."""
        await self.async_send_property("ON")

    async def async_turn_off(self, **kwargs: object) -> None:
        """Turn the switch off."""
        await self.async_send_property("OFF")
