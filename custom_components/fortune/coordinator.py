"""Data model and coordinator for the Fortune integration."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
import logging
import os
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    BUNDLED_DIR,
    CONF_ALL,
    CONF_DATABASES,
    CONF_DRAW_TIME,
    CONF_EQUAL,
    CONF_FIT_STATE,
    CONF_INTERVAL,
    CONF_LENGTH,
    CONF_LENGTH_FILTER,
    CONF_LISTS,
    CONF_NO_REPEAT,
    CONF_OFFENSIVE,
    CONF_OFFENSIVE_DATABASES,
    CONF_PERCENTAGES,
    CONF_QUICK,
    CONF_SET_PERCENTAGES,
    CONF_SOURCES,
    CONF_USER_DIR,
    DEFAULT_LENGTH,
    DEFAULT_NO_REPEAT,
    DEFAULT_USER_DIR,
    DOMAIN,
    LENGTH_LONG,
    LENGTH_SHORT,
    LISTS_ALL,
    LISTS_OFFENSIVE,
    LISTS_STANDARD,
    MAX_STATE_LENGTH,
    REPEAT_TRIES,
)
from .engine import OFFENSIVE_DIR, Fortune, FortuneError, FortuneLibrary, Options

_LOGGER = logging.getLogger(__name__)

# Problems the user has to fix in the profile; anything else is an I/O hiccup.
CONFIG_ERRORS = frozenset(
    {
        "unknown_source",
        "bad_percent",
        "percent_over",
        "percent_under",
        "percent_no_room",
        "no_matching_fortunes",
        "short_and_long",
        "bad_length",
    }
)


@dataclass
class FortuneData:
    """Runtime data of the config entry."""

    library: FortuneLibrary
    user_dir: str
    coordinators: dict[str, FortuneCoordinator] = field(default_factory=dict)


type FortuneConfigEntry = ConfigEntry[FortuneData]


def lists_from(data: Mapping[str, Any]) -> str:
    """Which lists a profile draws from; -a wins over -o, as in fortune-mod."""
    if CONF_LISTS in data:
        return str(data[CONF_LISTS])
    if data.get(CONF_ALL):
        return LISTS_ALL
    if data.get(CONF_OFFENSIVE):
        return LISTS_OFFENSIVE
    return LISTS_STANDARD


def lists_data(choice: str) -> dict[str, bool]:
    """Return the stored -a / -o flags for a list choice (at most one is set)."""
    return {CONF_ALL: choice == LISTS_ALL, CONF_OFFENSIVE: choice == LISTS_OFFENSIVE}


def database_sources(data: Mapping[str, Any]) -> list[str]:
    """Fortune's source arguments: free sources, then databases with and without percent."""
    percentages: Mapping[str, Any] = data.get(CONF_PERCENTAGES) or {}
    databases = [str(name) for name in data.get(CONF_DATABASES) or []]
    with_percent = [name for name in databases if percentages.get(name) is not None]
    return [
        *str(data.get(CONF_SOURCES) or "").split(),
        *(token for name in with_percent for token in (f"{percentages[name]:g}%", name)),
        *(name for name in databases if name not in with_percent),
    ]


def split_sources(sources: str, known: set[str]) -> tuple[list[str], dict[str, float], str]:
    """Split free sources into known databases, their percentages and the rest.

    "90% startrek zippy all" -> (["startrek", "zippy"], {"startrek": 90.0}, "all").
    """
    databases: list[str] = []
    percentages: dict[str, float] = {}
    rest: list[str] = []
    tokens = sources.split()
    i = 0
    while i < len(tokens):
        token = tokens[i]
        percent: float | None = None
        name = token
        if token.endswith("%") and i + 1 < len(tokens):
            try:
                percent = float(token[:-1])
            except ValueError:
                percent = None
            else:
                name = tokens[i + 1]
        if name in known:
            databases.append(name)
            if percent is not None:
                percentages[name] = percent
                i += 1
        elif percent is not None:
            rest.extend((token, name))
            i += 1
        else:
            rest.append(token)
        i += 1
    return databases, percentages, " ".join(rest)


def normalized_profile(stored: Mapping[str, Any], known: set[str]) -> dict[str, Any]:
    """Return stored profile data with known databases moved out of the free sources."""
    data = dict(stored)
    databases, percentages, rest = split_sources(str(data.get(CONF_SOURCES) or ""), known)
    data[CONF_DATABASES] = list(dict.fromkeys([*(data.get(CONF_DATABASES) or []), *databases]))
    data[CONF_PERCENTAGES] = {**(data.get(CONF_PERCENTAGES) or {}), **percentages}
    data[CONF_SOURCES] = rest
    return data


