"""The Fortune integration: fortune(6) for Home Assistant."""

from __future__ import annotations

import hashlib
from pathlib import Path

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.typing import ConfigType

from .const import (
    CARD_FILE,
    CARD_URL,
    CONF_ALL,
    CONF_FIT_STATE,
    CONF_OFFENSIVE,
    CONF_USER_DIR,
    DOMAIN,
    PLATFORMS,
    SUBENTRY_PROFILE,
)
from .coordinator import (
    FortuneConfigEntry,
    FortuneCoordinator,
    FortuneData,
    library_from_entry,
    user_dir_path,
)
from .engine import FortuneError
from .services import async_setup_services
from .websocket import async_setup_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions, the websocket commands and the profile card."""
    async_setup_services(hass)
    async_setup_websocket(hass)
    await _async_register_card(hass)
    return True


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the profile card and load it in the frontend."""
    if getattr(hass, "http", None) is None:
        return
    path = Path(__file__).parent / CARD_FILE
    # The query string changes with the file, so browsers fetch a new card
    # after every update instead of keeping a cached one.
    content = await hass.async_add_executor_job(path.read_bytes)
    tag = hashlib.sha256(content).hexdigest()[:12]
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(path), False)])
    if DATA_EXTRA_MODULE_URL in hass.data:
        add_extra_js_url(hass, f"{CARD_URL}?v={tag}")


async def async_setup_entry(hass: HomeAssistant, entry: FortuneConfigEntry) -> bool:
    """Load the databases and set up one coordinator per profile."""
    try:
        library = await hass.async_add_executor_job(library_from_entry, hass, entry)
    except (FortuneError, OSError) as err:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="setup_failed",
            translation_placeholders={"error": str(err)},
        ) from err

    data = FortuneData(library=library, user_dir=user_dir_path(hass, entry.data.get(CONF_USER_DIR)))
    for subentry in entry.subentries.values():
        if subentry.subentry_type != SUBENTRY_PROFILE:
            continue
        coordinator = FortuneCoordinator(hass, entry, subentry, library)
        # A broken profile must not block the others: it shows up unavailable
        # with a repair issue instead of failing the whole entry.
        await coordinator.async_refresh()
        if unsub := coordinator.async_schedule_draw_time():
            entry.async_on_unload(unsub)
        data.coordinators[subentry.subentry_id] = coordinator
    entry.runtime_data = data

    _remove_stale_devices(hass, entry)
    _remove_old_switches(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


def _remove_stale_devices(hass: HomeAssistant, entry: FortuneConfigEntry) -> None:
    """Remove devices of profiles that no longer exist."""
    registry = dr.async_get(hass)
    valid = {entry.entry_id, *entry.subentries}
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if not any(i[0] == DOMAIN and i[1] in valid for i in device.identifiers):
            registry.async_update_device(device.id, remove_config_entry_id=entry.entry_id)


def _remove_old_switches(hass: HomeAssistant, entry: FortuneConfigEntry) -> None:
    """Remove switches of older versions.

    The -a / -o switches of 1.1 became the list select; the switch "At most 255
    characters" of 1.5.0 is a profile setting only.
    """
    registry = er.async_get(hass)
    keys = (CONF_ALL, CONF_OFFENSIVE, CONF_FIT_STATE)
    old = {f"{sub}_{key}" for sub in entry.subentries for key in keys}
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.domain == "switch" and entity.unique_id in old:
            registry.async_remove(entity.entity_id)


async def _async_update_listener(hass: HomeAssistant, entry: FortuneConfigEntry) -> None:
    """Reload when profiles are added, changed or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FortuneConfigEntry) -> bool:
    """Unload a config entry."""
    for coordinator in entry.runtime_data.coordinators.values():
        ir.async_delete_issue(hass, DOMAIN, coordinator.issue_id)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: FortuneConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow removing a profile device only once its profile is gone."""
    valid = {entry.entry_id, *entry.subentries}
    return not any(i[0] == DOMAIN and i[1] in valid for i in device.identifiers)
