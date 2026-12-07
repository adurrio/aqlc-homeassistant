"""Light entities for AQLC.

Exposes:
  * one monochromatic light per physical channel (independent control), and
  * one aggregated colour light (rgbww) mapping Red/Blue/Cold-white/Warm-white
    onto the device channels, per the configurable mapping in options.

Device channel values are 0..100 (%); HA brightness is 0..255.
Any write first switches the device to the manual program so the value sticks.
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_RGBWW_COLOR,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_IDX_BLUE,
    CONF_IDX_COLD_WHITE,
    CONF_IDX_RED,
    CONF_IDX_WARM_WHITE,
    CONF_MANUAL_PROGRAM_ID,
    DEFAULT_MANUAL_PROGRAM_ID,
    DOMAIN,
)
from .coordinator import AqlcCoordinator
from .entity import AqlcEntity


def _pct_to_255(pct: float) -> int:
    return max(0, min(255, round(float(pct) * 2.55)))


def _255_to_pct(val: float) -> int:
    return max(0, min(100, round(float(val) / 2.55)))


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: AqlcCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[LightEntity] = []
    for idx in range(coordinator.num_lights):
        entities.append(AqlcChannelLight(coordinator, idx))
    entities.append(AqlcColorLight(coordinator))
    async_add_entities(entities)


class _AqlcLightBase(AqlcEntity, LightEntity):
    async def _ensure_manual(self) -> None:
        manual_id = self.coordinator.entry.options.get(
            CONF_MANUAL_PROGRAM_ID, DEFAULT_MANUAL_PROGRAM_ID
        )
        if self.coordinator.data.get("programId") != manual_id:
            await self.coordinator.client.set_current_program(manual_id)

    def _current_values(self) -> list[int]:
        vals = list(self.coordinator.data.get("lights", []))
        while len(vals) < self.coordinator.num_lights:
            vals.append(0)
        return vals

    async def _write(self, values: list[int]) -> None:
        await self._ensure_manual()
        await self.coordinator.client.set_light(
            [max(0, min(100, int(v))) for v in values]
        )
        await self.coordinator.async_request_refresh()


class AqlcChannelLight(_AqlcLightBase):
    """A single physical channel as a dimmable mono light."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, coordinator: AqlcCoordinator, index: int) -> None:
        super().__init__(coordinator)
        self._index = index
        serial = coordinator.device_info_raw.get("serialNo", coordinator.entry.entry_id)
        self._attr_unique_id = f"{serial}_ch{index}"

    @property
    def name(self) -> str:
        names = self.coordinator.light_names
        if self._index < len(names):
            return names[self._index]
        return f"Channel {self._index}"

    @property
    def is_on(self) -> bool:
        return self._current_values()[self._index] > 0

    @property
    def brightness(self) -> int:
        return _pct_to_255(self._current_values()[self._index])

    async def async_turn_on(self, **kwargs: Any) -> None:
        values = self._current_values()
        if ATTR_BRIGHTNESS in kwargs:
            values[self._index] = _255_to_pct(kwargs[ATTR_BRIGHTNESS])
        elif values[self._index] == 0:
            values[self._index] = 100
        await self._write(values)

    async def async_turn_off(self, **kwargs: Any) -> None:
        values = self._current_values()
        values[self._index] = 0
        await self._write(values)


class AqlcColorLight(_AqlcLightBase):
    """Aggregated colour light (rgbww): R, G(none), B, cold-white, warm-white."""

    _attr_color_mode = ColorMode.RGBWW
    _attr_supported_color_modes = {ColorMode.RGBWW}
    _attr_translation_key = "color"

    def __init__(self, coordinator: AqlcCoordinator) -> None:
        super().__init__(coordinator)
        serial = coordinator.device_info_raw.get("serialNo", coordinator.entry.entry_id)
        self._attr_unique_id = f"{serial}_color"
        self._attr_name = "Color"

    def _map(self) -> dict[str, int]:
        o = self.coordinator.entry.options
        return {
            "r": int(o.get(CONF_IDX_RED, 3)),
            "b": int(o.get(CONF_IDX_BLUE, 2)),
            "cw": int(o.get(CONF_IDX_COLD_WHITE, 0)),
            "ww": int(o.get(CONF_IDX_WARM_WHITE, 1)),
        }

    @property
    def is_on(self) -> bool:
        return any(v > 0 for v in self._current_values())

    @property
    def brightness(self) -> int:
        # Overall level = brightest channel.
        return _pct_to_255(max(self._current_values(), default=0))

    @property
    def rgbww_color(self) -> tuple[int, int, int, int, int]:
        vals = self._current_values()
        m = self._map()
        r = _pct_to_255(vals[m["r"]]) if 0 <= m["r"] < len(vals) else 0
        b = _pct_to_255(vals[m["b"]]) if 0 <= m["b"] < len(vals) else 0
        cw = _pct_to_255(vals[m["cw"]]) if 0 <= m["cw"] < len(vals) else 0
        ww = _pct_to_255(vals[m["ww"]]) if 0 <= m["ww"] < len(vals) else 0
        return (r, 0, b, cw, ww)

    async def async_turn_on(self, **kwargs: Any) -> None:
        values = self._current_values()
        m = self._map()
        if ATTR_RGBWW_COLOR in kwargs:
            r, _g, b, cw, ww = kwargs[ATTR_RGBWW_COLOR]
            values[m["r"]] = _255_to_pct(r)
            values[m["b"]] = _255_to_pct(b)
            values[m["cw"]] = _255_to_pct(cw)
            values[m["ww"]] = _255_to_pct(ww)
        if ATTR_BRIGHTNESS in kwargs:
            # Scale all mapped channels proportionally to the requested level.
            target = _255_to_pct(kwargs[ATTR_BRIGHTNESS])
            cur_max = max(values) or 1
            factor = target / cur_max
            for i in m.values():
                if 0 <= i < len(values):
                    values[i] = round(values[i] * factor)
        if not any(values):
            values[m["cw"]] = 100
        await self._write(values)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._write([0] * self.coordinator.num_lights)
