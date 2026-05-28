import asyncio

import pytest

from custom_components.z2m_direct.api import Z2MDirectAPIError, Z2MDirectClient


class FakeMessage:
    def __init__(self, payload):
        self.type = 1
        self._payload = payload

    def json(self):
        return self._payload


class FakeWebSocket:
    closed = False

    def __init__(self):
        self.sent = []
        self.messages = asyncio.Queue()

    async def send_json(self, payload):
        self.sent.append(payload)

    async def close(self):
        self.closed = True

    def __aiter__(self):
        return self

    async def __anext__(self):
        payload = await self.messages.get()
        if payload is None:
            raise StopAsyncIteration
        return FakeMessage(payload)


class FakeSession:
    def __init__(self, ws):
        self.ws = ws
        self.calls = []

    async def ws_connect(self, url, headers=None, heartbeat=None):
        self.calls.append({"url": url, "headers": headers, "heartbeat": heartbeat})
        return self.ws


@pytest.mark.asyncio
async def test_request_sends_json_rpc_and_returns_result():
    ws = FakeWebSocket()
    client = Z2MDirectClient(FakeSession(ws), "host", 8099, "/direct", "token")

    task = asyncio.create_task(client.request("hello"))
    await asyncio.sleep(0)

    assert ws.sent == [{"jsonrpc": "2.0", "id": 1, "method": "hello", "params": {}}]
    ws.messages.put_nowait({"jsonrpc": "2.0", "id": 1, "result": {"api_version": 1}})

    assert await task == {"api_version": 1}
    await client.close()


@pytest.mark.asyncio
async def test_request_raises_json_rpc_error():
    ws = FakeWebSocket()
    client = Z2MDirectClient(FakeSession(ws), "host", 8099, "/direct")

    task = asyncio.create_task(client.request("missing"))
    await asyncio.sleep(0)
    ws.messages.put_nowait({"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found"}})

    with pytest.raises(Z2MDirectAPIError) as err:
        await task

    assert err.value.code == -32601
    await client.close()


@pytest.mark.asyncio
async def test_events_are_dispatched_to_callbacks():
    ws = FakeWebSocket()
    client = Z2MDirectClient(FakeSession(ws), "host", 8099, "/direct")
    events = []
    client.on_event(lambda event_type, data: events.append((event_type, data)))

    await client.connect()
    ws.messages.put_nowait({"jsonrpc": "2.0", "method": "event", "params": {"type": "state_changed", "data": {"friendly_name": "lamp"}}})
    await asyncio.sleep(0)

    assert events == [("state_changed", {"friendly_name": "lamp"})]
    await client.close()
