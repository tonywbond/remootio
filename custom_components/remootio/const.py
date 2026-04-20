"""Constants for the Remootio integration."""

DOMAIN = "remootio"

CONF_API_SECRET_KEY = "api_secret_key"
CONF_API_AUTH_KEY = "api_auth_key"

DEFAULT_NAME = "Remootio"
DEFAULT_PORT = 8080

# State strings returned by the Remootio API
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_NO_SENSOR = "no sensor"

# How often to attempt reconnection after a disconnect (seconds)
RECONNECT_INTERVAL = 30

# Listener IDs stored in hass.data
LISTENER_STATE_CHANGE = "state_change_listener"
LISTENER_LEFT_OPEN = "left_open_listener"
LISTENER_RELAY_TRIGGER = "relay_trigger_listener"
