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


def _form(profile_data: dict[str, Any], **changes: Any) -> dict[str, Any]:
    """Stored profile data as the first page sends it."""
    data = {
        k: v
        for k, v in profile_data.items()
        if k not in (CONF_ALL, CONF_OFFENSIVE, CONF_SOURCES, "percentages")
    }
    return {
        **data,
        "lists": "standard",
        "quick": "manual",
        CONF_DATABASES: [],
        "offensive_databases": [],
        "set_percentages": False,
        **changes,
    }


def _defaults(result: Any) -> dict[str, Any]:
    out = {}
    for key in result["data_schema"].schema:
        if callable(getattr(key, "default", None)):
            out[str(key)] = key.default()
        elif key.description and "suggested_value" in key.description:
            out[str(key)] = key.description["suggested_value"]
    return out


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
    """Add a profile: two lists, quick selection, percentages on page two."""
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

    # quick selection works like a button: the form comes back filled
    flow = result["flow_id"]
    result = await hass.config_entries.subentries.async_configure(
        flow, _form(profile_data, quick="all")
    )
    assert result["step_id"] == "user"
    defaults = _defaults(result)
    assert len(defaults[CONF_DATABASES]) == 45 and len(defaults["offensive_databases"]) == 26
    assert defaults["quick"] == "manual"
    result = await hass.config_entries.subentries.async_configure(
        flow, _form(profile_data, quick="none", **{CONF_DATABASES: ["zippy"]})
    )
    assert _defaults(result)[CONF_DATABASES] == []
    result = await hass.config_entries.subentries.async_configure(
        flow, _form(profile_data, quick="all_standard")
    )
    assert len(_defaults(result)[CONF_DATABASES]) == 45
    assert _defaults(result)["offensive_databases"] == []
    result = await hass.config_entries.subentries.async_configure(
        flow, _form(profile_data, quick="all_offensive")
    )
    assert _defaults(result)[CONF_DATABASES] == []
    assert len(_defaults(result)["offensive_databases"]) == 26

    # a length error stays on the first page
    result = await hass.config_entries.subentries.async_configure(
        flow,
        _form(profile_data, **{CONF_LENGTH_FILTER: "short", CONF_LENGTH: 1}),
    )
    assert result["errors"] == {CONF_LENGTH: "no_matching_fortunes"}

    # page two: one percentage per database, the rest shares the remainder
    result = await hass.config_entries.subentries.async_configure(
        flow,
        _form(
            profile_data,
            name="Pratchett",
            set_percentages=True,
            lists="all",
            **{CONF_DATABASES: ["pratchett", "zippy"], "offensive_databases": ["off/art"]},
        ),
    )
    assert result["step_id"] == "percentages"
    assert set(_defaults(result)) >= {"pratchett", "zippy", "off/art", CONF_SOURCES}
    result = await hass.config_entries.subentries.async_configure(
        flow, {"pratchett": 70, "zippy": 40}
    )
    assert result["errors"] == {"base": "percent_over"}
    result = await hass.config_entries.subentries.async_configure(
        flow, {"pratchett": 70, CONF_SOURCES: "nope"}
    )
    assert result["errors"] == {"base": "unknown_source"}
    result = await hass.config_entries.subentries.async_configure(
        flow, {"pratchett": 70, CONF_SOURCES: ""}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    data = result["data"]
    assert data[CONF_DATABASES] == ["pratchett", "zippy", "off/art"]
    assert data["percentages"] == {"pratchett": 70.0}
    assert (data[CONF_ALL], data[CONF_OFFENSIVE]) == (True, False)
    assert not {"quick", "set_percentages", "offensive_databases"} & data.keys()
    await hass.async_block_till_done()
    assert len(mock_config_entry.subentries) == 2


@pytest.mark.parametrize(
    ("error", "key"),
    [("no_databases", "no_databases"), ("os", "read_error")],
)
async def test_add_profile_library_errors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    profile_data: dict[str, Any],
    error: str,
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
    assert result["errors"] == {"base": key}


async def test_reconfigure_profile(
    hass: HomeAssistant, init_integration: MockConfigEntry, profile_data: dict[str, Any]
) -> None:
    """Old free sources become selections and percentages; changes are saved."""
    entry = init_integration
    hass.config_entries.async_update_subentry(
        entry,
        entry.subentries["profile1"],
        data={
            **profile_data,
            CONF_SOURCES: "60% startrek all",
            CONF_DATABASES: ["zippy", "vanished", "off/art"],
        },
    )
    await hass.async_block_till_done()
    result = await entry.start_subentry_reconfigure_flow(hass, "profile1")
    assert result["type"] is FlowResultType.FORM
    defaults = _defaults(result)
    assert defaults[CONF_DATABASES] == ["startrek", "zippy"]  # unknown names dropped
    assert defaults["offensive_databases"] == ["off/art"]
    assert defaults["set_percentages"] is True
    assert defaults["lists"] == "standard"
    flow = result["flow_id"]
    result = await hass.config_entries.subentries.async_configure(
        flow,
        _form(
            profile_data,
            set_percentages=True,
            **{CONF_DATABASES: ["startrek", "zippy"], "offensive_databases": ["off/art"]},
        ),
    )
    assert result["step_id"] == "percentages"
    defaults = _defaults(result)
    assert defaults["startrek"] == 60.0 and defaults[CONF_SOURCES] == "all"
    result = await hass.config_entries.subentries.async_configure(
        flow, {"startrek": 60, CONF_SOURCES: "all"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    data = entry.subentries["profile1"].data
    assert data[CONF_SOURCES] == "all"
    assert data["percentages"] == {"startrek": 60.0}

    # without percentages, sources and percentages are cleared
    result = await entry.start_subentry_reconfigure_flow(hass, "profile1")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        _form(profile_data, name="Zippy", lists="offensive", **{CONF_DATABASES: ["zippy"]}),
    )
    assert result["type"] is FlowResultType.ABORT
    await hass.async_block_till_done()
    subentry: ConfigSubentry = entry.subentries["profile1"]
    assert subentry.title == "Zippy"
    assert subentry.data[CONF_SOURCES] == ""
    assert subentry.data["percentages"] == {}
    assert (subentry.data[CONF_ALL], subentry.data[CONF_OFFENSIVE]) == (False, True)
