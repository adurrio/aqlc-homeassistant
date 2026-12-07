"""Root test bootstrap.

Supports two modes:

* **Without Home Assistant installed** (fast unit tests): a stub package object
  for ``custom_components.aqlc`` is registered so its HA-dependent ``__init__``
  is never executed; only the pure modules (``helpers``, ``const``, ``api``) are
  importable.
* **With Home Assistant installed** (integration tests): the real package loads
  and the ``pytest_homeassistant_custom_component`` plugin provides the ``hass``
  fixture etc.
"""

from __future__ import annotations

import pathlib
import sys
import types

_ROOT = pathlib.Path(__file__).resolve().parent
_CC = _ROOT / "custom_components"

if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

try:  # noqa: SIM105
    import homeassistant  # noqa: F401

    HA_AVAILABLE = True
except ImportError:
    HA_AVAILABLE = False


if HA_AVAILABLE:
    from unittest.mock import AsyncMock, patch

    import pytest

    pytest_plugins = "pytest_homeassistant_custom_component"

    def canned_device() -> dict:
        """Default fake device state used by integration tests."""
        return {
            "device_info": {
                "version": "2.2.1",
                "symbol": "aqlc-cc4",
                "serialNo": "TEST-SN-1",
            },
            "welcome": {
                "deviceName": "AQLC",
                "lightNames": ["White", "WFS", "Blue", "Red"],
                "hwconfig": {"numberOfLights": 4, "deviceSymbol": "aqlc-cc4"},
            },
            "summary": {
                "lights": [0, 50, 10, 20],
                "programId": 4,
                "externalTemperature": {"status": 2, "value": 0},
            },
            "programs": [
                {"id": 1, "name": "Manual", "type": "MANUAL"},
                {"id": 4, "name": "Daily", "type": "DAILYG"},
            ],
            "basic_timetable": {
                "workMode": 1,
                "monday": 4,
                "tuesday": 4,
                "wednesday": 4,
                "thursday": 4,
                "friday": 4,
                "saturday": 4,
                "sunday": 4,
            },
            "settings_lights": {"names": ["White", "WFS", "Blue", "Red"], "gamma": 2.2},
            "system_info": {
                "temperature:silicon": 48000,
                "system:uptime": 1000,
                "firmware:version": "2.2.1",
            },
        }

    def make_fake_client(data: dict):
        """Build an AqlcClient-shaped AsyncMock with canned reads + recorded writes."""
        client = AsyncMock()
        client._base = "http://10.10.2.20/api"
        client.device_info.return_value = data["device_info"]
        client.welcome.return_value = data["welcome"]
        client.summary.return_value = data["summary"]
        client.programs.return_value = data["programs"]
        client.basic_timetable.return_value = data["basic_timetable"]
        client.settings_lights.return_value = data["settings_lights"]
        client.system_info.return_value = data["system_info"]
        client.light.return_value = {"values": data["summary"]["lights"]}
        client.current_program.return_value = {"id": data["summary"]["programId"]}
        return client

    @pytest.fixture(autouse=True)
    def auto_enable_custom_integrations(enable_custom_integrations):
        """Make HA load our custom integration from ``custom_components``."""
        yield

    @pytest.fixture
    def device_data() -> dict:
        return canned_device()

    @pytest.fixture
    def fake_client(device_data):
        """Patch AqlcClient everywhere it is constructed; yield the fake."""
        client = make_fake_client(device_data)
        with (
            patch("custom_components.aqlc.AqlcClient", return_value=client),
            patch("custom_components.aqlc.config_flow.AqlcClient", return_value=client),
        ):
            yield client

else:
    # Namespace package "custom_components"
    if "custom_components" not in sys.modules:
        cc = types.ModuleType("custom_components")
        cc.__path__ = [str(_CC)]
        sys.modules["custom_components"] = cc

    # Stub "custom_components.aqlc" so the real (HA-importing) __init__ is
    # bypassed; submodules still import via __path__.
    if "custom_components.aqlc" not in sys.modules:
        aqlc = types.ModuleType("custom_components.aqlc")
        aqlc.__path__ = [str(_CC / "aqlc")]
        sys.modules["custom_components.aqlc"] = aqlc
