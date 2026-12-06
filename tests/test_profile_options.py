"""Tests of "No repeats", "Daily draw time" and the switch "At most 255 characters"."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fortune.const import (
    CONF_DRAW_TIME,
    CONF_NO_REPEAT,
    CONF_SOURCES,
)
from custom_components.fortune.coordinator import draw_time_from
from custom_components.fortune.engine import Fortune

FIT = "switch.star_trek_at_most_255_characters"


async def _set(
    hass: HomeAssistant, entry: MockConfigEntry, profile_data: dict[str, Any], **changes: Any
) -> None:
    hass.config_entries.async_update_subentry(
        entry, entry.subentries["profile1"], data={**profile_data, **changes}
    )
    await hass.async_block_till_done()


async def test_no_repeats(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """The last N fortunes are not drawn again."""
    entry = init_integration
    await _set(hass, entry, profile_data, **{CONF_SOURCES: "zippy", CONF_NO_REPEAT: 100})
    coordinator = entry.runtime_data.coordinators["profile1"]
    assert coordinator.no_repeat == 100
    seen = [(coordinator.data.path, coordinator.data.index)]
    for _ in range(60):
        await coordinator.async_refresh()
        seen.append((coordinator.data.path, coordinator.data.index))
    assert len(set(seen)) == len(seen)


async def test_repeat_when_unavoidable(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """With a single possible fortune it is repeated instead of failing."""
    coordinator = init_integration.runtime_data.coordinators["profile1"]
    only = Fortune("Only one.\n", "x", "/x", 0, 10, False)
    with patch.object(coordinator.library, "get", return_value=only) as get:
        await coordinator.async_refresh()
        await coordinator.async_refresh()
    assert coordinator.data is only
    assert get.call_count > 2  # it tried to avoid the repeat


async def test_no_repeats_off(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """0 turns the memory off: one draw per refresh."""
    entry = init_integration
    await _set(hass, entry, profile_data, **{CONF_NO_REPEAT: 0})
    coordinator = entry.runtime_data.coordinators["profile1"]
    with patch.object(coordinator.library, "get", wraps=coordinator.library.get) as get:
        await coordinator.async_refresh()
    assert get.call_count == 1
    assert not coordinator.recent


async def test_draw_time(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """A daily draw time draws a new fortune at that time."""
    entry = init_integration
    await _set(hass, entry, profile_data, **{CONF_DRAW_TIME: "07:00:00"})
    coordinator = entry.runtime_data.coordinators["profile1"]
    with patch.object(coordinator, "async_refresh", AsyncMock()) as refresh:
        tomorrow = dt_util.now() + timedelta(days=1)
        async_fire_time_changed(hass, tomorrow.replace(hour=6, minute=59, second=0, microsecond=0))
        await hass.async_block_till_done(wait_background_tasks=True)
        assert refresh.call_count == 0
        async_fire_time_changed(hass, tomorrow.replace(hour=7, minute=0, second=0, microsecond=0))
        await hass.async_block_till_done(wait_background_tasks=True)
        assert refresh.call_count == 1


def test_draw_time_from() -> None:
    """Empty means no daily draw."""
    assert draw_time_from({}) is None
    assert draw_time_from({CONF_DRAW_TIME: ""}) is None
    at = draw_time_from({CONF_DRAW_TIME: "07:30:00"})
    assert at is not None and (at.hour, at.minute) == (7, 30)
    assert isinstance(dt_util.now(), datetime)


async def test_fit_state_switch_removed(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The switch "At most 255 characters" of 1.5.0 is removed; the setting stays."""
    mock_config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "switch",
        "fortune",
        "profile1_fit_state",
        config_entry=mock_config_entry,
        suggested_object_id="old_fit_state",
    )
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get("switch.old_fit_state") is None
    assert hass.states.get(FIT) is None


def test_split_and_build_sources() -> None:
    """Free sources become selections and percentages; the rest stays text."""
    from custom_components.fortune.coordinator import database_sources, split_sources

    known = {"startrek", "zippy", "off/art"}
    assert split_sources("90% startrek zippy 10% all x% off/art", known) == (
        ["startrek", "zippy", "off/art"],
        {"startrek": 90.0},
        "10% all x%",
    )
    assert split_sources("", known) == ([], {}, "")
    assert database_sources(
        {
            "sources": "10% all",
            "databases": ["startrek", "zippy"],
            "percentages": {"startrek": 62.5},
        }
    ) == ["10%", "all", "62.5%", "startrek", "zippy"]
