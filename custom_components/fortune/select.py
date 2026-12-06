"""List choice of a fortune profile: standard, all (-a) or offensive only (-o)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_LISTS, LISTS_OPTIONS
from .coordinator import FortuneConfigEntry, lists_data, lists_from
from .entity import FortuneProfileEntity

PARALLEL_UPDATES = 0

LISTS_SELECT = SelectEntityDescription(
    key=CONF_LISTS,
    translation_key=CONF_LISTS,
    entity_category=EntityCategory.CONFIG,
    options=LISTS_OPTIONS,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FortuneConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the list choice of every profile."""
    for subentry_id, coordinator in entry.runtime_data.coordinators.items():
        async_add_entities(
            [FortuneListsSelect(coordinator, LISTS_SELECT)],
            config_subentry_id=subentry_id,
        )


class FortuneListsSelect(FortuneProfileEntity, SelectEntity):
    """Chooses -a, -o or neither; the choice is saved in the profile."""

    @property
    def available(self) -> bool:
        """Settings stay changeable even when drawing fails."""
        return True

    @property
    def current_option(self) -> str:
        """Return the stored choice."""
        return lists_from(self.coordinator.subentry.data)

    async def async_select_option(self, option: str) -> None:
        """Store the choice; saving the profile reloads it and draws a new fortune."""
        subentry = self.coordinator.subentry
        if lists_from(subentry.data) == option:
            return
        self.hass.config_entries.async_update_subentry(
            self.coordinator.config_entry,
            subentry,
            data={**subentry.data, **lists_data(option)},
        )
