"""Configuration switches of a fortune profile (-a and -o)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_ALL, CONF_OFFENSIVE
from .coordinator import FortuneConfigEntry
from .entity import FortuneProfileEntity

PARALLEL_UPDATES = 0

SWITCHES: tuple[SwitchEntityDescription, ...] = (
    SwitchEntityDescription(
        key=CONF_OFFENSIVE,
        translation_key=CONF_OFFENSIVE,
        entity_category=EntityCategory.CONFIG,
    ),
    SwitchEntityDescription(
        key=CONF_ALL,
        translation_key=CONF_ALL,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FortuneConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    for subentry_id, coordinator in entry.runtime_data.coordinators.items():
        async_add_entities(
            (FortuneOptionSwitch(coordinator, description) for description in SWITCHES),
            config_subentry_id=subentry_id,
        )


class FortuneOptionSwitch(FortuneProfileEntity, SwitchEntity):
    """Turns -o or -a of the profile on and off; the change is saved in the profile."""

    @property
    def available(self) -> bool:
        """Settings stay changeable even when drawing fails."""
        return True

    @property
    def is_on(self) -> bool:
        """Return the stored setting."""
        return bool(self.coordinator.subentry.data.get(self.entity_description.key, False))

    async def async_turn_on(self, **kwargs: Any) -> None:  # noqa: ANN401 - HA signature
        """Enable the option."""
        self._store(True)

    async def async_turn_off(self, **kwargs: Any) -> None:  # noqa: ANN401 - HA signature
        """Disable the option."""
        self._store(False)

    def _store(self, value: bool) -> None:
        subentry = self.coordinator.subentry
        if bool(subentry.data.get(self.entity_description.key, False)) == value:
            return
        # Saving the profile reloads the entry, which draws a new fortune with it.
        self.hass.config_entries.async_update_subentry(
            self.coordinator.config_entry,
            subentry,
            data={**subentry.data, self.entity_description.key: value},
        )
