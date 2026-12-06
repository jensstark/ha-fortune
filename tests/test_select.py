"""Tests of the list choice (standard / -a / -o) and the old switches' cleanup."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fortune.const import CONF_ALL, CONF_OFFENSIVE, DOMAIN
from custom_components.fortune.coordinator import lists_data, lists_from

LISTS = "select.star_trek_lists"
FORTUNE = "sensor.star_trek_fortune"


async def _select(hass: HomeAssistant, option: str) -> None:
    await hass.services.async_call(
        "select", "select_option", {"entity_id": LISTS, "option": option}, blocking=True
    )
    await hass.async_block_till_done()


async def test_lists_select(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Only one of -a and -o can be chosen; the choice is saved in the profile."""
    entry = init_integration
    state = hass.states.get(LISTS)
    assert state.state == "standard"
    assert state.attributes["options"] == ["standard", "all", "offensive"]
    assert er.async_get(hass).async_get(LISTS).entity_category == "config"

    # with -o the profile's source "startrek" is looked up in off/ and does not exist
    await _select(hass, "offensive")
    data = entry.subentries["profile1"].data
    assert (data[CONF_ALL], data[CONF_OFFENSIVE]) == (False, True)
    assert hass.states.get(LISTS).state == "offensive"
    assert hass.states.get(FORTUNE).state == "unavailable"

    # choosing -a clears -o
    await _select(hass, "all")
    data = entry.subentries["profile1"].data
    assert (data[CONF_ALL], data[CONF_OFFENSIVE]) == (True, False)
    assert hass.states.get(LISTS).state == "all"
    assert hass.states.get(FORTUNE).state != "unavailable"

    # choosing the current option again changes nothing
    await _select(hass, "all")
    await _select(hass, "standard")
    data = entry.subentries["profile1"].data
    assert (data[CONF_ALL], data[CONF_OFFENSIVE]) == (False, False)


def test_lists_helpers() -> None:
    """-a wins over -o in old profiles that have both set."""
    assert lists_from({CONF_ALL: True, CONF_OFFENSIVE: True}) == "all"
    assert lists_from({CONF_OFFENSIVE: True}) == "offensive"
    assert lists_from({}) == "standard"
    assert lists_from({"lists": "offensive", CONF_ALL: True}) == "offensive"
    assert lists_data("offensive") == {CONF_ALL: False, CONF_OFFENSIVE: True}
    assert lists_data("standard") == {CONF_ALL: False, CONF_OFFENSIVE: False}


async def test_old_switches_removed(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The -a / -o switches of version 1.1 disappear on setup."""
    mock_config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for key in (CONF_ALL, CONF_OFFENSIVE):
        registry.async_get_or_create(
            "switch",
            DOMAIN,
            f"profile1_{key}",
            config_entry=mock_config_entry,
            suggested_object_id=f"old_{key}",
        )
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get("switch.old_all") is None
    assert registry.async_get("switch.old_offensive") is None
    assert registry.async_get(LISTS) is not None
