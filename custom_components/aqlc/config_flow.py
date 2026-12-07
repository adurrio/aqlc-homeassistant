"""Config and options flow for AQLC."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AqlcClient, AqlcError
from .const import (
    CONF_HOST,
    CONF_IDX_BLUE,
    CONF_IDX_COLD_WHITE,
    CONF_IDX_GREEN,
    CONF_IDX_RED,
    CONF_IDX_WARM_WHITE,
    CONF_MANUAL_PROGRAM_ID,
    CONF_SCAN_INTERVAL,
    DEFAULT_MANUAL_PROGRAM_ID,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    NAME_HINTS,
)


def _guess_mapping(names: list[str]) -> dict[str, int]:
    """Best-effort guess of color roles from channel names."""
    lower = [str(n).lower() for n in names]
    out: dict[str, int] = {}
    used: set[int] = set()
    for key, hints in NAME_HINTS.items():
        for i, nm in enumerate(lower):
            if i in used:
                continue
            if any(h in nm for h in hints):
                out[key] = i
                used.add(i)
                break
    out.setdefault(CONF_IDX_RED, 3 if len(names) > 3 else 0)
    out.setdefault(CONF_IDX_BLUE, 2 if len(names) > 2 else 0)
    out.setdefault(CONF_IDX_COLD_WHITE, 0)
    out.setdefault(CONF_IDX_WARM_WHITE, 1 if len(names) > 1 else 0)
    out[CONF_IDX_GREEN] = -1  # no physical green channel on this hardware
    return out


class AqlcConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST]
            session = async_get_clientsession(self.hass)
            client = AqlcClient(host, session)
            try:
                info = await client.device_info()
                welcome = await client.welcome()
            except AqlcError:
                errors["base"] = "cannot_connect"
            else:
                serial = info.get("serialNo") or host
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured()
                names = welcome.get("lightNames", [])
                return self.async_create_entry(
                    title=welcome.get("deviceName", "AQLC"),
                    data={CONF_HOST: host},
                    options={
                        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                        CONF_MANUAL_PROGRAM_ID: DEFAULT_MANUAL_PROGRAM_ID,
                        **_guess_mapping(names),
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST, default="10.10.2.20"): str}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return AqlcOptionsFlow(entry)


class AqlcOptionsFlow(OptionsFlow):
    """Scan interval, manual program id and color-channel mapping."""

    def __init__(self, entry: ConfigEntry) -> None:
        self.entry = entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        o = self.entry.options

        def cur(key: str, default: int) -> int:
            return int(o.get(key, default))

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL, default=cur(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                ): vol.All(int, vol.Range(min=2, max=600)),
                vol.Optional(
                    CONF_MANUAL_PROGRAM_ID,
                    default=cur(CONF_MANUAL_PROGRAM_ID, DEFAULT_MANUAL_PROGRAM_ID),
                ): int,
                vol.Optional(CONF_IDX_RED, default=cur(CONF_IDX_RED, 3)): int,
                vol.Optional(CONF_IDX_GREEN, default=cur(CONF_IDX_GREEN, -1)): int,
                vol.Optional(CONF_IDX_BLUE, default=cur(CONF_IDX_BLUE, 2)): int,
                vol.Optional(CONF_IDX_COLD_WHITE, default=cur(CONF_IDX_COLD_WHITE, 0)): int,
                vol.Optional(CONF_IDX_WARM_WHITE, default=cur(CONF_IDX_WARM_WHITE, 1)): int,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
