"""Config flow for OpenClaw integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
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

_LOGGER = logging.getLogger(__name__)


class OpenClawConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenClaw."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            # Test connection
            session = async_get_clientsession(self.hass)
            client = OpenClawClient(
                host=user_input[CONF_GATEWAY_HOST],
                port=user_input[CONF_GATEWAY_PORT],
                token=user_input.get(CONF_GATEWAY_TOKEN),
                session=session,
            )

            if await client.check_connection():
                # Prevent duplicate entries
                await self.async_set_unique_id(
                    f"{user_input[CONF_GATEWAY_HOST]}:{user_input[CONF_GATEWAY_PORT]}"
                )
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title="OpenClaw",
                    data=user_input,
                )
            else:
                errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_GATEWAY_HOST, default=DEFAULT_GATEWAY_HOST
                    ): str,
                    vol.Required(
                        CONF_GATEWAY_PORT, default=DEFAULT_GATEWAY_PORT
                    ): int,
                    vol.Optional(CONF_GATEWAY_TOKEN): str,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> OpenClawOptionsFlow:
        """Get the options flow for this handler."""
        return OpenClawOptionsFlow(config_entry)


class OpenClawOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for OpenClaw."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_GATEWAY_HOST,
                        default=self.config_entry.data.get(
                            CONF_GATEWAY_HOST, DEFAULT_GATEWAY_HOST
                        ),
                    ): str,
                    vol.Required(
                        CONF_GATEWAY_PORT,
                        default=self.config_entry.data.get(
                            CONF_GATEWAY_PORT, DEFAULT_GATEWAY_PORT
                        ),
                    ): int,
                    vol.Optional(
                        CONF_GATEWAY_TOKEN,
                        default=self.config_entry.data.get(CONF_GATEWAY_TOKEN, ""),
                    ): str,
                }
            ),
        )
