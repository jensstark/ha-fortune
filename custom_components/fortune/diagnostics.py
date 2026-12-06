"""Diagnostics for the Fortune integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import FortuneConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: FortuneConfigEntry
) -> dict[str, Any]:
    """Return diagnostics: library layout and profile state (no fortune texts)."""
    data = entry.runtime_data
    library = data.library
    return {
        "user_dir": data.user_dir,
        "roots": library.roots,
        "stats": await hass.async_add_executor_job(library.stats),
        "databases": await hass.async_add_executor_job(library.all_names),
        "profiles": {
            subentry_id: {
                "title": c.subentry.title,
                "options": dict(c.subentry.data),
                "last_update_success": c.last_update_success,
                "last_exception": repr(c.last_exception) if c.last_exception else None,
                "current_file": c.data.file if c.data else None,
            }
            for subentry_id, c in data.coordinators.items()
        },
    }
