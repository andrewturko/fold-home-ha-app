"""Constants for the OpenClaw integration."""

DOMAIN = "openclaw"

# Configuration keys
CONF_GATEWAY_HOST = "gateway_host"
CONF_GATEWAY_PORT = "gateway_port"
CONF_GATEWAY_TOKEN = "gateway_token"

# Defaults
DEFAULT_GATEWAY_HOST = "localhost"
DEFAULT_GATEWAY_PORT = 3033

# WebSocket command types
WS_TYPE_SEND = "openclaw/send"
WS_TYPE_SUBSCRIBE = "openclaw/subscribe"
WS_TYPE_HISTORY = "openclaw/history"
WS_TYPE_STATUS = "openclaw/status"
WS_TYPE_PAIR = "openclaw/pair"

# Attributes
ATTR_MESSAGE = "message"
ATTR_SESSION_KEY = "session_key"
ATTR_MEDIA = "media"
ATTR_MEDIA_TYPE = "media_type"
ATTR_LIMIT = "limit"

# Events
EVENT_OPENCLAW_MESSAGE = "openclaw_message"
EVENT_OPENCLAW_TYPING = "openclaw_typing"
