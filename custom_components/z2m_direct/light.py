"""Light platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct lights."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("light", [])
    async_add_entities([Z2MDirectLight(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectLight(Z2MDirectEntity, LightEntity):
    """A Zigbee2MQTT Direct light."""

    _attr_supported_color_modes = {ColorMode.ONOFF, ColorMode.BRIGHTNESS}

    @property
    def color_mode(self) -> ColorMode:
        return ColorMode.BRIGHTNESS if self.brightness is not None else ColorMode.ONOFF

    @property
    def is_on(self) -> bool | None:
        value = self.native_value
        if value is None:
            return None
        return str(value).upper() == "ON"

    @property
    def brightness(self) -> int | None:
        device = str(self.descriptor.get("device_friendly_name") or "")
        value = self.coordinator.states.get(device, {}).get("brightness")
        if isinstance(value, int | float):
            return max(0, min(255, round(float(value))))
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on."""
        command: dict[str, Any] = {"state": "ON"}
        if ATTR_BRIGHTNESS in kwargs:
            command["brightness"] = kwargs[ATTR_BRIGHTNESS]
        await self.coordinator.async_send_command(str(self.descriptor.get("device_friendly_name")), command)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        await self.async_send_property("OFF")
