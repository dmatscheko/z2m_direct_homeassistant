"""Zigbee2MQTT Direct integration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import CONF_HOST, CONF_PATH, CONF_PORT, CONF_TOKEN, DEFAULT_NAME, DOMAIN, PLATFORMS

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant, ServiceCall

SERVICE_PERMIT_JOIN = "permit_join"
SERVICE_REMOVE_DEVICE = "remove_device"
SERVICE_RENAME_DEVICE = "rename_device"
SERVICE_CONFIGURE_DEVICE = "configure_device"
SERVICE_OTA_CHECK = "ota_check"
SERVICE_OTA_UPDATE = "ota_update"
SERVICE_BACKUP = "backup"


def _platforms() -> list[Any]:
    """Return Home Assistant platform enums lazily."""
    from homeassistant.const import Platform

    return [Platform(platform) for platform in PLATFORMS]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Zigbee2MQTT Direct from a config entry."""
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from .api import Z2MDirectClient
    from .coordinator import Z2MDirectCoordinator

    client = Z2MDirectClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_PORT],
        entry.data[CONF_PATH],
        entry.data.get(CONF_TOKEN),
    )
    coordinator = Z2MDirectCoordinator(hass, client)
    await coordinator.async_start()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, _platforms())
    _register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, _platforms())
    if unload_ok:
        coordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return unload_ok


def _first_coordinator(hass: HomeAssistant) -> Any:
    return next(iter(hass.data[DOMAIN].values()))


def _register_services(hass: HomeAssistant) -> None:
    import voluptuous as vol
    from homeassistant.helpers import config_validation as cv

    if hass.services.has_service(DOMAIN, SERVICE_PERMIT_JOIN):
        return

    async def call_bridge(call: ServiceCall) -> None:
        coordinator = _first_coordinator(hass)
        await coordinator.async_bridge_request(call.service, dict(call.data))

    async def call_backup(call: ServiceCall) -> None:
        coordinator = _first_coordinator(hass)
        await coordinator.async_bridge_request(SERVICE_BACKUP, dict(call.data))

    hass.services.async_register(DOMAIN, SERVICE_PERMIT_JOIN, call_bridge, schema=vol.Schema({vol.Optional("time", default=254): cv.positive_int}))
    hass.services.async_register(
        DOMAIN,
        SERVICE_REMOVE_DEVICE,
        call_bridge,
        schema=vol.Schema({vol.Required("id"): cv.string, vol.Optional("block", default=False): cv.boolean, vol.Optional("force", default=False): cv.boolean}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RENAME_DEVICE,
        call_bridge,
        schema=vol.Schema({vol.Required("from"): cv.string, vol.Required("to"): cv.string, vol.Optional("homeassistant_rename", default=True): cv.boolean}),
    )
    hass.services.async_register(DOMAIN, SERVICE_CONFIGURE_DEVICE, call_bridge, schema=vol.Schema({vol.Required("id"): cv.string}))
    hass.services.async_register(DOMAIN, SERVICE_OTA_CHECK, call_bridge, schema=vol.Schema({vol.Required("id"): cv.string}))
    hass.services.async_register(DOMAIN, SERVICE_OTA_UPDATE, call_bridge, schema=vol.Schema({vol.Required("id"): cv.string}))
    hass.services.async_register(DOMAIN, SERVICE_BACKUP, call_backup)


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate old config entries."""
    from homeassistant.const import CONF_NAME

    if CONF_NAME not in config_entry.data:
        hass.config_entries.async_update_entry(config_entry, data={**config_entry.data, CONF_NAME: DEFAULT_NAME})
    return True
