"""Program selector for AQLC."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import AqlcCoordinator
from .entity import AqlcEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: AqlcCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AqlcProgramSelect(coordinator)])


class AqlcProgramSelect(AqlcEntity, SelectEntity):
    """Selects the active program; options are read live from the device."""

    _attr_translation_key = "program"
    _attr_name = "Program"

    def __init__(self, coordinator: AqlcCoordinator) -> None:
        super().__init__(coordinator)
        serial = coordinator.device_info_raw.get("serialNo", coordinator.entry.entry_id)
        self._attr_unique_id = f"{serial}_program"

    def _programs(self) -> list[dict]:
        return list((self.coordinator.data or {}).get("programs", []))

    @property
    def options(self) -> list[str]:
        return [p.get("name", str(p.get("id"))) for p in self._programs()]

    @property
    def current_option(self) -> str | None:
        pid = (self.coordinator.data or {}).get("programId")
        for p in self._programs():
            if p.get("id") == pid:
                return p.get("name")
        return None

    async def async_select_option(self, option: str) -> None:
        for p in self._programs():
            if p.get("name") == option:
                await self.coordinator.client.set_current_program(int(p["id"]))
                await self.coordinator.async_request_refresh()
                return
