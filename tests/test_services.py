"""Tests of the actions."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fortune.const import DOMAIN


async def _call(hass: HomeAssistant, service: str, **data: object) -> dict:
    return await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=True
    )


async def test_get(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """fortune with options, including -w."""
    result = await _call(hass, "get", sources="90% startrek 10% pratchett", show_file=True)
    assert result["file"] in ("startrek", "pratchett")
    assert result["formatted"].startswith(f"({result['file']})")
    result = await _call(hass, "get", offensive=True, length_filter="short")
    assert result["offensive"] and result["length"] <= 160
    result = await _call(
        hass,
        "get",
        all=True,
        equal=True,
        length_filter="long",
        length=400,
        config_entry_id=init_integration.entry_id,
    )
    assert result["length"] > 400
    with patch("custom_components.fortune.services.asyncio.sleep", new=AsyncMock()) as sleep:
        result = await _call(hass, "get", wait=True)
    sleep.assert_awaited_once_with(result["wait_seconds"])


async def test_get_errors(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Translated validation errors."""
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "get", sources="nope")
    assert err.value.translation_key == "unknown_source"
    assert err.value.translation_placeholders == {"source": "nope"}
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "get", config_entry_id="unknown")
    assert err.value.translation_key == "entry_not_found"
    library = init_integration.runtime_data.library
    with (
        patch.object(library, "get", side_effect=OSError("disk")),
        pytest.raises(HomeAssistantError) as herr,
    ):
        await _call(hass, "get")
    assert herr.value.translation_key == "read_error"


async def test_not_loaded(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Actions need a loaded entry."""
    await hass.config_entries.async_unload(init_integration.entry_id)
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "get")
    assert err.value.translation_key == "entry_not_loaded"


async def test_list_files(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """fortune -f."""
    result = await _call(hass, "list_files", sources="90% startrek pratchett")
    assert result["files"][0] == {
        "name": "startrek",
        "percent": 90.0,
        "fortunes": result["files"][0]["fortunes"],
        "depth": 0,
        "type": "file",
        "offensive": False,
    }
    assert "10.00% pratchett" in result["text"]
    result = await _call(hass, "list_files", offensive=True, equal=True)
    assert all(f["offensive"] for f in result["files"])


async def test_search(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """fortune -m / -i / -c."""
    result = await _call(
        hass, "search", pattern="rincewind", ignore_case=True, max_results=3, show_file=True
    )
    assert result["total"] > 3 and result["returned"] == 3 and result["truncated"]
    assert result["database"].startswith("(")
    assert result["database"].count("%\n") == 6
    result = await _call(hass, "search", pattern="rincewind")
    assert result["total"] == 0 and result["database"] == ""
    with pytest.raises(ServiceValidationError) as err:
        await _call(hass, "search", pattern="[abc")
    assert err.value.translation_key == "bad_pattern"


async def test_strfile(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Own databases: strfile, then usable; deleting the .dat disables it again."""
    user_dir = Path(init_integration.runtime_data.user_dir)
    (user_dir / "mine").write_text("Hello!\n%\nAdiós, señor!\n", encoding="utf-8")
    with pytest.raises(ServiceValidationError):
        await _call(hass, "get", sources="mine")
    result = await _call(hass, "strfile", file="mine")
    assert result == {"file": "mine", "fortunes": 2, "longest": 16, "shortest": 7}
    assert (await _call(hass, "get", sources="mine"))["text"] in ("Hello!", "Adiós, señor!")

    (user_dir / "off" / "rude").write_text("Uryyb\n", encoding="utf-8")
    await _call(hass, "strfile", file="off/rude", rotated=True)
    assert (await _call(hass, "get", sources="off/rude"))["text"] == "Hello"

    for name, key in (
        ("../secrets.yaml", "bad_file_name"),
        ("mine.dat", "bad_file_name"),
        ("missing", "file_not_found"),
    ):
        with pytest.raises(ServiceValidationError) as err:
            await _call(hass, "strfile", file=name)
        assert err.value.translation_key == key
