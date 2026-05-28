"""Async JSON-RPC client for the Zigbee2MQTT Direct API."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from aiohttp import ClientSession, WSMsgType

Json = dict[str, Any]
EventCallback = Callable[[str, Json], Awaitable[None] | None]


class Z2MDirectError(Exception):
    """Base error for Zigbee2MQTT Direct failures."""


class Z2MDirectConnectionError(Z2MDirectError):
    """Raised when the gateway cannot be reached."""


class Z2MDirectAPIError(Z2MDirectError):
    """Raised when the gateway returns a JSON-RPC error."""

    def __init__(self, code: int, message: str, data: Json | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.data = data or {}


class Z2MDirectClient:
    """Small JSON-RPC 2.0 client over a persistent WebSocket."""

    def __init__(self, session: ClientSession, host: str, port: int, path: str, token: str | None = None) -> None:
        self._session = session
        self._host = host
        self._port = port
        self._path = path if path.startswith("/") else f"/{path}"
        self._token = token
        self._ws: Any | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._id = 0
        self._pending: dict[int, asyncio.Future[Json]] = {}
        self._event_callbacks: list[EventCallback] = []

    @property
    def url(self) -> str:
        """Return the websocket URL."""
        return f"ws://{self._host}:{self._port}{self._path}"

    async def connect(self) -> None:
        """Connect to the Zigbee2MQTT Direct API."""
        if self._ws is not None and not self._ws.closed:
            return

        headers = {"Authorization": f"Bearer {self._token}"} if self._token else None

        try:
            self._ws = await self._session.ws_connect(self.url, headers=headers, heartbeat=30)
        except Exception as err:  # pragma: no cover - exact aiohttp exceptions vary by version
            raise Z2MDirectConnectionError(str(err)) from err

        self._reader_task = asyncio.create_task(self._reader())

    async def close(self) -> None:
        """Close the websocket and fail outstanding requests."""
        if self._reader_task:
            self._reader_task.cancel()

        if self._ws is not None and not self._ws.closed:
            await self._ws.close()

        for future in self._pending.values():
            if not future.done():
                future.set_exception(Z2MDirectConnectionError("Connection closed"))

        self._pending.clear()

    def on_event(self, callback: EventCallback) -> Callable[[], None]:
        """Register an event callback and return an unsubscribe callback."""
        self._event_callbacks.append(callback)

        def remove() -> None:
            if callback in self._event_callbacks:
                self._event_callbacks.remove(callback)

        return remove

    async def hello(self) -> Json:
        """Read gateway information."""
        return await self.request("hello")

    async def request(self, method: str, params: Json | None = None, timeout: float = 30) -> Json:
        """Send a JSON-RPC request."""
        await self.connect()

        self._id += 1
        request_id = self._id
        future: asyncio.Future[Json] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future

        assert self._ws is not None
        await self._ws.send_json({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}})

        try:
            return await asyncio.wait_for(future, timeout)
        finally:
            self._pending.pop(request_id, None)

    async def subscribe_events(self, events: list[str] | None = None) -> Json:
        """Subscribe to push events from the gateway."""
        params: Json = {}
        if events is not None:
            params["events"] = events

        return await self.request("subscribe_events", params)

    async def _reader(self) -> None:
        assert self._ws is not None

        async for message in self._ws:
            if message.type == WSMsgType.TEXT:
                await self._handle_message(message.json())
            elif message.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR):
                break

        for future in self._pending.values():
            if not future.done():
                future.set_exception(Z2MDirectConnectionError("Connection lost"))

    async def _handle_message(self, payload: Json) -> None:
        if payload.get("method") == "event":
            params = payload.get("params") or {}
            event_type = params.get("type")
            data = params.get("data") or {}
            if isinstance(event_type, str) and isinstance(data, dict):
                for callback in tuple(self._event_callbacks):
                    result = callback(event_type, data)
                    if result is not None:
                        await result
            return

        request_id = payload.get("id")
        if not isinstance(request_id, int):
            return

        future = self._pending.get(request_id)
        if future is None or future.done():
            return

        if "error" in payload:
            error = payload["error"]
            future.set_exception(Z2MDirectAPIError(int(error.get("code", -32000)), str(error.get("message", "Request failed")), error.get("data")))
        else:
            result = payload.get("result")
            future.set_result(result if isinstance(result, dict) else {})
