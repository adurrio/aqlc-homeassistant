"""DataUpdateCoordinator for AQLC."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AqlcClient, AqlcError
from .const import DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

# Refresh the (rarely changing) programs list + timetable every Nth cycle.
_SLOW_EVERY = 6


class AqlcCoordinator(DataUpdateCoordinator[dict]):
    """Polls the controller and caches device state."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: AqlcClient,
        scan_interval: int = DEFAULT_SCAN_INTERVAL,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="AQLC",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        self.entry = entry
        self._cycle = 0
        self._static: dict = {}

    async def async_bootstrap(self) -> None:
        """One-time fetch of static/slow info."""
        self._static["device_info"] = await self.client.device_info()
        self._static["welcome"] = await self.client.welcome()

    @property
    def device_info_raw(self) -> dict:
        return self._static.get("device_info", {})

    @property
    def welcome(self) -> dict:
        return self._static.get("welcome", {})

    @property
    def light_names(self) -> list[str]:
        names = (self.data or {}).get("names")
        if names:
            return names
        return self.welcome.get("lightNames", [])

    @property
    def num_lights(self) -> int:
        return int(self.welcome.get("hwconfig", {}).get("numberOfLights", 4))

    async def _async_update_data(self) -> dict:
        try:
            summary = await self.client.summary()
            data: dict = {
                "lights": summary.get("lights", []),
                "programId": summary.get("programId"),
                "externalTemperature": summary.get("externalTemperature"),
            }

            self._cycle += 1
            slow = (self._cycle % _SLOW_EVERY) == 1  # first cycle included
            if slow or "programs" not in (self.data or {}):
                data["programs"] = await self.client.programs()
                data["timetable"] = await self.client.basic_timetable()
                data["names"] = (await self.client.settings_lights()).get("names")
                data["system"] = await self.client.system_info()
            else:
                prev = self.data or {}
                for k in ("programs", "timetable", "names", "system"):
                    if k in prev:
                        data[k] = prev[k]
            return data
        except AqlcError as err:
            raise UpdateFailed(str(err)) from err

    async def async_refresh_programs(self) -> None:
        """Force refresh of programs + timetable after a write."""
        if self.data is None:
            await self.async_request_refresh()
            return
        try:
            self.data["programs"] = await self.client.programs()
            self.data["timetable"] = await self.client.basic_timetable()
            self.async_update_listeners()
        except AqlcError as err:  # pragma: no cover - best effort
            _LOGGER.warning("Could not refresh programs: %s", err)
