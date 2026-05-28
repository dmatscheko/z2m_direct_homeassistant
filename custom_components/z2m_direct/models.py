"""Descriptor helpers for the Zigbee2MQTT Direct integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .const import WRITE_ACCESS

Json = dict[str, Any]


@dataclass(frozen=True)
class Z2MDevice:
    """A Zigbee2MQTT device."""

    ieee: str
    name: str
    model: str | None = None
    manufacturer: str | None = None

    @classmethod
    def from_payload(cls, payload: Json) -> "Z2MDevice":
        definition = payload.get("definition") if isinstance(payload.get("definition"), dict) else {}
        return cls(
            ieee=str(payload.get("ieee_address") or payload.get("ieeeAddr") or payload.get("friendly_name")),
            name=str(payload.get("friendly_name") or payload.get("ieee_address")),
            model=definition.get("model"),
            manufacturer=definition.get("vendor"),
        )


def descriptor_id(descriptor: Json) -> str:
    """Return a stable descriptor id."""
    return str(descriptor.get("id") or f"{descriptor.get('device_ieee_address')}:{descriptor.get('property')}")


def descriptor_device_key(descriptor: Json) -> str:
    """Return the descriptor device key used by the device registry."""
    return str(descriptor.get("device_ieee_address") or descriptor.get("device_friendly_name") or descriptor.get("id"))


def descriptor_name(descriptor: Json) -> str:
    """Return a human friendly descriptor name."""
    return str(descriptor.get("label") or descriptor.get("name") or descriptor.get("property") or descriptor_id(descriptor))


def is_commandable(descriptor: Json) -> bool:
    """Return true when the descriptor can accept commands."""
    access = descriptor.get("access")
    return isinstance(access, int) and bool(access & WRITE_ACCESS) or bool(descriptor.get("command"))


def state_value(descriptor: Json, states: dict[str, Json]) -> Any:
    """Return the latest value for a descriptor."""
    device = str(descriptor.get("device_friendly_name") or "")
    prop = descriptor.get("property")
    if device and isinstance(prop, str) and device in states and prop in states[device]:
        return states[device][prop]

    return descriptor.get("state")


def classify_descriptor(descriptor: Json, all_descriptors: list[Json] | None = None) -> str | None:
    """Map a Zigbee2MQTT expose descriptor to a Home Assistant platform."""
    prop = str(descriptor.get("property") or descriptor.get("name") or "")
    expose_type = str(descriptor.get("type") or "")
    values = descriptor.get("values") if isinstance(descriptor.get("values"), list) else []

    if prop in {"update_available", "update_state"} or "ota" in prop:
        return "update"

    if prop in {"action", "click", "side", "button"}:
        return "event"

    if expose_type == "binary" and not is_commandable(descriptor):
        return "binary_sensor"

    if expose_type == "numeric" and not is_commandable(descriptor):
        return "sensor"

    if expose_type in {"text", "enum"} and not is_commandable(descriptor):
        return "sensor"

    if prop == "state" and is_commandable(descriptor):
        if has_light_features(descriptor, all_descriptors or []):
            return "light"
        if set(values) <= {"ON", "OFF", "TOGGLE"}:
            return "switch"

    if expose_type == "switch" or (prop.endswith("_state") and set(values) <= {"ON", "OFF", "TOGGLE"} and is_commandable(descriptor)):
        return "switch"

    if expose_type == "light":
        return "light"

    if expose_type == "enum" and is_commandable(descriptor):
        return "button"

    return None


def has_light_features(descriptor: Json, descriptors: list[Json]) -> bool:
    """Return true when a state descriptor belongs to a light-like expose."""
    own_id = descriptor_id(descriptor)
    own_device = descriptor.get("device_ieee_address")
    if ":state" in own_id and any(
        item.get("device_ieee_address") == own_device and item.get("property") in {"brightness", "color_temp", "color_mode", "color"}
        for item in descriptors
    ):
        return True

    return descriptor.get("type") == "light"


def group_descriptors_by_platform(descriptors: list[Json]) -> dict[str, list[Json]]:
    """Group descriptors by Home Assistant platform."""
    grouped: dict[str, list[Json]] = {}
    for descriptor in descriptors:
        platform = classify_descriptor(descriptor, descriptors)
        if platform is not None:
            grouped.setdefault(platform, []).append(descriptor)
    return grouped
