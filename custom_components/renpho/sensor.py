"""Renpho scale sensors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, METRICS, Metric
from .coordinator import RenphoDataCoordinator
from .data import statistic_id


@dataclass(frozen=True, kw_only=True)
class RenphoSensorDescription(SensorEntityDescription):
    """Describe a Renpho measurement sensor."""

    metric: Metric


_ICONS = {
    "weight": "mdi:scale-bath",
    "bmi": "mdi:human",
    "body_fat": "mdi:percent",
    "body_water": "mdi:water-percent",
    "muscle_mass": "mdi:arm-flex",
    "bone_mass": "mdi:bone",
    "bmr": "mdi:fire",
    "visceral_fat": "mdi:stomach",
    "body_age": "mdi:calendar-account",
    "protein": "mdi:food-steak",
    "subcutaneous_fat": "mdi:percent",
    "lean_body_mass": "mdi:weight-kilogram",
    "fat_free_mass": "mdi:weight-kilogram",
    "heart_rate": "mdi:heart-pulse",
}

SENSOR_DESCRIPTIONS = tuple(
    RenphoSensorDescription(
        key=metric.key,
        translation_key=metric.key,
        metric=metric,
        native_unit_of_measurement=(
            PERCENTAGE if metric.unit == "%" else metric.unit
        ),
        device_class=(
            SensorDeviceClass.WEIGHT
            if metric.unit_class == "mass"
            else None
        ),
        state_class=SensorStateClass.MEASUREMENT,
        icon=_ICONS[metric.key],
    )
    for metric in METRICS
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up one sensor for each reported metric and profile."""
    coordinator: RenphoDataCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        RenphoSensor(coordinator, profile_id, profile, description)
        for profile_id, profile in coordinator.data.items()
        for description in SENSOR_DESCRIPTIONS
    ]
    async_add_entities(entities)


class RenphoSensor(
    CoordinatorEntity[RenphoDataCoordinator], SensorEntity
):
    """Represent one Renpho measurement for one person."""

    entity_description: RenphoSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: RenphoDataCoordinator,
        profile_id: str,
        profile: dict[str, Any],
        description: RenphoSensorDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self.profile_id = profile_id
        self.profile_name = profile["name"]
        self._attr_unique_id = f"{profile_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, profile_id)},
            name=self.profile_name,
            manufacturer="Renpho",
            model="Smart scale",
        )

    @property
    def native_value(self) -> float | None:
        """Return the latest value supplied by Renpho."""
        profile = self.coordinator.data.get(self.profile_id)
        if profile is None:
            return None
        return profile["values"].get(self.entity_description.metric.key)

    @property
    def available(self) -> bool:
        """Mark metrics with no recorded value as unavailable."""
        profile = self.coordinator.data.get(self.profile_id)
        return (
            super().available
            and profile is not None
            and profile["values"].get(self.entity_description.metric.key)
            is not None
        )

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Expose the measurement time and external statistic ID for graphs."""
        profile = self.coordinator.data.get(self.profile_id, {})
        timestamp = profile.get("last_measurement")
        return {
            "last_measurement": timestamp.isoformat() if timestamp else "",
            "statistics_id": statistic_id(
                self.profile_id, self.entity_description.metric.key
            ),
        }
