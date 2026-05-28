# Zigbee2MQTT Direct for Home Assistant


> **Only for testing!**
>
> This is not intended for production use.


`z2m_direct` is a brokerless Home Assistant custom integration for a Zigbee2MQTT gateway exposing the Home Assistant Direct WebSocket/JSON-RPC API.

It keeps Zigbee radio handling, converters, OTA, groups, binding, and coordinator management in Zigbee2MQTT, while Home Assistant creates native entities directly from Zigbee2MQTT metadata and push events.

## HACS Installation

1. Add this repository to HACS as a custom repository.
2. Select category `Integration`.
3. Install `Zigbee2MQTT Direct`.
4. Restart Home Assistant.
5. Add the integration from **Settings > Devices & services > Add integration**.

## Zigbee2MQTT Configuration

Enable the Direct API in Zigbee2MQTT:

```yaml
homeassistant_direct:
  enabled: true
  port: 8099
  path: /api/homeassistant/direct
  # auth_token: optional-secret-token
```

MQTT can be omitted when Zigbee2MQTT is only used through Direct mode.

## Supported MVP Platforms

- Sensor
- Binary sensor
- Switch
- Light
- Button
- Event
- Update

The integration uses Zigbee2MQTT exposes as the source of entity metadata. Commands and services are forwarded to Zigbee2MQTT through the Direct API.

## Services

- `z2m_direct.permit_join`
- `z2m_direct.remove_device`
- `z2m_direct.rename_device`
- `z2m_direct.configure_device`
- `z2m_direct.ota_check`
- `z2m_direct.ota_update`
- `z2m_direct.backup`

## Running Tests

Create a local virtual environment and install the lightweight test dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Run the test suite:

```bash
python -m pytest
```

The current tests cover the standalone JSON-RPC client and Zigbee2MQTT expose descriptor mapping. They intentionally do not require a full Home Assistant checkout yet.

For a quick syntax-only check without installing dependencies:

```bash
python - <<'PY'
import ast
from pathlib import Path
for path in sorted(list(Path('custom_components/z2m_direct').glob('*.py')) + list(Path('tests/z2m_direct').glob('*.py'))):
    ast.parse(path.read_text(), filename=str(path))
print('python syntax ok')
PY
```

## Development

The Home Assistant integration lives under `custom_components/z2m_direct`.

The lightweight unit tests live under `tests/z2m_direct` and cover the JSON-RPC client and descriptor-to-platform mapping helpers.
