"""Fixtures for the Fortune tests."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fortune.const import (
    CONF_ALL,
    CONF_EQUAL,
    CONF_INTERVAL,
    CONF_LENGTH,
    CONF_LENGTH_FILTER,
    CONF_OFFENSIVE,
    CONF_SHOW_FILE,
    CONF_SOURCES,
    CONF_USER_DIR,
    DOMAIN,
    SUBENTRY_PROFILE,
)

PROFILE: dict[str, Any] = {
    "name": "Star Trek",
    CONF_SOURCES: "startrek",
    CONF_ALL: False,
    CONF_OFFENSIVE: False,
    CONF_EQUAL: False,
    CONF_LENGTH_FILTER: "any",
    CONF_LENGTH: 160,
    CONF_SHOW_FILE: True,
    CONF_INTERVAL: 0,
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations."""


@pytest.fixture(autouse=True)
def isolated_config_dir(hass: HomeAssistant, tmp_path: Path) -> None:
    """Each test gets its own configuration directory for user databases."""
    hass.config.config_dir = str(tmp_path)


@pytest.fixture
def mock_setup_entry() -> Generator[None]:
    """Skip the real setup in config flow tests."""
    with patch("custom_components.fortune.async_setup_entry", return_value=True):
        yield


@pytest.fixture
def profile_data() -> dict[str, Any]:
    """Data of one profile."""
    return dict(PROFILE)


@pytest.fixture
def mock_config_entry(profile_data: dict[str, Any]) -> MockConfigEntry:
    """A config entry with one profile."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Fortune",
        unique_id=DOMAIN,
        data={CONF_USER_DIR: "fortune"},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_PROFILE,
                title=profile_data["name"],
                data=profile_data,
                subentry_id="profile1",
                unique_id=None,
            )
        ],
    )


@pytest.fixture
async def init_integration(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the integration."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry
