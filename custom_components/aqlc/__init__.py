"""The AQLC Aquarium Light Controller integration."""
from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AqlcClient, AqlcError
from .const import (
    CONF_HOST,
    CONF_MANUAL_PROGRAM_ID,
    CONF_SCAN_INTERVAL,
    DEFAULT_MANUAL_PROGRAM_ID,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    WEEKDAYS,
)
from .coordinator import AqlcCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.LIGHT, Platform.SELECT, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up AQLC from a config entry."""
    session = async_get_clientsession(hass)
    client = AqlcClient(entry.data[CONF_HOST], session)

    scan_interval = entry.options.get(
        CONF_SCAN_INTERVAL, entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    )
    coordinator = AqlcCoordinator(hass, entry, client, scan_interval)

    try:
        await coordinator.async_bootstrap()
    except AqlcError as err:
        _LOGGER.error("Cannot reach AQLC at %s: %s", entry.data[CONF_HOST], err)
        return False

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _async_register_services(hass)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            for svc in (
                "set_channels",
                "run_program",
                "save_program",
                "create_static",
                "create_daily",
                "delete_program",
                "set_timetable",
                "restart",
            ):
                hass.services.async_remove(DOMAIN, svc)
    return unloaded


def _resolve_coordinator(hass: HomeAssistant, call: ServiceCall) -> AqlcCoordinator:
    """Pick the target coordinator (by entry_id, else the only one)."""
    entries: dict[str, AqlcCoordinator] = hass.data.get(DOMAIN, {})
    entry_id = call.data.get("entry_id")
    if entry_id:
        if entry_id not in entries:
            raise vol.Invalid(f"Unknown AQLC entry_id: {entry_id}")
        return entries[entry_id]
    if len(entries) == 1:
        return next(iter(entries.values()))
    raise vol.Invalid(
        "Multiple AQLC devices configured; pass 'entry_id' to target one."
    )


def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, "set_channels"):
        return

    async def _ensure_manual(coord: AqlcCoordinator) -> None:
        manual_id = coord.entry.options.get(
            CONF_MANUAL_PROGRAM_ID,
            coord.entry.data.get(CONF_MANUAL_PROGRAM_ID, DEFAULT_MANUAL_PROGRAM_ID),
        )
        if coord.data and coord.data.get("programId") != manual_id:
            await coord.client.set_current_program(manual_id)

    async def set_channels(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        values = list(coord.data.get("lights", []))
        n = coord.num_lights
        while len(values) < n:
            values.append(0)
        updates = call.data.get("values")
        if updates is not None:
            for i, v in enumerate(updates[:n]):
                values[i] = int(v)
        else:
            by_index = call.data.get("channels", {})
            for k, v in by_index.items():
                values[int(k)] = int(v)
        if call.data.get("manual", True):
            await _ensure_manual(coord)
        await coord.client.set_light([max(0, min(100, int(v))) for v in values])
        await coord.async_request_refresh()

    async def run_program(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        await coord.client.set_current_program(int(call.data["program_id"]))
        await coord.async_request_refresh()

    async def save_program(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        await coord.client.save_program(call.data["program"])
        await coord.async_refresh_programs()

    async def create_static(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        n = coord.num_lights
        values = [int(x) for x in call.data["value"]][:n]
        applies = call.data.get("applies_to", [True] * n)[:n]
        program = {
            "name": call.data["name"],
            "type": "STATIC",
            "pinup": call.data.get("pinup", True),
            "deletable": True,
            "data": {"value": values, "appliesTo": [bool(x) for x in applies]},
        }
        await coord.client.save_program(program)
        await coord.async_refresh_programs()

    async def create_daily(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        # points: list (per channel) of list of {time:<minutes>, value:<0-100>}
        points = call.data["points"]
        program = {
            "name": call.data["name"],
            "type": "DAILYG",
            "pinup": call.data.get("pinup", True),
            "deletable": True,
            "data": {"points": points, "effects": call.data.get("effects", [])},
        }
        if "id" in call.data:
            program["id"] = int(call.data["id"])
        await coord.client.save_program(program)
        await coord.async_refresh_programs()

    async def delete_program(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        await coord.client.delete_program(int(call.data["program_id"]))
        await coord.async_refresh_programs()

    async def set_timetable(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        tt = dict((coord.data or {}).get("timetable", {}))
        if "work_mode" in call.data:
            tt["workMode"] = int(call.data["work_mode"])
        for day in WEEKDAYS:
            if day in call.data:
                tt[day] = int(call.data[day])
        await coord.client.set_basic_timetable(tt)
        await coord.async_refresh_programs()

    async def restart(call: ServiceCall) -> None:
        coord = _resolve_coordinator(hass, call)
        await coord.client.restart()

    _point = vol.Schema({vol.Required("time"): int, vol.Required("value"): int})

    hass.services.async_register(
        DOMAIN,
        "set_channels",
        set_channels,
        schema=vol.Schema(
            {
                vol.Optional("entry_id"): str,
                vol.Optional("values"): [vol.Coerce(int)],
                vol.Optional("channels"): dict,
                vol.Optional("manual", default=True): bool,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "run_program",
        run_program,
        schema=vol.Schema(
            {vol.Optional("entry_id"): str, vol.Required("program_id"): vol.Coerce(int)}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "save_program",
        save_program,
        schema=vol.Schema(
            {vol.Optional("entry_id"): str, vol.Required("program"): dict}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "create_static",
        create_static,
        schema=vol.Schema(
            {
                vol.Optional("entry_id"): str,
                vol.Required("name"): str,
                vol.Required("value"): [vol.Coerce(int)],
                vol.Optional("applies_to"): [bool],
                vol.Optional("pinup", default=True): bool,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "create_daily",
        create_daily,
        schema=vol.Schema(
            {
                vol.Optional("entry_id"): str,
                vol.Optional("id"): vol.Coerce(int),
                vol.Required("name"): str,
                vol.Required("points"): [[_point]],
                vol.Optional("effects"): list,
                vol.Optional("pinup", default=True): bool,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "delete_program",
        delete_program,
        schema=vol.Schema(
            {vol.Optional("entry_id"): str, vol.Required("program_id"): vol.Coerce(int)}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "set_timetable",
        set_timetable,
        schema=vol.Schema(
            {
                vol.Optional("entry_id"): str,
                vol.Optional("work_mode"): vol.Coerce(int),
                **{vol.Optional(day): vol.Coerce(int) for day in WEEKDAYS},
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "restart",
        restart,
        schema=vol.Schema({vol.Optional("entry_id"): str}),
    )
