"""Number entities for AQLC (gamma correction factor)."""

from __future__ import annotations

from homeassistant.components.number import (
    NumberEntity,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, GAMMA_MAX, GAMMA_MIN, GAMMA_STEP
from .coordinator import AqlcCoordinator
from .entity import AqlcEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: AqlcCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AqlcGammaNumber(coordinator)])


class AqlcGammaNumber(AqlcEntity, NumberEntity):
    """Global gamma correction factor applied by the device to all channels.

    The device maps a set percentage to PWM duty as (pct/100) ** gamma. A higher
    gamma makes the lower part of the dimming range feel smoother but outputs
    less light for the same percentage; gamma 1.0 is linear.
    """

    _attr_translation_key = "gamma"
    _attr_name = "Gamma"
    _attr_icon = "mdi:gamma"
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = GAMMA_MIN
    _attr_native_max_value = GAMMA_MAX
    _attr_native_step = GAMMA_STEP
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: AqlcCoordinator) -> None:
        super().__init__(coordinator)
        serial = coordinator.device_info_raw.get("serialNo", coordinator.entry.entry_id)
        self._attr_unique_id = f"{serial}_gamma"

    @property
    def native_value(self) -> float | None:
        return self.coordinator.gamma

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.client.set_gamma(value)
        await self.coordinator.async_refresh_lights_settings()
