"""Update platform for Zigbee2MQTT Direct."""

from __future__ import annotations

from homeassistant.components.update import UpdateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Z2MDirectEntity
from .models import group_descriptors_by_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up Zigbee2MQTT Direct update entities."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    descriptors = group_descriptors_by_platform(coordinator.entities).get("update", [])
    async_add_entities([Z2MDirectUpdate(coordinator, descriptor) for descriptor in descriptors])


class Z2MDirectUpdate(Z2MDirectEntity, UpdateEntity):
    """A Zigbee2MQTT Direct OTA update entity."""

    @property
    def installed_version(self) -> str | None:
        value = self.native_value
        return str(value) if value is not None else None

    @property
    def latest_version(self) -> str | None:
        device = str(self.descriptor.get("device_friendly_name") or "")
        value = self.coordinator.states.get(device, {}).get("update_latest_version")
        return str(value) if value is not None else None

    @property
    def title(self) -> str | None:
        return str(self.descriptor.get("device_friendly_name") or self.name)

    async def async_install(self, version: str | None = None, backup: bool = False, **kwargs: object) -> None:
        """Install an OTA update."""
        await self.coordinator.async_bridge_request("ota_update", {"id": str(self.descriptor.get("device_friendly_name"))})
