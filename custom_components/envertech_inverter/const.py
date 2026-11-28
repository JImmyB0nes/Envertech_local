"""Constants for the Envertech Local integration."""

from .earnings import DEFAULT_PRICE_PER_KWH

DOMAIN = "envertech_inverter"
MANUFACTURER = "JimmyBones"
INTEGRATION_NAME = "Envertech Local"
DEVICE_NAME = "Envertech API"
DEFAULT_PORT = 14889

CONF_POLL_INTERVAL = "poll_interval"
DEFAULT_POLL_INTERVAL = 5
POLL_INTERVAL_CHOICES = (5, 10, 30)

DISCOVERY_TIMEOUT = 5.0

CONF_PRICE_PER_KWH = "price_per_kwh"

EMETER_TYPE_LABELS = {
    0: "none",
    1: "single-phase",
    3: "three-phase",
}
MI_PHASE_LABELS = {0: "not set", 1: "A", 2: "B", 3: "C"}
