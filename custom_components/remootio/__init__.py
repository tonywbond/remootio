"""The Remootio integration."""
from __future__ import annotations

import logging
from typing import NoReturn

import aiohttp
import aioremootio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_API_AUTH_KEY,
    CONF_API_SECRET_KEY,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.COVER]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Remootio from a config entry."""
    host = entry.data[CONF_HOST]
    api_secret_key = entry.data[CONF_API_SECRET_KEY]
    api_auth_key = entry.data[CONF_API_AUTH_KEY]

    session = async_get_clientsession(hass)

    connection_options = aioremootio.ConnectionOptions(
        host,
        api_secret_key,
        api_auth_key,
    )

    try:
        client = await aioremootio.RemootioClient(
            connection_options,
            session,
            aioremootio.LoggerConfiguration(logger=_LOGGER),
            [],
        )
    except aioremootio.RemootioClientConnectionEstablishmentError as err:
        raise ConfigEntryNotReady(
            f"Unable to connect to Remootio device at {host}"
        ) from err
    except Exception as err:  # pylint: disable=broad-except
        _LOGGER.error("Unexpected error setting up Remootio at %s: %s", host, err)
        raise ConfigEntryNotReady from err

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = client

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Register a listener to reload the entry if options change
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Remootio config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        client: aioremootio.RemootioClient = hass.data[DOMAIN].pop(entry.entry_id)
        await client.disconnect()

    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)
