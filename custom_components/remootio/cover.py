"""Remootio cover (garage door / gate) platform."""
from __future__ import annotations

import logging
from typing import Any, NoReturn

import aioremootio

from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME, STATE_CLOSED, STATE_OPEN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DEFAULT_NAME,
    DOMAIN,
    STATE_NO_SENSOR,
    STATE_OPEN as REMOOTIO_OPEN,
    STATE_CLOSED as REMOOTIO_CLOSED,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Remootio cover entities from a config entry."""
    client: aioremootio.RemootioClient = hass.data[DOMAIN][entry.entry_id]
    name = entry.data.get(CONF_NAME, DEFAULT_NAME)
    host = entry.data[CONF_HOST]

    entity = RemootioCover(client, entry.entry_id, name, host)
    async_add_entities([entity])


class RemootioCover(CoverEntity):
    """Representation of a Remootio-controlled gate or garage door."""

    _attr_has_entity_name = True
    _attr_device_class = CoverDeviceClass.GARAGE
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
    )

    def __init__(
        self,
        client: aioremootio.RemootioClient,
        entry_id: str,
        name: str,
        host: str,
    ) -> None:
        """Initialise the cover entity."""
        self._client = client
        self._entry_id = entry_id
        self._host = host
        self._attr_unique_id = f"remootio_{host}_cover"
        self._attr_name = name
        self._remootio_state: str | None = None  # "open" / "closed" / "no sensor"

        # Device registry entry - groups all entities from this Remootio unit
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, host)},
            name=name,
            manufacturer="Remootio",
            model="Remootio 3",
            configuration_url=f"http://{host}",
        )

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def async_added_to_hass(self) -> None:
        """Subscribe to Remootio events once the entity is registered."""

        class _StateChangeListener(aioremootio.Listener[aioremootio.StateChange]):
            def __init__(listener_self) -> None:
                super().__init__()

            async def execute(
                listener_self,
                client: aioremootio.RemootioClient,
                subject: aioremootio.StateChange,
            ) -> NoReturn:
                _LOGGER.debug(
                    "Remootio state change: %s → %s",
                    subject.old_state,
                    subject.new_state,
                )
                self._remootio_state = str(subject.new_state).lower()
                self.async_write_ha_state()

        class _LeftOpenListener(aioremootio.Listener[aioremootio.Event]):
            async def execute(
                listener_self,
                client: aioremootio.RemootioClient,
                subject: aioremootio.Event,
            ) -> NoReturn:
                _LOGGER.warning(
                    "Remootio at %s: gate/door has been left open!", self._host
                )
                self.hass.bus.async_fire(
                    f"{DOMAIN}_left_open",
                    {"host": self._host, "entry_id": self._entry_id},
                )

        await self._client.register_state_change_listener(_StateChangeListener())
        await self._client.register_event_listener(_LeftOpenListener())

        # Fetch current state immediately
        await self._async_refresh_state()

    async def async_will_remove_from_hass(self) -> None:
        """Disconnect cleanly when the entity is removed."""
        # aioremootio cleans up listeners automatically on disconnect;
        # the integration-level unload handles the actual disconnect call.

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------

    async def _async_refresh_state(self) -> None:
        """Query the device for its current state."""
        try:
            await self._client.send_query()
        except Exception as err:  # pylint: disable=broad-except
            _LOGGER.warning("Could not query Remootio state: %s", err)

    @property
    def is_closed(self) -> bool | None:
        """Return True if the cover is closed."""
        if self._remootio_state is None:
            return None
        if self._remootio_state == REMOOTIO_CLOSED:
            return True
        if self._remootio_state == REMOOTIO_OPEN:
            return False
        # "no sensor" – we can't determine position
        return None

    @property
    def is_opening(self) -> bool:
        """Remootio does not expose an 'opening' intermediate state."""
        return False

    @property
    def is_closing(self) -> bool:
        """Remootio does not expose a 'closing' intermediate state."""
        return False

    @property
    def available(self) -> bool:
        """Return True when the WebSocket connection is alive."""
        return self._client.connected

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the gate or garage door."""
        _LOGGER.debug("Sending OPEN to Remootio at %s", self._host)
        try:
            await self._client.send_open()
        except Exception as err:  # pylint: disable=broad-except
            _LOGGER.error("Failed to open Remootio cover: %s", err)

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the gate or garage door."""
        _LOGGER.debug("Sending CLOSE to Remootio at %s", self._host)
        try:
            await self._client.send_close()
        except Exception as err:  # pylint: disable=broad-except
            _LOGGER.error("Failed to close Remootio cover: %s", err)

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Trigger the output (acts as a stop/toggle pulse on most motors)."""
        _LOGGER.debug("Sending TRIGGER to Remootio at %s", self._host)
        try:
            await self._client.send_trigger()
        except Exception as err:  # pylint: disable=broad-except
            _LOGGER.error("Failed to trigger Remootio cover: %s", err)

    async def async_update(self) -> None:
        """Poll the device state (called periodically by HA if push events are missed)."""
        await self._async_refresh_state()
