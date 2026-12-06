"""Websocket commands for the Fortune profile card."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

from homeassistant.components.websocket_api import async_register_command
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntryState, ConfigSubentry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.translation import (
    async_get_exception_message,
    async_get_translations,
)
import voluptuous as vol

from .const import (
    CONF_ALL,
    CONF_DATABASES,
    CONF_DRAW_TIME,
    CONF_EQUAL,
    CONF_FIT_STATE,
    CONF_INTERVAL,
    CONF_LENGTH,
    CONF_LENGTH_FILTER,
    CONF_LISTS,
    CONF_NO_REPEAT,
    CONF_OFFENSIVE,
    CONF_PERCENTAGES,
    CONF_SHOW_FILE,
    CONF_SOURCES,
    DEFAULT_INTERVAL,
    DEFAULT_LENGTH,
    DEFAULT_NO_REPEAT,
    DOMAIN,
    LENGTH_ANY,
    LENGTH_FILTERS,
    LISTS_OPTIONS,
    MAX_NO_REPEAT,
    SUBENTRY_PROFILE,
    WS_CREATE_PROFILE,
    WS_DELETE_PROFILE,
    WS_PROFILES,
    WS_UPDATE_PROFILE,
)
from .coordinator import (
    FortuneConfigEntry,
    clean_profile,
    lists_from,
    normalized_profile,
    options_from,
)
from .engine import FortuneError

ATTR_PROFILE = "profile_id"
ATTR_DATA = "data"

NEW_PROFILE: dict[str, Any] = {
    CONF_DATABASES: [],
    CONF_PERCENTAGES: {},
    CONF_SOURCES: "",
    CONF_ALL: False,
    CONF_OFFENSIVE: False,
    CONF_EQUAL: False,
    CONF_LENGTH_FILTER: LENGTH_ANY,
    CONF_LENGTH: DEFAULT_LENGTH,
    CONF_FIT_STATE: False,
    CONF_NO_REPEAT: DEFAULT_NO_REPEAT,
    CONF_SHOW_FILE: False,
    CONF_INTERVAL: DEFAULT_INTERVAL,
}

# What the card may change.
CARD_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_NAME): vol.All(str, vol.Strip, vol.Length(min=1, max=100)),
        vol.Optional(CONF_DATABASES): [str],
        vol.Optional(CONF_PERCENTAGES): {str: vol.All(vol.Coerce(float), vol.Range(0, 100))},
        vol.Optional(CONF_SOURCES): str,
        vol.Optional(CONF_LISTS): vol.In(LISTS_OPTIONS),
        vol.Optional(CONF_EQUAL): bool,
        vol.Optional(CONF_LENGTH_FILTER): vol.In(LENGTH_FILTERS),
        vol.Optional(CONF_LENGTH): vol.All(vol.Coerce(int), vol.Range(1, 100000)),
        vol.Optional(CONF_FIT_STATE): bool,
        vol.Optional(CONF_NO_REPEAT): vol.All(vol.Coerce(int), vol.Range(0, MAX_NO_REPEAT)),
        vol.Optional(CONF_SHOW_FILE): bool,
        vol.Optional(CONF_INTERVAL): vol.All(vol.Coerce(int), vol.Range(0, 10080)),
        vol.Optional(CONF_DRAW_TIME): vol.Any(None, "", vol.Match(r"^\d{2}:\d{2}(:\d{2})?$")),
    }
)


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register the websocket commands."""
    async_register_command(hass, ws_profiles)
    async_register_command(hass, ws_update_profile)
    async_register_command(hass, ws_create_profile)
    async_register_command(hass, ws_delete_profile)


def _loaded_entry(hass: HomeAssistant) -> FortuneConfigEntry | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry
    return None


