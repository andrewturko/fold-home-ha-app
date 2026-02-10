"""OpenClaw integration for Home Assistant.

This integration bridges Home Assistant with OpenClaw, enabling iOS apps
to communicate with OpenClaw through the HA WebSocket API.
"""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import OpenClawClient
from .const import (
    CONF_GATEWAY_HOST,
    CONF_GATEWAY_PORT,
    CONF_GATEWAY_TOKEN,
    DEFAULT_GATEWAY_HOST,
    DEFAULT_GATEWAY_PORT,
    DOMAIN,
)
from .websocket_api import async_register_websocket_api

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = []

# Frontend resources
FRONTEND_SCRIPT_URL = "/openclaw/openclaw-pairing-card.js"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the OpenClaw component."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up OpenClaw from a config entry."""
    host = entry.data.get(CONF_GATEWAY_HOST, DEFAULT_GATEWAY_HOST)
    port = entry.data.get(CONF_GATEWAY_PORT, DEFAULT_GATEWAY_PORT)
    token = entry.data.get(CONF_GATEWAY_TOKEN)

    session = async_get_clientsession(hass)
    client = OpenClawClient(
        host=host,
        port=port,
        token=token,
        session=session,
    )

    # Verify connection
    if not await client.check_connection():
        _LOGGER.warning(
            "Could not connect to OpenClaw gateway at %s:%s. "
            "Integration will still be set up for WebSocket commands.",
            host,
            port,
        )

    hass.data[DOMAIN] = {
        "client": client,
        "entry": entry,
    }

    # Register WebSocket API
    async_register_websocket_api(hass)

    # Register frontend resources
    await async_register_frontend(hass)

    # Set up platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        client = hass.data[DOMAIN].get("client")
        if client:
            await client.close()
        hass.data.pop(DOMAIN)

    return unload_ok


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Register the Lovelace card for pairing."""
    frontend_path = Path(__file__).parent / "frontend"
    
    # Register static path for the JS file
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/openclaw",
                str(frontend_path),
                cache_headers=False,
            )
        ]
    )

    # Add the JS module to Lovelace
    add_extra_js_url(hass, FRONTEND_SCRIPT_URL)
    
    _LOGGER.debug("Registered OpenClaw frontend resources")
