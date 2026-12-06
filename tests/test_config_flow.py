"""Tests of the config flow and the profile subentry flow."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER, ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fortune.const import (
    CONF_ALL,
    CONF_DATABASES,
    CONF_LENGTH,
    CONF_LENGTH_FILTER,
    CONF_OFFENSIVE,
    CONF_SOURCES,
    CONF_USER_DIR,
    DOMAIN,
    SUBENTRY_PROFILE,
)


def _form(profile_data: dict[str, Any]) -> dict[str, Any]:
    """Stored profile data as the form sends it: one list choice instead of -a / -o."""
    data = {k: v for k, v in profile_data.items() if k not in (CONF_ALL, CONF_OFFENSIVE)}
    return {**data, "lists": "standard"}


def _database_options(result: Any, field: str = CONF_DATABASES) -> list[dict[str, str]]:
    for key, selector in result["data_schema"].schema.items():
        if key == field:
            return list(selector.config["options"])
    raise AssertionError(f"no {field} field")


@pytest.mark.usefixtures("mock_setup_entry")
async def test_user_flow(hass: HomeAssistant) -> None:
    """Set up with a default profile."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USER_DIR: " my-fortunes "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_USER_DIR: "my-fortunes"}
    entry = result["result"]
    assert entry.unique_id == DOMAIN
    (subentry,) = entry.subentries.values()
    assert subentry.subentry_type == SUBENTRY_PROFILE
    assert subentry.data[CONF_SOURCES] == ""


@pytest.mark.usefixtures("mock_setup_entry")
async def test_user_flow_error_and_recover(hass: HomeAssistant) -> None:
    """A folder that cannot be created shows an error, then recovers."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    with patch("custom_components.fortune.config_flow.create_library", side_effect=OSError):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USER_DIR: "/proc/nope"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_USER_DIR: "cannot_load"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USER_DIR: "fortune"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_single_instance(hass: HomeAssistant, mock_config_entry: MockConfigEntry) -> None:
    """Only one entry."""
    mock_config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT


@pytest.mark.usefixtures("mock_setup_entry")
async def test_reconfigure(hass: HomeAssistant, mock_config_entry: MockConfigEntry) -> None:
    """Change the folder."""
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    with patch("custom_components.fortune.config_flow.create_library", side_effect=OSError):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USER_DIR: "bad"}
        )
    assert result["errors"] == {CONF_USER_DIR: "cannot_load"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_USER_DIR: "other"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_USER_DIR] == "other"


@pytest.mark.parametrize("loaded", [True, False])
async def test_add_profile(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    profile_data: dict[str, Any],
    loaded: bool,
) -> None:
    """Add a profile; bad input shows the fortune error on the right field."""
    mock_config_entry.add_to_hass(hass)
    if loaded:
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_init(
        (mock_config_entry.entry_id, SUBENTRY_PROFILE), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    normal = _database_options(result)
    rude = _database_options(result, "offensive_databases")
    assert {"value": "zippy", "label": "zippy (546)"} in normal
    assert {"value": "off/racism", "label": "racism (4)"} in rude
    assert (len(normal), len(rude)) == (45, 26)

    bad = {**_form(profile_data), "name": "Pratchett", CONF_SOURCES: "nope"}
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], bad)
    assert result["errors"] == {CONF_SOURCES: "unknown_source"}
    assert result["description_placeholders"]["detail"] == "nope"

    bad = {**_form(profile_data), CONF_LENGTH_FILTER: "short", CONF_LENGTH: 1}
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], bad)
    assert result["errors"] == {CONF_LENGTH: "no_matching_fortunes"}

    good = {
        **_form(profile_data),
        "name": "Pratchett",
        "lists": "all",
        CONF_SOURCES: " 80%  pratchett ",
        CONF_DATABASES: ["zippy"],
        "offensive_databases": ["off/art"],
    }
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], good)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Pratchett"
    assert result["data"][CONF_SOURCES] == "80% pratchett"
    assert result["data"][CONF_DATABASES] == ["zippy", "off/art"]
    assert "offensive_databases" not in result["data"]
    assert (result["data"][CONF_ALL], result["data"][CONF_OFFENSIVE]) == (True, False)
    assert "lists" not in result["data"]
    await hass.async_block_till_done()
    assert len(mock_config_entry.subentries) == 2


@pytest.mark.parametrize(
    ("error", "field", "key"),
    [
        ("no_databases", "base", "no_databases"),
        ("os", "base", "read_error"),
    ],
)
async def test_add_profile_library_errors(
    *,
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    profile_data: dict[str, Any],
    error: str,
    field: str,
    key: str,
) -> None:
    """Library problems are reported as base errors."""
    from custom_components.fortune.engine import FortuneError

    mock_config_entry.add_to_hass(hass)
    exc = OSError("disk") if error == "os" else FortuneError(error)
    with patch("custom_components.fortune.config_flow.create_library", side_effect=exc):
        result = await hass.config_entries.subentries.async_init(
            (mock_config_entry.entry_id, SUBENTRY_PROFILE), context={"source": SOURCE_USER}
        )
        assert _database_options(result) == []
        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], _form(profile_data)
        )
    assert result["errors"] == {field: key}


async def test_reconfigure_profile(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """Change a profile."""
    entry = init_integration
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["profile1"],
        data={**profile_data, CONF_DATABASES: ["zippy", "vanished", "off/art"]},
    )
    await hass.async_block_till_done()
    result = await entry.start_subentry_reconfigure_flow(hass, "profile1")
    assert result["type"] is FlowResultType.FORM
    defaults = {
        str(k): k.default()
        for k in result["data_schema"].schema
        if callable(getattr(k, "default", None))
    }
    assert defaults[CONF_DATABASES] == ["zippy"]  # unknown names are dropped from the form
    assert defaults["offensive_databases"] == ["off/art"]  # stored off/ names, second list
    assert defaults["lists"] == "standard"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {**_form(profile_data), CONF_SOURCES: "50% x"}
    )
    assert result["errors"] == {CONF_SOURCES: "unknown_source"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            **_form(profile_data),
            "name": "Zippy",
            CONF_SOURCES: "zippy",
            CONF_DATABASES: [],
            "lists": "offensive",
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    subentry: ConfigSubentry = entry.subentries["profile1"]
    assert subentry.title == "Zippy"
    assert subentry.data[CONF_SOURCES] == "zippy"
    assert (subentry.data[CONF_ALL], subentry.data[CONF_OFFENSIVE]) == (False, True)
