"""Switch "At most 255 characters" of a fortune profile."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_FIT_STATE
from .coordinator import FortuneConfigEntry
from .entity import FortuneProfileEntity

PARALLEL_UPDATES = 0

FIT_STATE_SWITCH = SwitchEntityDescription(
    key=CONF_FIT_STATE,
    translation_key=CONF_FIT_STATE,
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FortuneConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switch of every profile."""
    for subentry_id, coordinator in entry.runtime_data.coordinators.items():
        async_add_entities(
            [FortuneFitStateSwitch(coordinator, FIT_STATE_SWITCH)],
            config_subentry_id=subentry_id,
        )


class FortuneFitStateSwitch(FortuneProfileEntity, SwitchEntity):
    """Only fortunes that fit into the sensor state; saved in the profile."""

    @property
    def available(self) -> bool:
        """Settings stay changeable even when drawing fails."""
        return True

    @property
    def is_on(self) -> bool:
        """Return the stored setting."""
        return bool(self.coordinator.subentry.data.get(CONF_FIT_STATE, False))

    async def async_turn_on(self, **kwargs: Any) -> None:  # noqa: ANN401 - HA signature
        """Draw only fortunes of at most 255 characters."""
        self._store(True)

    async def async_turn_off(self, **kwargs: Any) -> None:  # noqa: ANN401 - HA signature
        """Draw fortunes of any length again."""
        self._store(False)

    def _store(self, value: bool) -> None:
        subentry = self.coordinator.subentry
        if bool(subentry.data.get(CONF_FIT_STATE, False)) == value:
            return
        # Saving the profile reloads the entry, which draws a new fortune with it.
        self.hass.config_entries.async_update_subentry(
            self.coordinator.config_entry,
            subentry,
            data={**subentry.data, CONF_FIT_STATE: value},
        )
