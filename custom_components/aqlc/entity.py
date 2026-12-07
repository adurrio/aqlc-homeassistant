"""Base entity for AQLC."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import AqlcCoordinator


class AqlcEntity(CoordinatorEntity[AqlcCoordinator]):
    """Common device wiring."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AqlcCoordinator) -> None:
        super().__init__(coordinator)
        info = coordinator.device_info_raw
        serial = info.get("serialNo", coordinator.entry.entry_id)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            name=coordinator.welcome.get("deviceName", "AQLC"),
            manufacturer="Lukawi / WILUKA",
            model=info.get("symbol", "aqlc-cc4"),
            sw_version=info.get("version"),
            serial_number=serial,
            configuration_url=coordinator.client._base.rsplit("/api", 1)[0],
        )
