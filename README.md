# Remootio Integration for Home Assistant

A local-push custom integration for [Remootio](https://www.remootio.com/) gate and garage door controllers. It communicates directly with your device over the local LAN using the [Remootio Websocket API v3](https://github.com/remootio/remootio-api-documentation), with no cloud dependency.

---

## Features

- **Cover entity** – open, close, and stop your gate or garage door from Home Assistant
- **Real-time state** – receives push events over WebSocket (no polling delay)
- **Left-open event** – fires a `remootio_left_open` HA event when the door is left open
- **Device registry** – groups all entities under a single Remootio device entry (compatible with HomeKit, Google Home, etc.)
- **Config flow** – set up entirely through the UI, no YAML required

---

## Prerequisites

1. A **Remootio 3** device connected to your Wi-Fi
2. A **fixed/static IP address** assigned to the device (via your router's DHCP reservation)
3. A **status sensor** installed on the device
4. The **Websocket API enabled with logging** in the Remootio app

### Enabling the Websocket API

1. Open the Remootio app and navigate to your device
2. Swipe down to **Device software**
3. Tap **Websocket API settings**
4. Enable the API **with logging**
5. Note the **IP address**, **API Secret Key**, and **API Auth Key** shown — you will need these during setup

---

## Installation

### Via HACS (recommended)

1. In Home Assistant, open **HACS → Integrations → ⋮ → Custom repositories**
2. Add the URL of this repository and select **Integration**
3. Search for **Remootio** and install it
4. Restart Home Assistant

### Manual

1. Copy the `custom_components/remootio` folder into your HA `config/custom_components/` directory
2. Restart Home Assistant

---

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **Remootio**
3. Enter:
   - **IP address or hostname** of your Remootio device
   - **API Secret Key**
   - **API Auth Key**
   - A friendly name (optional, defaults to "Remootio")
4. Click **Submit**

---

## Entities

| Entity | Type | Description |
|--------|------|-------------|
| `cover.<name>` | Cover | Opens, closes, and reports state of the gate/door |

---

## Events

| Event | Payload | Description |
|-------|---------|-------------|
| `remootio_left_open` | `host`, `entry_id` | Fired when the gate/door has been left open |

Use this in automations to send a notification or close the door automatically:

```yaml
automation:
  - alias: "Close gate if left open"
    trigger:
      - platform: event
        event_type: remootio_left_open
    action:
      - service: cover.close_cover
        target:
          entity_id: cover.remootio
```

---

## Troubleshooting

**"Cannot connect" error during setup**
- Confirm the Remootio device is online and the IP address is correct
- Confirm the Websocket API is enabled *with logging* in the Remootio app
- Check that nothing is blocking port **8080** on your local network

**Entity shows as "Unavailable"**
- The integration lost its WebSocket connection. Home Assistant will attempt to reconnect automatically. You can also try disabling and re-enabling the API in the Remootio app, then restarting the device.

**State does not update**
- Ensure a status sensor is physically attached to the device. Without a sensor, Remootio reports `no sensor` and state cannot be determined.
