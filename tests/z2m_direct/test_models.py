from custom_components.z2m_direct.models import (
    classify_descriptor,
    group_descriptors_by_platform,
    is_commandable,
    state_value,
)


def test_descriptor_classification_covers_mvp_platforms():
    descriptors = [
        {"id": "lamp:state", "device_ieee_address": "0x1", "device_friendly_name": "lamp", "property": "state", "access": 7, "values": ["ON", "OFF"]},
        {"id": "plug:state", "device_ieee_address": "0x2", "device_friendly_name": "plug", "property": "state", "access": 7, "values": ["ON", "OFF"]},
        {"id": "lamp:brightness", "device_ieee_address": "0x1", "device_friendly_name": "lamp", "property": "brightness", "type": "numeric", "access": 7},
        {"id": "sensor:temp", "device_ieee_address": "0x3", "device_friendly_name": "sensor", "property": "temperature", "type": "numeric", "unit": "C"},
        {"id": "sensor:occupancy", "device_ieee_address": "0x3", "device_friendly_name": "sensor", "property": "occupancy", "type": "binary"},
        {"id": "remote:action", "device_ieee_address": "0x4", "device_friendly_name": "remote", "property": "action", "values": ["single"]},
        {"id": "ota:update_state", "device_ieee_address": "0x5", "device_friendly_name": "ota", "property": "update_state"},
    ]

    grouped = group_descriptors_by_platform(descriptors)

    assert grouped["light"][0]["device_friendly_name"] == "lamp"
    assert grouped["switch"][0]["device_friendly_name"] == "plug"
    assert grouped["sensor"][0]["property"] == "temperature"
    assert grouped["binary_sensor"][0]["property"] == "occupancy"
    assert grouped["event"][0]["property"] == "action"
    assert grouped["update"][0]["property"] == "update_state"


def test_commandable_uses_z2m_access_bitmask_and_direct_flag():
    assert is_commandable({"access": 7})
    assert is_commandable({"command": True})
    assert not is_commandable({"access": 1})


def test_state_value_prefers_push_state_over_discovery_state():
    descriptor = {"device_friendly_name": "lamp", "property": "state", "state": "OFF"}

    assert state_value(descriptor, {"lamp": {"state": "ON"}}) == "ON"
    assert state_value(descriptor, {}) == "OFF"


def test_state_descriptor_without_light_features_is_switch():
    descriptor = {"property": "state", "access": 7, "values": ["ON", "OFF"]}

    assert classify_descriptor(descriptor, [descriptor]) == "switch"
