"""Config flow for the Remootio integration."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import aioremootio
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_API_AUTH_KEY,
    CONF_API_SECRET_KEY,
    DEFAULT_NAME,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_API_SECRET_KEY): str,
        vol.Required(CONF_API_AUTH_KEY): str,
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
    }
)


class RemootioConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Remootio."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            api_secret_key = user_input[CONF_API_SECRET_KEY].strip()
            api_auth_key = user_input[CONF_API_AUTH_KEY].strip()
            name = user_input.get(CONF_NAME, DEFAULT_NAME)

            # Avoid duplicate entries for the same host
            await self.async_set_unique_id(host.lower())
            self._abort_if_unique_id_configured()

            # Attempt a test connection to validate credentials
            error = await _test_connection(
                async_get_clientsession(self.hass),
                host,
                api_secret_key,
                api_auth_key,
            )

            if error:
                errors["base"] = error
            else:
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_HOST: host,
                        CONF_API_SECRET_KEY: api_secret_key,
                        CONF_API_AUTH_KEY: api_auth_key,
                        CONF_NAME: name,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )


async def _test_connection(
    session: aiohttp.ClientSession,
    host: str,
    api_secret_key: str,
    api_auth_key: str,
) -> str | None:
    """Try to connect to the Remootio device and return an error key if it fails."""
    connection_options = aioremootio.ConnectionOptions(host, api_secret_key, api_auth_key)
    client: aioremootio.RemootioClient | None = None

    try:
        client = await aioremootio.RemootioClient(
            connection_options,
            session,
            aioremootio.LoggerConfiguration(logger=_LOGGER),
            [],
        )
    except aioremootio.RemootioClientConnectionEstablishmentError:
        return "cannot_connect"
    except aioremootio.RemootioClientAuthenticationError:
        return "invalid_auth"
    except Exception:  # pylint: disable=broad-except
        _LOGGER.exception("Unexpected error during Remootio test connection")
        return "unknown"
    finally:
        if client is not None:
            await client.disconnect()

    return None
