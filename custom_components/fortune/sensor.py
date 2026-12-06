"""Sensors for the Fortune integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ELLIPSIS, MAX_STATE_LENGTH
from .coordinator import FortuneConfigEntry, FortuneCoordinator
from .engine import Fortune
from .entity import FortuneLibraryEntity, FortuneProfileEntity

PARALLEL_UPDATES = 0


def shorten(text: str, limit: int = MAX_STATE_LENGTH) -> str:
    """Fit a fortune into a state: one line, cut at a word boundary with an ellipsis.

    Home Assistant allows at most 255 characters in a state; the full text stays
    in the ``text`` attribute.
    """
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    cut = flat[: limit - len(ELLIPSIS)]
    space = cut.rfind(" ")
    if space > limit // 2:
        cut = cut[:space]
    return cut.rstrip(" ,;:-") + ELLIPSIS


@dataclass(frozen=True, kw_only=True)
class FortuneSensorDescription(SensorEntityDescription):
    """Describes a sensor that shows part of the current fortune."""

    value_fn: Callable[[Fortune], str | int]


@dataclass(frozen=True, kw_only=True)
class LibrarySensorDescription(SensorEntityDescription):
    """Describes a sensor about the database library."""

    stat: str


PROFILE_SENSORS: tuple[FortuneSensorDescription, ...] = (
    FortuneSensorDescription(
        key="fortune",
        translation_key="fortune",
        value_fn=lambda f: shorten(f.text),
    ),
    FortuneSensorDescription(
        key="cookie_file",
        translation_key="cookie_file",
        entity_registry_enabled_default=False,
        value_fn=lambda f: f.file,
    ),
)

LIBRARY_SENSORS: tuple[LibrarySensorDescription, ...] = (
    LibrarySensorDescription(
        key="databases",
        translation_key="databases",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        stat="files",
    ),
    LibrarySensorDescription(
        key="fortunes",
        translation_key="fortunes",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        stat="fortunes",
    ),
    LibrarySensorDescription(
        key="offensive_fortunes",
        translation_key="offensive_fortunes",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        stat="offensive_fortunes",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FortuneConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    data = entry.runtime_data
    stats = await hass.async_add_executor_job(data.library.stats)
    async_add_entities(
        FortuneLibrarySensor(entry, description, stats[description.stat])
        for description in LIBRARY_SENSORS
    )
    for subentry_id, coordinator in data.coordinators.items():
        async_add_entities(
            (FortuneSensor(coordinator, description) for description in PROFILE_SENSORS),
            config_subentry_id=subentry_id,
        )


class FortuneSensor(FortuneProfileEntity, SensorEntity):
    """The current fortune of a profile."""

    entity_description: FortuneSensorDescription
    # The full text can be long; keep it out of the recorder.
    _unrecorded_attributes = frozenset({"text", "formatted"})

    def __init__(
        self, coordinator: FortuneCoordinator, description: FortuneSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description)

    @property
    def native_value(self) -> str | int:
        """Return the (shortened) fortune."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Full text and details of the fortune (only on the main sensor)."""
        if self.entity_description.key != "fortune":
            return None
        show_file = bool(self.coordinator.subentry.data.get("show_file", False))
        details = self.coordinator.data.as_dict(show_file)
        details.pop("index")
        details["truncated"] = len(" ".join(self.coordinator.data.text.split())) > MAX_STATE_LENGTH
        return details


class FortuneLibrarySensor(FortuneLibraryEntity, SensorEntity):
    """Size of the database library."""

    entity_description: LibrarySensorDescription

    def __init__(
        self, entry: FortuneConfigEntry, description: LibrarySensorDescription, value: int
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry, description)
        self._attr_native_value = value
