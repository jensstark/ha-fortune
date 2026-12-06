"""Constants for the Fortune integration."""

from __future__ import annotations

from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "fortune"
PLATFORMS: Final = [Platform.BUTTON, Platform.SELECT, Platform.SENSOR]

DEFAULT_USER_DIR: Final = "fortune"
BUNDLED_DIR: Final = "databases"
SUBENTRY_PROFILE: Final = "profile"

CONF_USER_DIR: Final = "user_dir"
CONF_SOURCES: Final = "sources"
CONF_DATABASES: Final = "databases"
CONF_OFFENSIVE_DATABASES: Final = "offensive_databases"  # form only, merged into databases
CONF_PERCENTAGES: Final = "percentages"  # {database: percent}
CONF_SET_PERCENTAGES: Final = "set_percentages"  # form only: show the percentage page
CONF_QUICK: Final = "quick"  # form only: quick selection of databases
QUICK_MANUAL: Final = "manual"
QUICK_ALL_STANDARD: Final = "all_standard"
QUICK_ALL_OFFENSIVE: Final = "all_offensive"
QUICK_ALL: Final = "all"
QUICK_NONE: Final = "none"
QUICK_OPTIONS: Final = [
    QUICK_MANUAL,
    QUICK_ALL_STANDARD,
    QUICK_ALL_OFFENSIVE,
    QUICK_ALL,
    QUICK_NONE,
]
CONF_ALL: Final = "all"
CONF_OFFENSIVE: Final = "offensive"
CONF_LISTS: Final = "lists"  # UI choice that sets CONF_ALL / CONF_OFFENSIVE
CONF_EQUAL: Final = "equal"
CONF_LENGTH_FILTER: Final = "length_filter"
CONF_LENGTH: Final = "length"
CONF_SHOW_FILE: Final = "show_file"
CONF_FIT_STATE: Final = "fit_state"  # only fortunes that fit into a state
CONF_INTERVAL: Final = "interval"
CONF_DRAW_TIME: Final = "draw_time"  # optional daily draw at HH:MM:SS
CONF_NO_REPEAT: Final = "no_repeat"  # do not repeat the last N fortunes

ATTR_CONFIG_ENTRY_ID: Final = "config_entry_id"
ATTR_WAIT: Final = "wait"
ATTR_PATTERN: Final = "pattern"
ATTR_IGNORE_CASE: Final = "ignore_case"
ATTR_MAX_RESULTS: Final = "max_results"
ATTR_FILE: Final = "file"
ATTR_ROTATED: Final = "rotated"

LENGTH_ANY: Final = "any"
LENGTH_SHORT: Final = "short"
LENGTH_LONG: Final = "long"
LENGTH_FILTERS: Final = [LENGTH_ANY, LENGTH_SHORT, LENGTH_LONG]

LISTS_STANDARD: Final = "standard"  # neither -a nor -o
LISTS_ALL: Final = "all"  # -a
LISTS_OFFENSIVE: Final = "offensive"  # -o
LISTS_OPTIONS: Final = [LISTS_STANDARD, LISTS_ALL, LISTS_OFFENSIVE]

DEFAULT_LENGTH: Final = 160
DEFAULT_INTERVAL: Final = 60  # minutes, 0 = only on demand
DEFAULT_MAX_RESULTS: Final = 50
DEFAULT_NO_REPEAT: Final = 20
MAX_NO_REPEAT: Final = 1000
REPEAT_TRIES: Final = 25  # draws before a repeat is accepted
MAX_STATE_LENGTH: Final = 255  # Home Assistant limit for a state
ELLIPSIS: Final = "\u2026"

SERVICE_GET: Final = "get"
SERVICE_SEARCH: Final = "search"
SERVICE_LIST_FILES: Final = "list_files"
SERVICE_STRFILE: Final = "strfile"

CARD_URL: Final = "/fortune_static/fortune-profile-card.js"
CARD_FILE: Final = "www/fortune-profile-card.js"
WS_PROFILES: Final = "fortune/profiles"
WS_UPDATE_PROFILE: Final = "fortune/update_profile"
WS_CREATE_PROFILE: Final = "fortune/create_profile"
WS_DELETE_PROFILE: Final = "fortune/delete_profile"
