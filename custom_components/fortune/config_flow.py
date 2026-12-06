"""Config flow for the Fortune integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TimeSelector,
)
import voluptuous as vol

from .const import (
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
    CONF_SHOW_FILE,
    CONF_SOURCES,
    CONF_USER_DIR,
    DEFAULT_INTERVAL,
    DEFAULT_LENGTH,
    DEFAULT_NO_REPEAT,
    DEFAULT_USER_DIR,
    DOMAIN,
    LENGTH_ANY,
    LENGTH_FILTERS,
    LISTS_OPTIONS,
    MAX_NO_REPEAT,
    QUICK_ALL,
    QUICK_ALL_OFFENSIVE,
    QUICK_ALL_STANDARD,
    QUICK_MANUAL,
    QUICK_NONE,
    QUICK_OPTIONS,
    SUBENTRY_PROFILE,
)
from .coordinator import (
    create_library,
    lists_data,
    lists_from,
    options_from,
    split_sources,
    user_dir_path,
)
from .engine import OFFENSIVE_DIR, FortuneError, FortuneLibrary

LENGTH_ERRORS = {"no_matching_fortunes", "short_and_long", "bad_length"}


def _user_dir_schema(default: str) -> vol.Schema:
    return vol.Schema({vol.Required(CONF_USER_DIR, default=default): TextSelector()})


def _database_selector(databases: list[tuple[str, int]], strip: str) -> SelectSelector:
    """Multi-select of databases, labelled with their number of fortunes."""
    return SelectSelector(
        SelectSelectorConfig(
            options=[
                SelectOptionDict(value=name, label=f"{name.removeprefix(strip)} ({count})")
                for name, count in databases
            ],
            multiple=True,
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _profile_schema(
    defaults: Mapping[str, Any], catalog: list[tuple[str, int, bool]]
) -> vol.Schema:
    normal = [(name, count) for name, count, offensive in catalog if not offensive]
    rude = [(name, count) for name, count, offensive in catalog if offensive]
    chosen = [
        *(defaults.get(CONF_DATABASES) or []),
        *(defaults.get(CONF_OFFENSIVE_DATABASES) or []),
    ]
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, "Fortune")): TextSelector(),
            vol.Required(CONF_QUICK, default=QUICK_MANUAL): SelectSelector(
                SelectSelectorConfig(
                    options=QUICK_OPTIONS,
                    translation_key=CONF_QUICK,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(
                CONF_DATABASES, default=[n for n, _ in normal if n in chosen]
            ): _database_selector(normal, strip=""),
            vol.Optional(
                CONF_OFFENSIVE_DATABASES, default=[n for n, _ in rude if n in chosen]
            ): _database_selector(rude, strip=f"{OFFENSIVE_DIR}/"),
            vol.Required(
                CONF_SET_PERCENTAGES,
                default=bool(
                    defaults.get(
                        CONF_SET_PERCENTAGES,
                        defaults.get(CONF_PERCENTAGES) or defaults.get(CONF_SOURCES),
                    )
                ),
            ): BooleanSelector(),
            vol.Required(CONF_LISTS, default=lists_from(defaults)): SelectSelector(
                SelectSelectorConfig(
                    options=LISTS_OPTIONS,
                    translation_key=CONF_LISTS,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_EQUAL, default=defaults.get(CONF_EQUAL, False)): BooleanSelector(),
            vol.Required(
                CONF_LENGTH_FILTER, default=defaults.get(CONF_LENGTH_FILTER, LENGTH_ANY)
            ): SelectSelector(
                SelectSelectorConfig(
                    options=LENGTH_FILTERS,
                    translation_key=CONF_LENGTH_FILTER,
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Required(
                CONF_LENGTH, default=defaults.get(CONF_LENGTH, DEFAULT_LENGTH)
            ): NumberSelector(
                NumberSelectorConfig(min=1, max=100000, step=1, mode=NumberSelectorMode.BOX)
            ),
            vol.Required(
                CONF_FIT_STATE, default=defaults.get(CONF_FIT_STATE, False)
            ): BooleanSelector(),
            vol.Required(
                CONF_NO_REPEAT, default=defaults.get(CONF_NO_REPEAT, DEFAULT_NO_REPEAT)
            ): NumberSelector(
                NumberSelectorConfig(min=0, max=MAX_NO_REPEAT, step=1, mode=NumberSelectorMode.BOX)
            ),
            vol.Required(
                CONF_SHOW_FILE, default=defaults.get(CONF_SHOW_FILE, False)
            ): BooleanSelector(),
            vol.Required(
                CONF_INTERVAL, default=defaults.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0,
                    max=10080,
                    step=1,
                    unit_of_measurement="min",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_DRAW_TIME,
                description={"suggested_value": defaults.get(CONF_DRAW_TIME)},
            ): TimeSelector(),
        }
    )


def _percentage_schema(databases: list[str], defaults: Mapping[str, Any]) -> vol.Schema:
    """One optional percentage per selected database, plus free sources for experts."""
    percentages: Mapping[str, Any] = defaults.get(CONF_PERCENTAGES) or {}
    fields: dict[Any, Any] = {
        vol.Optional(name, description={"suggested_value": percentages.get(name)}): (
            NumberSelector(
                NumberSelectorConfig(
                    min=0, max=100, step=0.1, unit_of_measurement="%", mode=NumberSelectorMode.BOX
                )
            )
        )
        for name in databases
    }
    fields[
        vol.Optional(CONF_SOURCES, description={"suggested_value": defaults.get(CONF_SOURCES)})
    ] = TextSelector()
    return vol.Schema(fields)


def _apply_quick(
    user_input: dict[str, Any], quick: str, catalog: list[tuple[str, int, bool]]
) -> dict[str, Any]:
    """Fill or clear the database lists as the quick selection asks."""
    normal = [name for name, _, offensive in catalog if not offensive]
    rude = [name for name, _, offensive in catalog if offensive]
    picked = {
        QUICK_ALL_STANDARD: (normal, user_input.get(CONF_OFFENSIVE_DATABASES) or []),
        QUICK_ALL_OFFENSIVE: (user_input.get(CONF_DATABASES) or [], rude),
        QUICK_ALL: (normal, rude),
        QUICK_NONE: ([], []),
    }[quick]
    return {**user_input, CONF_DATABASES: picked[0], CONF_OFFENSIVE_DATABASES: picked[1]}


def _normalized(stored: Mapping[str, Any], known: set[str]) -> dict[str, Any]:
    """Return stored profile data with known databases moved out of the free sources."""
    data = dict(stored)
    databases, percentages, rest = split_sources(str(data.get(CONF_SOURCES) or ""), known)
    data[CONF_DATABASES] = list(dict.fromkeys([*(data.get(CONF_DATABASES) or []), *databases]))
    data[CONF_PERCENTAGES] = {**(data.get(CONF_PERCENTAGES) or {}), **percentages}
    data[CONF_SOURCES] = rest
    return data


def _clean_profile(user_input: dict[str, Any]) -> dict[str, Any]:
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


class FortuneConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the fortune database library."""

    VERSION = 1

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Profiles are subentries."""
        return {SUBENTRY_PROFILE: ProfileSubentryFlow}

    async def _validate_user_dir(self, value: str) -> dict[str, str]:
        try:
            await self.hass.async_add_executor_job(create_library, user_dir_path(self.hass, value))
        except (FortuneError, OSError):
            return {CONF_USER_DIR: "cannot_load"}
        return {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the folder for own databases and test it."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors: dict[str, str] = {}
        if user_input is not None:
            value = user_input[CONF_USER_DIR].strip()
            errors = await self._validate_user_dir(value)
            if not errors:
                return self.async_create_entry(
                    title="Fortune",
                    data={CONF_USER_DIR: value},
                    subentries=[
                        {
                            "subentry_type": SUBENTRY_PROFILE,
                            "title": "Fortune",
                            "data": _clean_profile(
                                {
                                    CONF_NAME: "Fortune",
                                    CONF_SOURCES: "",
                                    CONF_DATABASES: [],
                                    CONF_ALL: False,
                                    CONF_OFFENSIVE: False,
                                    CONF_EQUAL: False,
                                    CONF_LENGTH_FILTER: LENGTH_ANY,
                                    CONF_LENGTH: DEFAULT_LENGTH,
                                    CONF_FIT_STATE: False,
                                    CONF_SHOW_FILE: False,
                                    CONF_INTERVAL: DEFAULT_INTERVAL,
                                    CONF_NO_REPEAT: DEFAULT_NO_REPEAT,
                                }
                            ),
                            "unique_id": None,
                        }
                    ],
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_user_dir_schema(
                user_input[CONF_USER_DIR] if user_input else DEFAULT_USER_DIR
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the folder for own databases."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            value = user_input[CONF_USER_DIR].strip()
            errors = await self._validate_user_dir(value)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_USER_DIR: value}
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_user_dir_schema(
                user_input[CONF_USER_DIR] if user_input else entry.data[CONF_USER_DIR]
            ),
            errors=errors,
        )


class ProfileSubentryFlow(ConfigSubentryFlow):
    """Add or change a fortune profile (one device with sensor and button)."""

    async def _library(self) -> FortuneLibrary:
        entry = self._get_entry()
        if entry.state is ConfigEntryState.LOADED:
            library: FortuneLibrary = entry.runtime_data.library
            return library
        return await self.hass.async_add_executor_job(
            create_library, user_dir_path(self.hass, entry.data.get(CONF_USER_DIR))
        )

    async def _catalog(self) -> list[tuple[str, int, bool]]:
        try:
            library = await self._library()
            return await self.hass.async_add_executor_job(library.catalog)
        except (FortuneError, OSError):
            return []

    async def _validate(self, data: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
        """Draw one fortune with the profile, like test-before-configure."""
        try:
            library = await self._library()
            await self.hass.async_add_executor_job(library.get, options_from(data))
        except FortuneError as err:
            field = CONF_LENGTH if err.key in LENGTH_ERRORS else CONF_SOURCES
            if err.key in ("no_databases", "bad_dat_file"):
                field = "base"
            return {field: err.key}, {"detail": next(iter(err.placeholders.values()), "")}
        except OSError as err:
            return {"base": "read_error"}, {"detail": str(err)}
        return {}, {}

    _stored: dict[str, Any]
    _draft: dict[str, Any]

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Add a profile."""
        if user_input is None:
            self._stored = {}
        return await self._async_main("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change a profile."""
        if user_input is None:
            known = {name for name, _, _ in await self._catalog()}
            self._stored = _normalized(self._get_reconfigure_subentry().data, known)
        return await self._async_main("reconfigure", user_input)

    async def _async_main(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> SubentryFlowResult:
        """First page: databases, lists, lengths and timing."""
        catalog = await self._catalog()
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"detail": ""}
        defaults: Mapping[str, Any] = user_input or self._stored
        if user_input is not None:
            quick = user_input.get(CONF_QUICK, QUICK_MANUAL)
            if quick != QUICK_MANUAL:
                # Works like a button: show the form again with the lists filled.
                defaults = _apply_quick(user_input, quick, catalog)
            else:
                keep: dict[str, Any] = {
                    k: self._stored[k]
                    for k in (CONF_SOURCES, CONF_PERCENTAGES)
                    if k in self._stored
                }
                data = _clean_profile({**keep, **user_input})
                if user_input.get(CONF_SET_PERCENTAGES):
                    self._draft = data
                    return await self.async_step_percentages()
                data[CONF_SOURCES] = ""
                data[CONF_PERCENTAGES] = {}
                errors, found = await self._validate(data)
                placeholders.update(found)
                if not errors:
                    return self._async_finish(data)
                if CONF_LENGTH not in errors:
                    errors = {"base": next(iter(errors.values()))}
        return self.async_show_form(
            step_id=step_id,
            data_schema=_profile_schema(defaults, catalog),
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_percentages(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Second page: a percentage per selected database and free sources."""
        databases: list[str] = self._draft[CONF_DATABASES]
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"detail": ""}
        if user_input is not None:
            data = _clean_profile(
                {
                    **self._draft,
                    CONF_SOURCES: user_input.get(CONF_SOURCES, ""),
                    CONF_PERCENTAGES: {
                        name: user_input[name] for name in databases if name in user_input
                    },
                }
            )
            errors, found = await self._validate(data)
            placeholders.update(found)
            if not errors:
                return self._async_finish(data)
            errors = {"base": next(iter(errors.values()))}
            self._draft = data
        return self.async_show_form(
            step_id="percentages",
            data_schema=_percentage_schema(databases, self._draft),
            errors=errors,
            description_placeholders=placeholders,
        )

    def _async_finish(self, data: dict[str, Any]) -> SubentryFlowResult:
        """Create or update the profile."""
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_and_abort(
                self._get_entry(),
                self._get_reconfigure_subentry(),
                title=data[CONF_NAME],
                data=data,
            )
        return self.async_create_entry(title=data[CONF_NAME], data=data)
