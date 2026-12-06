"""Tests for the websocket commands of the profile card."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.fortune.const import CARD_FILE, CARD_URL, DOMAIN


async def _ws(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> Any:
    assert await async_setup_component(hass, "websocket_api", {})
    return await hass_ws_client(hass)


async def test_profiles(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """The card gets the databases, the profile and the form texts."""
    client = await _ws(hass, hass_ws_client)
    await client.send_json_auto_id({"type": "fortune/profiles", "language": "de"})
    msg = await client.receive_json()
    assert msg["success"]
    result = msg["result"]
    names = {d["name"]: d for d in result["databases"]}
    assert names["startrek"]["offensive"] is False
    assert any(d["offensive"] for d in result["databases"])
    (profile,) = result["profiles"]
    assert profile["id"] == "profile1"
    # Known databases typed as free sources become selected databases.
    assert profile["data"]["databases"] == ["startrek"]
    assert profile["data"]["sources"] == ""
    assert profile["data"]["lists"] == "standard"
    assert result["texts"]["label"]["databases"] == "Datenbanken"
    assert result["texts"]["options"]["lists"]["all"] == "Alle Listen (-a)"


async def test_update_profile(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Changes are checked, saved and the profile is reloaded."""
    client = await _ws(hass, hass_ws_client)
    await client.send_json_auto_id(
        {
            "type": "fortune/update_profile",
            "profile_id": "profile1",
            "data": {
                "databases": ["startrek", "zippy"],
                "percentages": {"startrek": 80},
                "lists": "all",
                "draw_time": "07:30",
                "length": "200",
            },
        }
    )
    msg = await client.receive_json()
    assert msg["success"], msg
    await hass.async_block_till_done()
    data = init_integration.subentries["profile1"].data
    assert data["databases"] == ["startrek", "zippy"]
    assert data["percentages"] == {"startrek": 80.0}
    assert data["all"] is True
    assert data["offensive"] is False
    assert data["draw_time"] == "07:30"
    assert data["length"] == 200
    assert "lists" not in data
    assert msg["result"]["data"]["lists"] == "all"
    assert init_integration.subentries["profile1"].title == "Star Trek"

    # Saving the same again changes nothing.
    await client.send_json_auto_id(
        {"type": "fortune/update_profile", "profile_id": "profile1", "data": {}}
    )
    assert (await client.receive_json())["success"]

    # An empty draw time removes it.
    await client.send_json_auto_id(
        {"type": "fortune/update_profile", "profile_id": "profile1", "data": {"draw_time": ""}}
    )
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert "draw_time" not in init_integration.subentries["profile1"].data


async def test_update_profile_errors(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Invalid settings are refused and not saved."""
    client = await _ws(hass, hass_ws_client)
    before = dict(init_integration.subentries["profile1"].data)

    await client.send_json_auto_id(
        {
            "type": "fortune/update_profile",
            "profile_id": "profile1",
            "data": {
                "databases": ["startrek"],
                "percentages": {"startrek": 100},
                "sources": "zippy",
            },
        }
    )
    msg = await client.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "percent_no_room"

    await client.send_json_auto_id(
        {"type": "fortune/update_profile", "profile_id": "profile1", "data": {"length": 0}}
    )
    msg = await client.receive_json()
    assert msg["error"]["code"] == "invalid_format"

    await client.send_json_auto_id(
        {"type": "fortune/update_profile", "profile_id": "nope", "data": {}}
    )
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_loaded"
    assert dict(init_integration.subentries["profile1"].data) == before


async def test_not_loaded(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Without a loaded entry the card gets an error."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await _ws(hass, hass_ws_client)
    await client.send_json_auto_id({"type": "fortune/profiles"})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_loaded"


async def test_card_registered(hass: HomeAssistant) -> None:
    """The card file is served and added to the frontend."""
    assert await async_setup_component(hass, "http", {})
    hass.data.setdefault("frontend_extra_module_url", set())
    with patch("custom_components.fortune.add_extra_js_url") as add:
        assert await async_setup_component(hass, DOMAIN, {})
    add.assert_called_once()
    card = Path(__file__).parent.parent / "custom_components" / DOMAIN / CARD_FILE
    digest = hashlib.sha256(card.read_bytes()).hexdigest()[:12]
    assert add.call_args.args[1] == f"{CARD_URL}?v={digest}"


async def test_manage_profiles(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Profiles can be added, copied, renamed and removed from the card."""
    client = await _ws(hass, hass_ws_client)

    await client.send_json_auto_id({"type": "fortune/create_profile", "name": "Star Trek"})
    msg = await client.receive_json()
    assert msg["success"], msg
    new_id = msg["result"]["id"]
    assert msg["result"]["title"] == "Star Trek 2"
    await hass.async_block_till_done()
    new = init_integration.subentries[new_id]
    assert new.data["databases"] == []
    assert new.data["name"] == "Star Trek 2"

    await client.send_json_auto_id({"type": "fortune/create_profile", "name": "Star Trek"})
    msg = await client.receive_json()
    assert msg["result"]["title"] == "Star Trek 3"
    await hass.async_block_till_done()

    await client.send_json_auto_id(
        {"type": "fortune/create_profile", "name": "Kopie", "copy_from": "profile1"}
    )
    msg = await client.receive_json()
    await hass.async_block_till_done()
    copy = init_integration.subentries[msg["result"]["id"]]
    assert copy.data["sources"] == "startrek"
    assert copy.title == "Kopie"

    await client.send_json_auto_id(
        {"type": "fortune/update_profile", "profile_id": new_id, "data": {"name": " Morgen "}}
    )
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert init_integration.subentries[new_id].title == "Morgen"
    assert init_integration.subentries[new_id].data["name"] == "Morgen"

    await client.send_json_auto_id({"type": "fortune/delete_profile", "profile_id": new_id})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert new_id not in init_integration.subentries

    await client.send_json_auto_id({"type": "fortune/delete_profile", "profile_id": new_id})
    assert (await client.receive_json())["error"]["code"] == "not_loaded"


async def test_create_profile_not_loaded(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Without a loaded entry no profile can be added."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await _ws(hass, hass_ws_client)
    await client.send_json_auto_id({"type": "fortune/create_profile"})
    assert (await client.receive_json())["error"]["code"] == "not_loaded"
