"""Tests of "At most 255 characters" (fortunes that fit into the sensor state)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fortune.const import (
    CONF_FIT_STATE,
    CONF_LENGTH,
    CONF_LENGTH_FILTER,
    CONF_SOURCES,
)
from custom_components.fortune.coordinator import options_from

FORTUNE = "sensor.star_trek_fortune"


def test_options() -> None:
    """The option is -s with -n capped at 255; a smaller -n stays."""
    opts = options_from({CONF_FIT_STATE: True, CONF_LENGTH_FILTER: "any", CONF_LENGTH: 160})
    assert (opts.short_only, opts.long_only, opts.length) == (True, False, 160)
    opts = options_from({CONF_FIT_STATE: True, CONF_LENGTH: 1000})
    assert (opts.short_only, opts.length) == (True, 255)
    opts = options_from({CONF_FIT_STATE: True, CONF_LENGTH_FILTER: "long", CONF_LENGTH: 160})
    assert (opts.short_only, opts.long_only, opts.length) == (True, True, 160)
    opts = options_from({CONF_LENGTH: 1000})
    assert (opts.short_only, opts.length) == (False, 1000)


async def test_fortunes_fit(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """With the option every drawn fortune is shown uncut."""
    entry = init_integration
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["profile1"],
        data={**profile_data, CONF_SOURCES: "", CONF_FIT_STATE: True, CONF_LENGTH: 100000},
    )
    await hass.async_block_till_done()
    coordinator = entry.runtime_data.coordinators["profile1"]
    for _ in range(30):
        await coordinator.async_refresh()
        state = hass.states.get(FORTUNE)
        assert state.attributes["truncated"] is False
        assert not state.state.endswith("…")
        assert len(state.attributes["text"]) <= 255
