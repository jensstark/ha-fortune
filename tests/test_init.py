"""Tests of setup, entities, repairs, devices and diagnostics."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.fortune.const import (
    CONF_INTERVAL,
    CONF_SOURCES,
    DOMAIN,
    SUBENTRY_PROFILE,
)
from custom_components.fortune.diagnostics import async_get_config_entry_diagnostics
from custom_components.fortune.engine import FortuneError

FORTUNE = "sensor.star_trek_fortune"
BUTTON = "button.star_trek_draw_new_fortune"


async def test_setup_and_unload(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Entities, attributes and unloading."""
    state = hass.states.get(FORTUNE)
    assert state is not None and state.state
    assert state.attributes["file"] == "startrek"
    assert state.attributes["formatted"].startswith("(startrek)\n%\n")
    assert len(state.state) <= 255
    assert hass.states.get("sensor.fortune_databases_databases").state == "71"
    assert hass.states.get("sensor.fortune_databases_fortunes").state == "22691"
    ent_reg = er.async_get(hass)
    assert ent_reg.async_get("sensor.star_trek_cookie_file").disabled_by is not None
    assert ent_reg.async_get("sensor.fortune_databases_offensive_fortunes").disabled_by

    assert await hass.config_entries.async_unload(init_integration.entry_id)
    assert init_integration.state is ConfigEntryState.NOT_LOADED


