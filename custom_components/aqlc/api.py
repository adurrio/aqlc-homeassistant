"""Async HTTP client for the AQLC (Lukawi aqlc-cc4) controller.

The device exposes an unauthenticated JSON REST API. Its HTTP server REQUIRES
gzip (`Accept-Encoding: gzip`) and returns HTTP 406 otherwise. aiohttp sends
that header and transparently decompresses, so no special handling is needed.
"""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp


class AqlcError(Exception):
    """Generic AQLC communication error."""


class AqlcClient:
    """Thin async wrapper around the AQLC REST API."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        # host may be "10.10.2.20" or "http://10.10.2.20"
        host = host.strip().rstrip("/")
        if not host.startswith("http"):
            host = f"http://{host}"
        self._base = f"{host}/api"
        self._session = session

    async def _request(self, method: str, path: str, json: Any | None = None) -> Any:
        url = f"{self._base}/{path.lstrip('/')}"
        try:
            async with asyncio.timeout(10):
                async with self._session.request(method, url, json=json) as resp:
                    resp.raise_for_status()
                    if resp.content_length == 0:
                        return None
                    text = await resp.text()
                    if not text:
                        return None
                    # Device sometimes returns non-strict JSON (tabs); json.loads handles it.
                    import json as _json

                    return _json.loads(text)
        except (TimeoutError, aiohttp.ClientError) as err:
            raise AqlcError(f"{method} {path} failed: {err}") from err

    # -- reads -------------------------------------------------------------
    async def device_info(self) -> dict:
        return await self._request("GET", "deviceInfo")

    async def system_info(self) -> dict:
        return await self._request("GET", "systemInfo")

    async def welcome(self) -> dict:
        return await self._request("GET", "welcome")

    async def summary(self) -> dict:
        return await self._request("GET", "summary")

    async def light(self) -> dict:
        return await self._request("GET", "light")

    async def settings_lights(self) -> dict:
        return await self._request("GET", "settings/lights")

    async def settings_time(self) -> dict:
        return await self._request("GET", "settings/time")

    async def latest_firmware_version(self) -> dict:
        return await self._request("GET", "latestFirmwareVersion")

    async def upgrade_progress(self) -> dict:
        return await self._request("GET", "upgradeProgress")

    async def current_program(self) -> dict:
        return await self._request("GET", "currentProgram")

    async def programs(self) -> list[dict]:
        return await self._request("GET", "programs")

    async def program(self, program_id: int) -> dict:
        return await self._request("GET", f"programs/{program_id}")

    async def basic_timetable(self) -> dict:
        return await self._request("GET", "basicTimetable")

    # -- writes ------------------------------------------------------------
    async def set_light(self, values: list[int]) -> Any:
        """Set per-channel brightness (list of 0..100 ints)."""
        return await self._request("PUT", "light", {"values": list(values)})

    async def set_current_program(self, program_id: int) -> Any:
        return await self._request("PUT", "currentProgram", {"id": int(program_id)})

    async def save_program(self, program: dict) -> Any:
        """Create (id<=0 or absent) or update (id>0) a program.

        Shape: {id?, name, type, data, pinup, deletable}
        """
        pid = int(program.get("id", 0) or 0)
        if pid > 0:
            return await self._request("PUT", f"programs/{pid}", program)
        payload = {k: v for k, v in program.items() if k != "id"}
        return await self._request("POST", "programs", payload)

    async def delete_program(self, program_id: int) -> Any:
        return await self._request("DELETE", f"programs/{program_id}")

    async def set_basic_timetable(self, timetable: dict) -> Any:
        return await self._request("PUT", "basicTimetable", timetable)

    async def set_settings_lights(self, settings: dict) -> Any:
        """Write the full light-settings object: {"names": [...], "gamma": <float>}.

        The device stores the body wholesale, so callers must send the complete
        object (do a read-modify-write to avoid dropping fields such as names).
        """
        return await self._request("PUT", "settings/lights", settings)

    async def set_gamma(self, gamma: float) -> Any:
        """Read-modify-write just the gamma correction factor."""
        current = await self.settings_lights()
        current = dict(current or {})
        current["gamma"] = round(float(gamma), 2)
        return await self.set_settings_lights(current)

    async def restart(self) -> Any:
        return await self._request("PUT", "command/restart", {"id": "restart"})

    async def time_sync(self) -> Any:
        return await self._request("PUT", "command/timesync", {"id": "timesync"})
