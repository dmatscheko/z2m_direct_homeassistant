"""Config flow for Zigbee2MQTT Direct."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import Z2MDirectClient, Z2MDirectError
from .const import CONF_HOST, CONF_PATH, CONF_PORT, CONF_TOKEN, DEFAULT_HOST, DEFAULT_NAME, DEFAULT_PATH, DEFAULT_PORT, DOMAIN


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Validate user input can connect to Zigbee2MQTT Direct."""
    client = Z2MDirectClient(
        async_get_clientsession(hass),
        data[CONF_HOST],
        data[CONF_PORT],
        data[CONF_PATH],
        data.get(CONF_TOKEN) or None,
    )
    try:
        hello = await client.hello()
    finally:
        await client.close()

    if hello.get("api_version") != 1:
        raise Z2MDirectError("Unsupported API version")

    return {"title": data.get(CONF_NAME) or hello.get("server") or DEFAULT_NAME}


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Zigbee2MQTT Direct."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> Any:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            await self.async_set_unique_id(f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}{user_input[CONF_PATH]}")
            self._abort_if_unique_id_configured()

            try:
                info = await validate_input(self.hass, user_input)
            except Z2MDirectError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title=info["title"], data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                    vol.Required(CONF_HOST, default=DEFAULT_HOST): str,
                    vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
                    vol.Required(CONF_PATH, default=DEFAULT_PATH): str,
                    vol.Optional(CONF_TOKEN): str,
                }
            ),
            errors=errors,
        )
