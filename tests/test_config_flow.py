"""Config-flow integration tests (require Home Assistant + PHACC)."""
from __future__ import annotations

import pytest

pytest.importorskip("homeassistant")
pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant import config_entries  # noqa: E402
from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.data_entry_flow import FlowResultType  # noqa: E402
from pytest_homeassistant_custom_component.common import MockConfigEntry  # noqa: E402

from custom_components.aqlc.api import AqlcError  # noqa: E402
from custom_components.aqlc.const import (  # noqa: E402
    CONF_HOST,
    CONF_IDX_RED,
    CONF_IDX_WARM_WHITE,
    CONF_SCAN_INTERVAL,
    DOMAIN,
)


async def test_user_flow_success(hass: HomeAssistant, fake_client) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "10.10.2.20"}
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == "AQLC"
    assert result["data"] == {CONF_HOST: "10.10.2.20"}
    # options carry the scan interval and the guessed colour mapping
    assert result["options"][CONF_SCAN_INTERVAL] >= 2
    assert result["options"][CONF_IDX_RED] == 3
    assert result["options"][CONF_IDX_WARM_WHITE] == 1


async def test_user_flow_cannot_connect(hass: HomeAssistant, fake_client) -> None:
    fake_client.device_info.side_effect = AqlcError("boom")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "10.10.2.20"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_already_configured(hass: HomeAssistant, fake_client) -> None:
    existing = MockConfigEntry(
        domain=DOMAIN, data={CONF_HOST: "10.10.2.20"}, unique_id="TEST-SN-1"
    )
    existing.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "10.10.2.20"}
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"
