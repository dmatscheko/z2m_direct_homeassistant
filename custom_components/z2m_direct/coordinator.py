"""Coordinator for Zigbee2MQTT Direct."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Z2MDirectClient, Z2MDirectError
from .const import DOMAIN, EVENT_TYPES

Json = dict[str, Any]
_LOGGER = logging.getLogger(__name__)


class Z2MDirectCoordinator(DataUpdateCoordinator[Json]):
    """Keep gateway discovery and push state in one HA coordinator."""

    def __init__(self, hass: HomeAssistant, client: Z2MDirectClient) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(minutes=5))
        self.client = client
        self.gateway: Json = {}
        self.devices: list[Json] = []
        self.entities: list[Json] = []
        self.networks: list[Json] = []
        self.states: dict[str, Json] = {}
        self._unsubscribe_events: Any | None = None

    async def async_start(self) -> None:
        """Start push updates from the gateway."""
        self._unsubscribe_events = self.client.on_event(self._handle_event)
        await self.async_config_entry_first_refresh()
        await self.client.subscribe_events(EVENT_TYPES)

    async def async_shutdown(self) -> None:
        """Stop gateway communication."""
        if self._unsubscribe_events:
            self._unsubscribe_events()
        await self.client.close()

    async def _async_update_data(self) -> Json:
        try:
            self.gateway = await self.client.hello()
            self.devices = (await self.client.request("list_devices")).get("devices", [])
            self.entities = (await self.client.request("list_entities")).get("entities", [])
            self.networks = (await self.client.request("list_networks")).get("networks", [])
        except Z2MDirectError as err:
            raise UpdateFailed(str(err)) from err

        return self._data()

    def _data(self) -> Json:
        return {
            "gateway": self.gateway,
            "devices": self.devices,
            "entities": self.entities,
            "networks": self.networks,
            "states": self.states,
        }

    async def _handle_event(self, event_type: str, data: Json) -> None:
        if event_type == "state_changed":
            device = data.get("friendly_name")
            state = data.get("state")
            if isinstance(device, str) and isinstance(state, dict):
                self.states.setdefault(device, {}).update(state)
        elif event_type in {"device_added", "device_removed", "device_updated", "entity_added", "entity_removed"}:
            await self.async_request_refresh()
            return

        self.async_set_updated_data(self._data())

    async def async_send_command(self, device: str, command: Json, endpoint: str | None = None) -> Json:
        """Send a device command through Zigbee2MQTT."""
        params: Json = {"device": device, "command": command}
        if endpoint:
            params["endpoint"] = endpoint
        return await self.client.request("send_command", params)

    async def async_bridge_request(self, method: str, params: Json | None = None) -> Json:
        """Send a bridge command through Zigbee2MQTT."""
        return await self.client.request(method, params or {})