@websocket_command({vol.Required("type"): WS_PROFILES, vol.Optional("language"): str})
@require_admin
@async_response
async def ws_profiles(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the databases and the profiles with their settings."""
    entry = _loaded_entry(hass)
    if entry is None:
        connection.send_error(
            msg["id"],
            "not_loaded",
            async_get_exception_message(DOMAIN, "entry_not_loaded"),
        )
        return
    catalog = await hass.async_add_executor_job(entry.runtime_data.library.catalog)
    known = {name for name, _, _ in catalog}
    profiles = []
    for subentry in entry.subentries.values():
        if subentry.subentry_type != SUBENTRY_PROFILE:  # pragma: no cover
            continue
        data = normalized_profile(subentry.data, known)
        data[CONF_LISTS] = lists_from(data)
        profiles.append({"id": subentry.subentry_id, "title": subentry.title, "data": data})
    connection.send_result(
        msg["id"],
        {
            "databases": [
                {"name": name, "count": count, "offensive": offensive}
                for name, count, offensive in catalog
            ],
            "profiles": profiles,
            "texts": await _async_texts(hass, msg.get("language") or hass.config.language),
        },
    )


async def _async_texts(hass: HomeAssistant, language: str) -> dict[str, Any]:
    """Labels, help texts and option names of the profile form, in the given language."""
    prefix = f"component.{DOMAIN}."
    texts: dict[str, Any] = {"label": {}, "help": {}, "options": {}}
    for category in ("config_subentries", "selector"):
        found = await async_get_translations(hass, language, category, [DOMAIN])
        for key, value in found.items():
            parts = key.removeprefix(prefix).split(".")
            if parts[:4] == ["config_subentries", "profile", "step", "user"] and len(parts) == 6:
                kind = {"data": "label", "data_description": "help"}.get(parts[4])
                if kind:
                    texts[kind][parts[5]] = value
            elif parts[0] == "selector" and len(parts) == 4 and parts[2] == "options":
                texts["options"].setdefault(parts[1], {})[parts[3]] = value
    return texts


@websocket_command(
    {
        vol.Required("type"): WS_UPDATE_PROFILE,
        vol.Required(ATTR_PROFILE): str,
        vol.Required(ATTR_DATA): dict,
    }
)
@require_admin
@async_response
async def ws_update_profile(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Check changed profile settings by drawing once, then save them."""
    entry = _loaded_entry(hass)
    subentry = entry.subentries.get(msg[ATTR_PROFILE]) if entry else None
    if entry is None or subentry is None:
        connection.send_error(
            msg["id"], "not_loaded", async_get_exception_message(DOMAIN, "entry_not_loaded")
        )
        return
    try:
        changes = CARD_SCHEMA(msg[ATTR_DATA])
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    library = entry.runtime_data.library
    catalog = await hass.async_add_executor_job(library.catalog)
    data = clean_profile(
        {**normalized_profile(subentry.data, {name for name, _, _ in catalog}), **changes}
    )
    try:
        await hass.async_add_executor_job(library.get, options_from(data))
    except FortuneError as err:
        connection.send_error(
            msg["id"],
            err.key,
            async_get_exception_message(DOMAIN, err.key, err.placeholders),
        )
        return
    if data != dict(subentry.data):
        hass.config_entries.async_update_subentry(
            entry, subentry, title=data.get(CONF_NAME, subentry.title), data=data
        )
    connection.send_result(msg["id"], {"data": {**data, CONF_LISTS: lists_from(data)}})


def _unique_title(entry: FortuneConfigEntry, wanted: str) -> str:
    titles = {sub.title for sub in entry.subentries.values()}
    if wanted not in titles:
        return wanted
    number = 2
    while f"{wanted} {number}" in titles:
        number += 1
    return f"{wanted} {number}"


@websocket_command(
    {
        vol.Required("type"): WS_CREATE_PROFILE,
        vol.Optional(CONF_NAME, default="Fortune"): vol.All(str, vol.Strip, vol.Length(min=1)),
        vol.Optional("copy_from"): str,
    }
)
@require_admin
@async_response
async def ws_create_profile(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add a profile, empty or as a copy of another one."""
    entry = _loaded_entry(hass)
    if entry is None:
        connection.send_error(
            msg["id"], "not_loaded", async_get_exception_message(DOMAIN, "entry_not_loaded")
        )
        return
    source = entry.subentries.get(msg.get("copy_from", ""))
    title = _unique_title(entry, msg[CONF_NAME])
    data = {**(dict(source.data) if source else NEW_PROFILE), CONF_NAME: title}
    subentry = ConfigSubentry(
        data=MappingProxyType(data), subentry_type=SUBENTRY_PROFILE, title=title, unique_id=None
    )
    hass.config_entries.async_add_subentry(entry, subentry)
    connection.send_result(msg["id"], {"id": subentry.subentry_id, "title": title})


@websocket_command({vol.Required("type"): WS_DELETE_PROFILE, vol.Required(ATTR_PROFILE): str})
@require_admin
@async_response
async def ws_delete_profile(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Remove a profile with its device and entities."""
    entry = _loaded_entry(hass)
    if entry is None or msg[ATTR_PROFILE] not in entry.subentries:
        connection.send_error(
            msg["id"], "not_loaded", async_get_exception_message(DOMAIN, "entry_not_loaded")
        )
        return
    hass.config_entries.async_remove_subentry(entry, msg[ATTR_PROFILE])
    connection.send_result(msg["id"], {})
