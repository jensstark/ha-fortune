"""Actions of the Fortune integration."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from functools import partial
import os
from typing import Any, cast

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util.json import JsonValueType
import voluptuous as vol

from .const import (
    ATTR_CONFIG_ENTRY_ID,
    ATTR_FILE,
    ATTR_IGNORE_CASE,
    ATTR_MAX_RESULTS,
    ATTR_PATTERN,
    ATTR_ROTATED,
    ATTR_WAIT,
    CONF_ALL,
    CONF_EQUAL,
    CONF_LENGTH,
    CONF_LENGTH_FILTER,
    CONF_OFFENSIVE,
    CONF_SHOW_FILE,
    CONF_SOURCES,
    DEFAULT_LENGTH,
    DEFAULT_MAX_RESULTS,
    DOMAIN,
    LENGTH_ANY,
    LENGTH_FILTERS,
    SERVICE_GET,
    SERVICE_LIST_FILES,
    SERVICE_SEARCH,
    SERVICE_STRFILE,
)
from .coordinator import FortuneConfigEntry, FortuneData, options_from
from .engine import FortuneError, FortuneLibrary, strfile

SELECTION_SCHEMA: dict[vol.Marker, Any] = {
    vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
    vol.Optional(CONF_SOURCES, default=""): cv.string,
    vol.Optional(CONF_ALL, default=False): cv.boolean,
    vol.Optional(CONF_OFFENSIVE, default=False): cv.boolean,
    vol.Optional(CONF_LENGTH_FILTER, default=LENGTH_ANY): vol.In(LENGTH_FILTERS),
    vol.Optional(CONF_LENGTH, default=DEFAULT_LENGTH): vol.All(
        vol.Coerce(int), vol.Range(min=1, max=100000)
    ),
}

GET_SCHEMA = vol.Schema(
    {
        **SELECTION_SCHEMA,
        vol.Optional(CONF_EQUAL, default=False): cv.boolean,
        vol.Optional(CONF_SHOW_FILE, default=False): cv.boolean,
        vol.Optional(ATTR_WAIT, default=False): cv.boolean,
    }
)
LIST_FILES_SCHEMA = vol.Schema(
    {**SELECTION_SCHEMA, vol.Optional(CONF_EQUAL, default=False): cv.boolean}
)
SEARCH_SCHEMA = vol.Schema(
    {
        **SELECTION_SCHEMA,
        vol.Required(ATTR_PATTERN): cv.string,
        vol.Optional(ATTR_IGNORE_CASE, default=False): cv.boolean,
        vol.Optional(CONF_SHOW_FILE, default=False): cv.boolean,
        vol.Optional(ATTR_MAX_RESULTS, default=DEFAULT_MAX_RESULTS): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=1000)
        ),
    }
)
STRFILE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_FILE): cv.string,
        vol.Optional(ATTR_ROTATED, default=False): cv.boolean,
    }
)


def _get_data(hass: HomeAssistant, call: ServiceCall) -> FortuneData:
    """Return the runtime data of the (given or only) loaded entry."""
    entry_id: str | None = call.data.get(ATTR_CONFIG_ENTRY_ID)
    entries: list[FortuneConfigEntry] = hass.config_entries.async_entries(DOMAIN)
    if entry_id is not None:
        entries = [e for e in entries if e.entry_id == entry_id]
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="entry_not_found",
                translation_placeholders={"entry_id": entry_id},
            )
    loaded = [e for e in entries if e.state is ConfigEntryState.LOADED]
    if not loaded:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="entry_not_loaded")
    return loaded[0].runtime_data


def _validation_error(err: FortuneError) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key=err.key,
        translation_placeholders=err.placeholders,
    )


async def _run[**P, R](
    hass: HomeAssistant, func: Callable[P, R], *args: P.args, **kwargs: P.kwargs
) -> R:
    """Run a library call in the executor, translating its errors."""
    try:
        return await hass.async_add_executor_job(partial(func, *args, **kwargs))
    except FortuneError as err:
        raise _validation_error(err) from err
    except OSError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="read_error",
            translation_placeholders={"error": str(err)},
        ) from err


async def _async_get(call: ServiceCall) -> ServiceResponse:
    """Handle fortune [-a] [-o] [-c] [-e] [-s|-l] [-n length] [-w] [[n%] file/dir/all]."""
    library = _get_data(call.hass, call).library
    fortune = await _run(call.hass, library.get, options_from(call.data))
    if call.data[ATTR_WAIT]:
        await asyncio.sleep(fortune.wait_seconds)
    result: dict[str, Any] = fortune.as_dict(call.data[CONF_SHOW_FILE])
    result.pop("index")
    return result


async def _async_list_files(call: ServiceCall) -> ServiceResponse:
    """Handle fortune -f."""
    library = _get_data(call.hass, call).library
    files = await _run(call.hass, library.list_files, options_from(call.data))
    return {
        "files": cast(list[JsonValueType], files),
        "text": FortuneLibrary.format_file_list(files),
    }


async def _async_search(call: ServiceCall) -> ServiceResponse:
    """Handle fortune -m pattern [-i]."""
    library = _get_data(call.hass, call).library
    options = options_from(call.data)
    options.ignore_case = call.data[ATTR_IGNORE_CASE]
    hits, total = await _run(
        call.hass,
        library.search,
        call.data[ATTR_PATTERN],
        options,
        call.data[ATTR_MAX_RESULTS],
    )
    show_file = call.data[CONF_SHOW_FILE]
    # Like stdout (+ stderr with -c) of fortune -m: a valid fortune database.
    database = "".join((f"({h.file})\n%\n" if show_file else "") + h.text + "%\n" for h in hits)
    return {
        "total": total,
        "returned": len(hits),
        "truncated": total > len(hits),
        "matches": [{"file": h.file, "text": h.text.rstrip("\n")} for h in hits],
        "database": database,
    }


def _do_strfile(data: FortuneData, name: str, rotated: bool) -> dict[str, Any]:
    root = os.path.realpath(data.user_dir)
    path = os.path.realpath(os.path.join(root, name))
    if not path.startswith(root + os.sep) or name.endswith(".dat"):
        raise FortuneError("bad_file_name", file=name)
    if not os.path.isfile(path):
        raise FortuneError("file_not_found", file=name)
    result = strfile(path, rotated=rotated)
    data.library.reload()
    return {
        "file": os.path.relpath(path, root),
        "fortunes": result["numstr"],
        "longest": result["longlen"],
        "shortest": result["shortlen"],
    }


async def _async_strfile(call: ServiceCall) -> ServiceResponse:
    """Run strfile on a text file in the user's database folder."""
    data = _get_data(call.hass, call)
    result: dict[str, Any] = await _run(
        call.hass, _do_strfile, data, call.data[ATTR_FILE], call.data[ATTR_ROTATED]
    )
    return result


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET,
        _async_get,
        schema=GET_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LIST_FILES,
        _async_list_files,
        schema=LIST_FILES_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEARCH,
        _async_search,
        schema=SEARCH_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_STRFILE,
        _async_strfile,
        schema=STRFILE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
