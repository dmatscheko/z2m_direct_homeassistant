"""Entity base classes for Zigbee2MQTT Direct."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import Z2MDirectCoordinator
from .models import descriptor_device_key, descriptor_id, descriptor_name, state_value

Json = dict[str, Any]


class Z2MDirectEntity(CoordinatorEntity[Z2MDirectCoordinator]):
    """Base entity backed by a Zigbee2MQTT Direct descriptor."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: Z2MDirectCoordinator, descriptor: Json) -> None:
        super().__init__(coordinator)
        self.descriptor = descriptor
        self._attr_unique_id = descriptor_id(descriptor)
        self._attr_translation_key = str(descriptor.get("property") or descriptor.get("name") or "entity")
        self._attr_name = descriptor_name(descriptor)

    @property
    def device_info(self) -> DeviceInfo:
        device_key = descriptor_device_key(self.descriptor)
        friendly_name = str(self.descriptor.get("device_friendly_name") or device_key)
        device = next(
            (
                item
                for item in self.coordinator.devices
                if item.get("ieee_address") == device_key or item.get("friendly_name") == self.descriptor.get("device_friendly_name")
            ),
            {},
        )
        definition = device.get("definition") if isinstance(device.get("definition"), dict) else {}

        return DeviceInfo(
            identifiers={(DOMAIN, device_key)},
            name=friendly_name,
            manufacturer=definition.get("vendor"),
            model=definition.get("model"),
            sw_version=definition.get("description"),
            via_device=(DOMAIN, "main"),
        )

    @property
    def native_value(self) -> Any:
        return state_value(self.descriptor, self.coordinator.states)

    @property
    def available(self) -> bool:
        return True

    async def async_send_property(self, value: Any) -> None:
        """Send a single-property command."""
        device = str(self.descriptor.get("device_friendly_name"))
        prop = str(self.descriptor.get("property"))
        endpoint = self.descriptor.get("endpoint")
        await self.coordinator.async_send_command(device, {prop: value}, str(endpoint) if endpoint else None)
