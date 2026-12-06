"""Base entities for the Fortune integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FortuneConfigEntry, FortuneCoordinator

MANUFACTURER = "fortune-mod"


class FortuneProfileEntity(CoordinatorEntity[FortuneCoordinator]):
    """An entity that belongs to one fortune profile (one device per profile)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FortuneCoordinator, description: EntityDescription) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        subentry_id = coordinator.subentry.subentry_id
        self._attr_unique_id = f"{subentry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry_id)},
            name=coordinator.subentry.title,
            manufacturer=MANUFACTURER,
            model="Fortune profile",
            entry_type=DeviceEntryType.SERVICE,
        )


class FortuneLibraryEntity(Entity):
    """An entity of the database library device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: FortuneConfigEntry, description: EntityDescription) -> None:
        """Initialize the entity."""
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            translation_key="library",
            manufacturer=MANUFACTURER,
            model="Fortune databases",
            entry_type=DeviceEntryType.SERVICE,
        )