def clean_profile(user_input: Mapping[str, Any]) -> dict[str, Any]:
    """Return profile data as stored: form-only keys removed, numbers as numbers."""
    data = dict(user_input)
    data.pop(CONF_QUICK, None)
    data.pop(CONF_SET_PERCENTAGES, None)
    data.update(lists_data(str(data.pop(CONF_LISTS, lists_from(data)))))
    data[CONF_SOURCES] = " ".join(str(data.get(CONF_SOURCES) or "").split())
    data[CONF_DATABASES] = [
        str(d)
        for d in [
            *(data.get(CONF_DATABASES) or []),
            *(data.pop(CONF_OFFENSIVE_DATABASES, None) or []),
        ]
    ]
    data[CONF_LENGTH] = int(data[CONF_LENGTH])
    data[CONF_INTERVAL] = int(data[CONF_INTERVAL])
    data[CONF_NO_REPEAT] = int(data.get(CONF_NO_REPEAT, DEFAULT_NO_REPEAT))
    if not data.get(CONF_DRAW_TIME):
        data.pop(CONF_DRAW_TIME, None)
    percentages = data.get(CONF_PERCENTAGES) or {}
    data[CONF_PERCENTAGES] = {
        name: float(percentages[name])
        for name in data[CONF_DATABASES]
        if percentages.get(name) is not None
    }
    return data


def options_from(data: Mapping[str, Any]) -> Options:
    """Translate profile or action data into fortune options."""
    length_filter = data.get(CONF_LENGTH_FILTER)
    length = int(data.get(CONF_LENGTH, DEFAULT_LENGTH))
    # "At most 255 characters" is -s with -n capped at the state limit, so every
    # drawn fortune fits into the sensor state uncut. With -l it is rejected
    # like -s -l (short_and_long).
    fit = bool(data.get(CONF_FIT_STATE, False))
    return Options(
        all_forts=bool(data.get(CONF_ALL, False)),
        offensive=bool(data.get(CONF_OFFENSIVE, False)),
        equal=bool(data.get(CONF_EQUAL, False)),
        short_only=length_filter == LENGTH_SHORT or fit,
        long_only=length_filter == LENGTH_LONG,
        length=min(length, MAX_STATE_LENGTH) if fit and length_filter != LENGTH_LONG else length,
        sources=database_sources(data),
    )


def draw_time_from(data: Mapping[str, Any]) -> time | None:
    """Return the daily draw time of a profile, or None."""
    value = data.get(CONF_DRAW_TIME)
    if not value:
        return None
    return time.fromisoformat(str(value))


def user_dir_path(hass: HomeAssistant, value: str | None) -> str:
    """Absolute path of the folder for the user's own databases."""
    return hass.config.path(value or DEFAULT_USER_DIR)


def create_library(user_dir: str) -> FortuneLibrary:
    """Create the user folder and load the library (runs in the executor)."""
    os.makedirs(os.path.join(user_dir, OFFENSIVE_DIR), exist_ok=True)
    bundled = os.path.join(os.path.dirname(__file__), BUNDLED_DIR)
    library = FortuneLibrary([user_dir, bundled])
    library.build(Options(all_forts=True))  # raises FortuneError if nothing is usable
    return library


def library_from_entry(hass: HomeAssistant, entry: ConfigEntry) -> FortuneLibrary:
    """Executor helper used during setup."""
    return create_library(user_dir_path(hass, entry.data.get(CONF_USER_DIR)))


class FortuneCoordinator(DataUpdateCoordinator[Fortune]):
    """Draws a new fortune for one profile, on a timer or on demand."""

    config_entry: FortuneConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: FortuneConfigEntry,
        subentry: ConfigSubentry,
        library: FortuneLibrary,
    ) -> None:
        """Initialize the coordinator."""
        minutes = int(subentry.data.get(CONF_INTERVAL, 0))
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {subentry.title}",
            update_interval=timedelta(minutes=minutes) if minutes else None,
        )
        self.subentry = subentry
        self.library = library
        self.issue_id = f"profile_invalid_{subentry.subentry_id}"
        self.no_repeat = int(subentry.data.get(CONF_NO_REPEAT, DEFAULT_NO_REPEAT))
        self.recent: deque[tuple[str, int]] = deque(maxlen=max(self.no_repeat, 1))

    @callback
    def async_schedule_draw_time(self) -> Callable[[], None] | None:
        """Draw every day at the profile's draw time; returns the unsubscribe."""
        at = draw_time_from(self.subentry.data)
        if at is None:
            return None

        @callback
        def _scheduled(_now: datetime) -> None:
            self.config_entry.async_create_background_task(
                self.hass, self.async_refresh(), f"{DOMAIN} draw {self.subentry.title}"
            )

        return async_track_time_change(
            self.hass, _scheduled, hour=at.hour, minute=at.minute, second=at.second
        )

    def _draw(self, options: Options) -> Fortune:
        """Draw a fortune that was not among the last ``no_repeat`` ones, if possible."""
        fortune = self.library.get(options)
        if self.no_repeat:
            for _ in range(REPEAT_TRIES):
                if (fortune.path, fortune.index) not in self.recent:
                    break
                fortune = self.library.get(options)
            self.recent.append((fortune.path, fortune.index))
        return fortune

    async def _async_update_data(self) -> Fortune:
        """Draw a fortune."""
        options = options_from(self.subentry.data)
        try:
            fortune = await self.hass.async_add_executor_job(self._draw, options)
        except FortuneError as err:
            if err.key in CONFIG_ERRORS:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    self.issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key="profile_invalid",
                    translation_placeholders={"profile": self.subentry.title},
                )
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key=err.key,
                translation_placeholders=err.placeholders,
            ) from err
        except OSError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="read_error",
                translation_placeholders={"error": str(err)},
            ) from err
        ir.async_delete_issue(self.hass, DOMAIN, self.issue_id)
        return fortune
