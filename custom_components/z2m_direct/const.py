"""Constants for the Zigbee2MQTT Direct integration."""

from __future__ import annotations

DOMAIN = "z2m_direct"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_PATH = "path"
CONF_TOKEN = "token"

DEFAULT_HOST = "localhost"
DEFAULT_PORT = 8099
DEFAULT_PATH = "/api/homeassistant/direct"
DEFAULT_NAME = "Zigbee2MQTT Direct"

PLATFORMS = [
    "sensor",
    "binary_sensor",
    "switch",
    "light",
    "button",
    "event",
    "update",
]

WRITE_ACCESS = 2

EVENT_TYPES = [
    "device_added",
    "device_removed",
    "device_updated",
    "entity_added",
    "entity_removed",
    "state_changed",
    "availability_changed",
    "bridge_event",
    "log",
]
