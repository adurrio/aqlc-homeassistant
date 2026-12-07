"""Constants for the AQLC integration."""

from __future__ import annotations

DOMAIN = "aqlc"

# Config / options keys
CONF_HOST = "host"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_MANUAL_PROGRAM_ID = "manual_program_id"
# Color aggregate channel mapping (device channel indexes 0..n-1)
CONF_IDX_RED = "idx_red"
CONF_IDX_GREEN = "idx_green"
CONF_IDX_BLUE = "idx_blue"
CONF_IDX_COLD_WHITE = "idx_cold_white"
CONF_IDX_WARM_WHITE = "idx_warm_white"

DEFAULT_SCAN_INTERVAL = 10  # seconds
# On this hardware the built-in "manual" program has id 1.
DEFAULT_MANUAL_PROGRAM_ID = 1

# Gamma correction factor bounds (device web UI uses max 9.9, step 0.1).
GAMMA_MIN = 1.0
GAMMA_MAX = 9.9
GAMMA_STEP = 0.1

# Program types reported by the device
PROGRAM_TYPE_MANUAL = "MANUAL"
PROGRAM_TYPE_BUILTIN = "BUILTIN"
PROGRAM_TYPE_STATIC = "STATIC"
PROGRAM_TYPE_DAILYG = "DAILYG"
PROGRAM_TYPE_FADEINOUT = "FADEINOUT"
PROGRAM_TYPE_STORM = "STORM"

WEEKDAYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

# Heuristics to guess the color role of a channel from its device name.
NAME_HINTS = {
    CONF_IDX_RED: ("red", "czerw", "r"),
    CONF_IDX_BLUE: ("blue", "nieb", "b"),
    CONF_IDX_COLD_WHITE: ("white", "wc", "cw", "cold", "zimn"),
    CONF_IDX_WARM_WHITE: ("wfs", "warm", "ciep", "full"),
}
