"""Diagnostic sensors for AQLC."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import AqlcCoordinator
from .entity import AqlcEntity


@dataclass(frozen=True, kw_only=True)
class AqlcSensorDescription(SensorEntityDescription):
    value_fn: Callable[[AqlcCoordinator], float | int | str | None]


def _system(coord: AqlcCoordinator) -> dict:
    return (coord.data or {}).get("system", {})


SENSORS: tuple[AqlcSensorDescription, ...] = (
    AqlcSensorDescription(
        key="silicon_temp",
        translation_key="silicon_temp",
        name="SoC temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: round(_system(c).get("temperature:silicon", 0) / 1000, 1)
        if _system(c).get("temperature:silicon")
        else None,
    ),
    AqlcSensorDescription(
        key="uptime",
        translation_key="uptime",
        name="Uptime",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: round(_system(c).get("system:uptime", 0) / 1000)
        if _system(c).get("system:uptime")
        else None,
    ),
    AqlcSensorDescription(
        key="firmware",
        translation_key="firmware",
        name="Firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: _system(c).get("firmware:version")
        or c.device_info_raw.get("version"),
    ),
    AqlcSensorDescription(
        key="current_program",
        translation_key="current_program",
        name="Current program",
        value_fn=lambda c: next(
            (
                p.get("name")
                for p in (c.data or {}).get("programs", [])
                if p.get("id") == (c.data or {}).get("programId")
            ),
            None,
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: AqlcCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(AqlcSensor(coordinator, d) for d in SENSORS)


class AqlcSensor(AqlcEntity, SensorEntity):
    entity_description: AqlcSensorDescription

    def __init__(
        self, coordinator: AqlcCoordinator, description: AqlcSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        serial = coordinator.device_info_raw.get("serialNo", coordinator.entry.entry_id)
        self._attr_unique_id = f"{serial}_{description.key}"

    @property
    def native_value(self):
        return self.entity_description.value_fn(self.coordinator)
