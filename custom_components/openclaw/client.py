"""OpenClaw Gateway Client."""
from __future__ import annotations

import asyncio
import base64
import logging
from typing import Any, Callable

import aiohttp

_LOGGER = logging.getLogger(__name__)


class OpenClawClient:
    """Client for communicating with the local OpenClaw gateway."""

    def __init__(
        self,
        host: str,
        port: int,
        token: str | None = None,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        """Initialize the client."""
        self._host = host
        self._port = port
        self._token = token
        self._session = session
        self._own_session = False
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._subscribers: list[Callable[[dict], None]] = []
        self._listen_task: asyncio.Task | None = None

    @property
    def base_url(self) -> str:
        """Return the base URL for the gateway."""
        return f"http://{self._host}:{self._port}"

    @property
    def ws_url(self) -> str:
        """Return the WebSocket URL for the gateway."""
        return f"ws://{self._host}:{self._port}/ws"

    @property
    def headers(self) -> dict[str, str]:
        """Return the headers for requests."""
        headers = {"Content-Type": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Ensure we have a client session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
            self._own_session = True
        return self._session

    async def close(self) -> None:
        """Close the client."""
        if self._listen_task:
            self._listen_task.cancel()
            self._listen_task = None
        if self._ws:
            await self._ws.close()
            self._ws = None
        if self._own_session and self._session:
            await self._session.close()
            self._session = None

    async def check_connection(self) -> bool:
        """Check if the gateway is reachable."""
        try:
            session = await self._ensure_session()
            async with session.get(
                f"{self.base_url}/health",
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                return resp.status == 200
        except Exception as err:
            _LOGGER.debug("Connection check failed: %s", err)
            return False

    async def get_status(self) -> dict[str, Any]:
        """Get gateway status."""
        try:
            session = await self._ensure_session()
            async with session.get(
                f"{self.base_url}/api/status",
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return {"status": "online", **data}
                return {"status": "error", "code": resp.status}
        except Exception as err:
            _LOGGER.error("Failed to get status: %s", err)
            return {"status": "offline", "error": str(err)}

    async def send_message(
        self,
        message: str,
        session_key: str | None = None,
        media: str | None = None,
        media_type: str | None = None,
    ) -> dict[str, Any]:
        """Send a message to OpenClaw.
        
        Args:
            message: The text message to send.
            session_key: Optional session key for conversation continuity.
            media: Optional base64-encoded media data (data URI format).
            media_type: Optional MIME type of media.
            
        Returns:
            Response from OpenClaw gateway.
        """
        session = await self._ensure_session()
        
        payload: dict[str, Any] = {"message": message}
        
        if session_key:
            payload["sessionKey"] = session_key
            
        # Handle media if present
        if media:
            # Media comes as data URI: data:image/jpeg;base64,/9j/4AAQ...
            if media.startswith("data:"):
                # Parse data URI
                header, encoded = media.split(",", 1)
                mime = header.split(":")[1].split(";")[0]
                payload["media"] = {
                    "data": encoded,  # Already base64
                    "mimeType": mime,
                }
            else:
                # Assume raw base64
                payload["media"] = {
                    "data": media,
                    "mimeType": media_type or "application/octet-stream",
                }

        try:
            async with session.post(
                f"{self.base_url}/api/chat",
                json=payload,
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=120),  # Long timeout for LLM
            ) as resp:
                data = await resp.json()
                return {
                    "success": resp.status == 200,
                    "response": data,
                }
        except asyncio.TimeoutError:
            return {"success": False, "error": "Request timed out"}
        except Exception as err:
            _LOGGER.error("Failed to send message: %s", err)
            return {"success": False, "error": str(err)}

    async def get_history(
        self,
        session_key: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Get conversation history."""
        session = await self._ensure_session()
        
        params = {"limit": limit}
        if session_key:
            params["sessionKey"] = session_key

        try:
            async with session.get(
                f"{self.base_url}/api/history",
                params=params,
                headers=self.headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("messages", [])
                return []
        except Exception as err:
            _LOGGER.error("Failed to get history: %s", err)
            return []

    async def subscribe(
        self,
        callback: Callable[[dict], None],
        session_key: str | None = None,
    ) -> Callable[[], None]:
        """Subscribe to real-time events.
        
        Args:
            callback: Function to call with event data.
            session_key: Optional session key to filter events.
            
        Returns:
            Unsubscribe function.
        """
        self._subscribers.append(callback)
        
        # Start listening if not already
        if self._listen_task is None:
            self._listen_task = asyncio.create_task(self._listen_loop())
        
        def unsubscribe():
            if callback in self._subscribers:
                self._subscribers.remove(callback)
        
        return unsubscribe

    async def _listen_loop(self) -> None:
        """Listen for WebSocket events."""
        session = await self._ensure_session()
        
        while True:
            try:
                async with session.ws_connect(
                    self.ws_url,
                    headers=self.headers,
                ) as ws:
                    self._ws = ws
                    _LOGGER.info("Connected to OpenClaw WebSocket")
                    
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            try:
                                data = msg.json()
                                for callback in self._subscribers:
                                    callback(data)
                            except Exception as err:
                                _LOGGER.error("Error processing WS message: %s", err)
                        elif msg.type == aiohttp.WSMsgType.ERROR:
                            _LOGGER.error("WebSocket error: %s", ws.exception())
                            break
                            
            except asyncio.CancelledError:
                break
            except Exception as err:
                _LOGGER.warning("WebSocket disconnected: %s, reconnecting...", err)
                await asyncio.sleep(5)

    async def generate_pairing_data(self, ha_url: str, token: str) -> dict[str, Any]:
        """Generate pairing data for QR code.
        
        Args:
            ha_url: The Home Assistant external URL (or cloud URL).
            token: Long-lived access token for the iOS app.
            
        Returns:
            Pairing data to encode in QR code.
        """
        return {
            "url": ha_url,
            "token": token,
            "gateway": f"{self._host}:{self._port}",
        }