async def test_enabled_by_default_off_sensors(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The disabled-by-default sensors work when enabled."""
    mock_config_entry.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        "profile1_cookie_file",
        suggested_object_id="star_trek_cookie_file",
        config_entry=mock_config_entry,
        config_subentry_id="profile1",
        disabled_by=None,
    )
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.star_trek_cookie_file")
    assert state is not None and state.state == "startrek"
    assert state.attributes.get("text") is None


async def test_button_and_timer(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """The button draws a new fortune; the interval draws on its own."""
    profile_data[CONF_INTERVAL] = 5
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = mock_config_entry.runtime_data.coordinators["profile1"]
    with patch.object(coordinator.library, "get", wraps=coordinator.library.get) as get:
        await hass.services.async_call("button", "press", {"entity_id": BUTTON}, blocking=True)
        assert get.call_count == 1
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
        await hass.async_block_till_done(wait_background_tasks=True)
        assert get.call_count == 2


async def test_broken_profile_repair(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """A profile whose source vanished is unavailable and raises a repair issue."""
    profile_data[CONF_SOURCES] = "gone"
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get(FORTUNE).state == STATE_UNAVAILABLE
    issue_reg = ir.async_get(hass)
    assert issue_reg.async_get_issue(DOMAIN, "profile_invalid_profile1")
    assert hass.states.get(BUTTON).state != STATE_UNAVAILABLE
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call("button", "press", {"entity_id": BUTTON}, blocking=True)
    assert err.value.translation_key == "draw_failed"

    # fixing the profile clears the issue
    coordinator = mock_config_entry.runtime_data.coordinators["profile1"]
    hass.config_entries.async_update_subentry(
        mock_config_entry,
        mock_config_entry.subentries["profile1"],
        data={**profile_data, CONF_SOURCES: "startrek"},
    )
    await hass.async_block_till_done()
    assert hass.states.get(FORTUNE).state != STATE_UNAVAILABLE
    assert not issue_reg.async_get_issue(DOMAIN, "profile_invalid_profile1")
    assert coordinator is not mock_config_entry.runtime_data.coordinators["profile1"]


async def test_read_error_is_not_a_repair(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """I/O errors make the entity unavailable without a repair issue."""
    coordinator = init_integration.runtime_data.coordinators["profile1"]
    with patch.object(coordinator.library, "get", side_effect=OSError("disk")):
        await coordinator.async_refresh()
    assert not coordinator.last_update_success
    assert coordinator.last_exception.translation_key == "read_error"
    broken = FortuneError("bad_dat_file", file="x")
    with patch.object(coordinator.library, "get", side_effect=broken):
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(FORTUNE).state == STATE_UNAVAILABLE
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "profile_invalid_profile1")


@pytest.mark.parametrize("exc", [FortuneError("no_databases"), OSError("denied")])
async def test_setup_error(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, exc: Exception
) -> None:
    """Unusable databases fail the setup."""
    mock_config_entry.add_to_hass(hass)
    with patch("custom_components.fortune.library_from_entry", side_effect=exc):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR


async def test_devices_dynamic_and_stale(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """Profiles added later get devices; removed ones lose them."""
    entry = init_integration
    dev_reg = dr.async_get(hass)
    assert dev_reg.async_get_device({(DOMAIN, "profile1")})
    assert dev_reg.async_get_device({(DOMAIN, entry.entry_id)})

    from homeassistant.config_entries import ConfigSubentry

    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            data={**profile_data, CONF_SOURCES: "zippy"},
            subentry_type=SUBENTRY_PROFILE,
            title="Zippy",
            unique_id=None,
            subentry_id="profile2",
        ),
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.zippy_fortune").attributes["file"] == "zippy"

    # a leftover device without profile is cleaned up and may be removed
    stale = dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "ghost")}
    )
    from custom_components.fortune import async_remove_config_entry_device

    assert await async_remove_config_entry_device(hass, entry, stale)
    assert not await async_remove_config_entry_device(
        hass, entry, dev_reg.async_get_device({(DOMAIN, "profile2")})
    )
    hass.config_entries.async_remove_subentry(entry, "profile2")
    await hass.async_block_till_done()
    assert dev_reg.async_get_device({(DOMAIN, "profile2")}) is None
    assert dev_reg.async_get_device({(DOMAIN, "ghost")}) is None


async def test_other_subentry_types_are_ignored(
    hass: HomeAssistant, profile_data: dict[str, Any]
) -> None:
    """Unknown subentry types do not create coordinators."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DOMAIN,
        data={"user_dir": "fortune"},
        subentries_data=[
            ConfigSubentryData(
                subentry_type="other", title="x", data=profile_data, subentry_id="o", unique_id=None
            )
        ],
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.coordinators == {}


async def test_databases_from_profile(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """Selected databases are combined with the sources."""
    profile_data[CONF_SOURCES] = ""
    profile_data["databases"] = ["off/racism"]
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(FORTUNE).attributes["file"] == "off/racism"


async def test_diagnostics(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Diagnostics show layout and profile state."""
    diag = await async_get_config_entry_diagnostics(hass, init_integration)
    assert diag["stats"]["files"] == 71
    assert "off/racism" in diag["databases"]
    profile = diag["profiles"]["profile1"]
    assert profile["current_file"] == "startrek" and profile["last_exception"] is None


def test_shorten() -> None:
    """Long fortunes end at a word with an ellipsis; short ones become one line."""
    from custom_components.fortune.sensor import shorten

    assert shorten("Line one\n  line two\n") == "Line one line two"
    long = "word " * 80
    short = shorten(long)
    assert len(short) <= 255
    assert short.endswith("word…")
    assert shorten("x" * 300) == "x" * 254 + "…"


async def test_long_fortune_state(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """A fortune over 255 characters is shortened in the state and flagged."""
    from custom_components.fortune.engine import Fortune

    coordinator = next(iter(init_integration.runtime_data.coordinators.values()))
    text = "Tech support? " * 40
    coordinator.async_set_updated_data(Fortune(text, "x", "/x", 0, len(text), False))
    await hass.async_block_till_done()
    state = hass.states.get(FORTUNE)
    assert state.state.endswith("…") and len(state.state) <= 255
    assert state.attributes["text"] == text
    assert state.attributes["truncated"] is True


def test_translations_complete() -> None:
    """Every language has exactly the keys and placeholders of strings.json."""
    import json
    from pathlib import Path
    import re

    base = Path(__file__).parent.parent / "custom_components" / "fortune"
    placeholder = re.compile(r"\{[a-z_]+\}")

    def flat(obj: Any, prefix: str = "") -> dict[str, str]:
        if isinstance(obj, dict):
            out: dict[str, str] = {}
            for key, value in obj.items():
                out.update(flat(value, f"{prefix}/{key}"))
            return out
        return {prefix: obj}

    reference = flat(json.loads((base / "strings.json").read_text(encoding="utf-8")))
    languages = sorted(p.stem for p in (base / "translations").glob("*.json"))
    assert languages == ["de", "en", "es", "fr", "it"]
    for lang in languages:
        data = flat(json.loads((base / "translations" / f"{lang}.json").read_text("utf-8")))
        assert data.keys() == reference.keys(), lang
        for text in data.values():
            # hassfest rejects anything that looks like a [%key:...] reference
            assert not re.search(r"\[[^\]]*%\]", text), (lang, text)
        for key, text in reference.items():
            assert sorted(placeholder.findall(data[key])) == sorted(placeholder.findall(text)), (
                lang,
                key,
            )
