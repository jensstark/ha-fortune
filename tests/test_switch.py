"""Tests of the -a / -o switches."""

from __future__ import annotations

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fortune.const import CONF_ALL, CONF_OFFENSIVE

OFFENSIVE = "switch.star_trek_offensive_only_o"
ALL = "switch.star_trek_all_lists_a"
FORTUNE = "sensor.star_trek_fortune"


async def test_switches(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Turning -o on saves the profile and draws offensive fortunes."""
    entry = init_integration
    assert hass.states.get(OFFENSIVE).state == STATE_OFF
    assert hass.states.get(ALL).state == STATE_OFF
    assert er.async_get(hass).async_get(OFFENSIVE).entity_category == "config"

    # with -o the profile's source "startrek" is looked up in off/ and does not exist
    await hass.services.async_call("switch", "turn_on", {"entity_id": OFFENSIVE}, blocking=True)
    await hass.async_block_till_done()
    assert entry.subentries["profile1"].data[CONF_OFFENSIVE] is True
    assert hass.states.get(OFFENSIVE).state == STATE_ON
    assert hass.states.get(FORTUNE).state == "unavailable"

    # turning it on again changes nothing
    await hass.services.async_call("switch", "turn_on", {"entity_id": OFFENSIVE}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": OFFENSIVE}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(FORTUNE).state != "unavailable"

    await hass.services.async_call("switch", "turn_on", {"entity_id": ALL}, blocking=True)
    await hass.async_block_till_done()
    assert entry.subentries["profile1"].data[CONF_ALL] is True
    assert hass.states.get(ALL).state == STATE_ON
