"""WebSocket API for OpenClaw integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import (
    ATTR_LIMIT,
    ATTR_MEDIA,
    ATTR_MEDIA_TYPE,
    ATTR_MESSAGE,
    ATTR_SESSION_KEY,
    DOMAIN,
    WS_TYPE_HISTORY,
    WS_TYPE_PAIR,
    WS_TYPE_SEND,
    WS_TYPE_STATUS,
    WS_TYPE_SUBSCRIBE,
)

_LOGGER = logging.getLogger(__name__)


def async_register_websocket_api(hass: HomeAssistant) -> None:
    """Register WebSocket API commands."""
    websocket_api.async_register_command(hass, websocket_send)
    websocket_api.async_register_command(hass, websocket_subscribe)
    websocket_api.async_register_command(hass, websocket_history)
    websocket_api.async_register_command(hass, websocket_status)
    websocket_api.async_register_command(hass, websocket_pair)


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TYPE_SEND,
        vol.Required(ATTR_MESSAGE): str,
        vol.Optional(ATTR_SESSION_KEY): str,
        vol.Optional(ATTR_MEDIA): str,
        vol.Optional(ATTR_MEDIA_TYPE): str,
    }
)
@websocket_api.async_response
async def websocket_send(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle openclaw/send WebSocket command.
    
    Send a message (text and/or media) to OpenClaw and return the response.
    """
    if DOMAIN not in hass.data:
        connection.send_error(msg["id"], "not_configured", "OpenClaw is not configured")
        return

    client = hass.data[DOMAIN]["client"]

    try:
        response = await client.send_message(
            message=msg[ATTR_MESSAGE],
            session_key=msg.get(ATTR_SESSION_KEY),
            media=msg.get(ATTR_MEDIA),
            media_type=msg.get(ATTR_MEDIA_TYPE),
        )
        
        if response.get("success"):
            connection.send_result(msg["id"], response)
        else:
            connection.send_error(
                msg["id"],
                "send_failed",
                response.get("error", "Unknown error"),
            )
    except Exception as err:
        _LOGGER.exception("Error sending message")
        connection.send_error(msg["id"], "send_failed", str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TYPE_SUBSCRIBE,
        vol.Optional(ATTR_SESSION_KEY): str,
    }
)
@websocket_api.async_response
async def websocket_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle openclaw/subscribe WebSocket command.
    
    Subscribe to real-time events from OpenClaw (streaming responses, etc.).
    """
    if DOMAIN not in hass.data:
        connection.send_error(msg["id"], "not_configured", "OpenClaw is not configured")
        return

    client = hass.data[DOMAIN]["client"]

    @callback
    def handle_event(event_data: dict) -> None:
        """Forward events to the WebSocket connection."""
        connection.send_message(
            {
                "id": msg["id"],
                "type": "event",
                "event": event_data,
            }
        )

    try:
        unsubscribe = await client.subscribe(
            callback=handle_event,
            session_key=msg.get(ATTR_SESSION_KEY),
        )
        
        # Store unsubscribe function for cleanup
        connection.subscriptions[msg["id"]] = unsubscribe
        
        connection.send_result(msg["id"], {"subscribed": True})
    except Exception as err:
        _LOGGER.exception("Error subscribing to events")
        connection.send_error(msg["id"], "subscribe_failed", str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TYPE_HISTORY,
        vol.Optional(ATTR_SESSION_KEY): str,
        vol.Optional(ATTR_LIMIT, default=50): int,
    }
)
@websocket_api.async_response
async def websocket_history(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle openclaw/history WebSocket command.
    
    Get conversation history.
    """
    if DOMAIN not in hass.data:
        connection.send_error(msg["id"], "not_configured", "OpenClaw is not configured")
        return

    client = hass.data[DOMAIN]["client"]

    try:
        messages = await client.get_history(
            session_key=msg.get(ATTR_SESSION_KEY),
            limit=msg.get(ATTR_LIMIT, 50),
        )
        connection.send_result(msg["id"], {"messages": messages})
    except Exception as err:
        _LOGGER.exception("Error getting history")
        connection.send_error(msg["id"], "history_failed", str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TYPE_STATUS,
    }
)
@websocket_api.async_response
async def websocket_status(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle openclaw/status WebSocket command.
    
    Get OpenClaw gateway status.
    """
    if DOMAIN not in hass.data:
        connection.send_result(msg["id"], {"status": "not_configured"})
        return

    client = hass.data[DOMAIN]["client"]

    try:
        status = await client.get_status()
        connection.send_result(msg["id"], status)
    except Exception as err:
        _LOGGER.exception("Error getting status")
        connection.send_error(msg["id"], "status_failed", str(err))


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_TYPE_PAIR,
    }
)
@websocket_api.async_response
async def websocket_pair(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Handle openclaw/pair WebSocket command.
    
    Generate pairing data for iOS app QR code.
    """
    if DOMAIN not in hass.data:
        connection.send_error(msg["id"], "not_configured", "OpenClaw is not configured")
        return

    try:
        # Get the external URL (prefer cloud if available)
        cloud = hass.data.get("cloud")
        if cloud and hasattr(cloud, "remote") and cloud.remote.is_connected:
            ha_url = f"https://{cloud.remote.instance_domain}"
        else:
            ha_url = hass.config.external_url or hass.config.internal_url or ""

        if not ha_url:
            connection.send_error(
                msg["id"],
                "no_url",
                "No external URL configured. Set external_url in configuration.yaml or use Nabu Casa.",
            )
            return

        # Create a long-lived access token for the iOS app
        user = await hass.auth.async_get_user(connection.user.id)
        if not user:
            connection.send_error(msg["id"], "no_user", "User not found")
            return

        refresh_token = await hass.auth.async_create_refresh_token(
            user,
            client_name="OpenClaw iOS App",
            token_type="long_lived_access_token",
            access_token_expiration=365 * 24 * 60 * 60,  # 1 year
        )
        access_token = hass.auth.async_create_access_token(refresh_token)

        # Build pairing data
        pairing_data = {
            "url": ha_url,
            "token": access_token,
            "instanceName": hass.config.location_name or "Home Assistant",
        }

        connection.send_result(msg["id"], {"pairing": pairing_data})
    except Exception as err:
        _LOGGER.exception("Error generating pairing data")
        connection.send_error(msg["id"], "pair_failed", str(err))
