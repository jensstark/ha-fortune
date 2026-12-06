"""Button to draw a new fortune."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import FortuneConfigEntry
from .entity import FortuneProfileEntity

PARALLEL_UPDATES = 0

DRAW_BUTTON = ButtonEntityDescription(key="draw", translation_key="draw")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FortuneConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    for subentry_id, coordinator in entry.runtime_data.coordinators.items():
        async_add_entities(
            [FortuneDrawButton(coordinator, DRAW_BUTTON)], config_subentry_id=subentry_id
        )


class FortuneDrawButton(FortuneProfileEntity, ButtonEntity):
    """Draws a new fortune for the profile."""

    @property
    def available(self) -> bool:
        """The button stays usable so a failed profile can be retried."""
        return True

    async def async_press(self) -> None:
        """Draw a new fortune now."""
        await self.coordinator.async_refresh()
        if not self.coordinator.last_update_success:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="draw_failed",
                translation_placeholders={"profile": self.coordinator.subentry.title},
            )
