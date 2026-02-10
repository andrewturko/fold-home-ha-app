# OpenClaw Home Assistant Integration

Bridge between Home Assistant and OpenClaw, enabling iOS apps to communicate with OpenClaw through the HA WebSocket API.

## Features

- **WebSocket API** — Send messages, subscribe to events, get history
- **QR Pairing** — Lovelace card for easy iOS app pairing
- **Cloud Support** — Works with Nabu Casa for remote access
- **Rich Media** — Send images, audio, and video to OpenClaw

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Click the three dots menu → Custom repositories
3. Add `https://github.com/andrewturko/openclaw-ha-integration` as an Integration
4. Search for "OpenClaw" and install
5. Restart Home Assistant

### Manual

1. Copy the `custom_components/openclaw` folder to your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

1. Go to Settings → Devices & Services → Add Integration
2. Search for "OpenClaw"
3. Enter your gateway connection details:
   - **Host**: Usually `localhost` if OpenClaw runs on the same machine
   - **Port**: Default is `3033`
   - **Token**: Optional, only needed if your gateway requires authentication

## Lovelace Card

Add the pairing card to your dashboard:

```yaml
type: custom:openclaw-pairing-card
title: OpenClaw Pairing
```

Or add it through the UI:
1. Edit Dashboard → Add Card
2. Search for "OpenClaw Pairing"
3. Configure the title

## WebSocket API

The integration registers these WebSocket commands for iOS apps:

### `openclaw/send`

Send a message to OpenClaw.

```json
{
  "type": "openclaw/send",
  "message": "Hello!",
  "session_key": "optional-session-id",
  "media": "data:image/jpeg;base64,..."
}
```

### `openclaw/subscribe`

Subscribe to real-time events.

```json
{
  "type": "openclaw/subscribe",
  "session_key": "optional-session-id"
}
```

### `openclaw/history`

Get conversation history.

```json
{
  "type": "openclaw/history",
  "session_key": "optional-session-id",
  "limit": 50
}
```

### `openclaw/status`

Check gateway status.

```json
{
  "type": "openclaw/status"
}
```

### `openclaw/pair`

Generate pairing data for QR code.

```json
{
  "type": "openclaw/pair"
}
```

## iOS App Pairing

1. Add the OpenClaw Pairing card to your Lovelace dashboard
2. Open the OpenClaw iOS app
3. Tap "Scan QR Code" or go to Settings → Pair with Home Assistant
4. Scan the QR code displayed on the card
5. The app will automatically connect

The QR code contains:
- Your Home Assistant URL (prefers Nabu Casa cloud URL if available)
- A long-lived access token
- Your home's name

## Requirements

- Home Assistant 2024.1.0 or newer
- OpenClaw gateway running and accessible
- For remote access: Nabu Casa subscription or external URL configured

## Troubleshooting

### Cannot connect to gateway

- Verify OpenClaw is running: `curl http://localhost:3033/health`
- Check the host and port in the integration settings
- Ensure no firewall is blocking the connection

### QR code not generating

- Make sure you have an external URL configured (or Nabu Casa)
- Check the browser console for errors
- Try regenerating the code

### iOS app can't connect

- Verify you're on the same network (for local connections)
- For remote access, ensure Nabu Casa is connected
- Check that the token hasn't expired (regenerate QR if needed)

## Development

```bash
# Test the integration locally
cd config/custom_components
ln -s /path/to/openclaw-ha-integration/custom_components/openclaw openclaw

# Restart HA to pick up changes
ha core restart
```

## License

MIT
