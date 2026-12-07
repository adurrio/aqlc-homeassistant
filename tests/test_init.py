"""Entity + service integration tests (require Home Assistant + PHACC)."""
from __future__ import annotations

import pytest

pytest.importorskip("homeassistant")
pytest.importorskip("pytest_homeassistant_custom_component")

from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.helpers import entity_registry as er  # noqa: E402
from pytest_homeassistant_custom_component.common import MockConfigEntry  # noqa: E402

from custom_components.aqlc.const import (  # noqa: E402
    CONF_HOST,
    CONF_IDX_BLUE,
    CONF_IDX_COLD_WHITE,
    CONF_IDX_GREEN,
    CONF_IDX_RED,
    CONF_IDX_WARM_WHITE,
    CONF_MANUAL_PROGRAM_ID,
    CONF_SCAN_INTERVAL,
    DOMAIN,
)

OPTIONS = {
    CONF_SCAN_INTERVAL: 10,
    CONF_MANUAL_PROGRAM_ID: 1,
    CONF_IDX_RED: 3,
    CONF_IDX_GREEN: -1,
    CONF_IDX_BLUE: 2,
    CONF_IDX_COLD_WHITE: 0,
    CONF_IDX_WARM_WHITE: 1,
}


@pytest.fixture
async def setup_entry(hass: HomeAssistant, fake_client):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "10.10.2.20"},
        options=OPTIONS,
        unique_id="TEST-SN-1",
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _eid(hass: HomeAssistant, unique_id: str) -> str:
    reg = er.async_get(hass)
    ent = reg.async_get_entity_id("light", DOMAIN, unique_id)
    return ent


async def test_entities_created(hass: HomeAssistant, setup_entry) -> None:
    reg = er.async_get(hass)
    entries = er.async_entries_for_config_entry(reg, setup_entry.entry_id)
    # 4 channel lights + 1 color light + 1 select + 4 sensors
    domains = sorted(e.entity_id.split(".")[0] for e in entries)
    assert domains.count("light") == 5
    assert domains.count("select") == 1
    assert domains.count("sensor") == 4


async def test_channel_light_state(hass: HomeAssistant, setup_entry) -> None:
    reg = er.async_get(hass)
    # WFS is channel index 1, value 50 -> on, brightness 127
    eid = reg.async_get_entity_id("light", DOMAIN, "TEST-SN-1_ch1")
    state = hass.states.get(eid)
    assert state.state == "on"
    assert state.attributes["brightness"] == 127

    # White is channel index 0, value 0 -> off
    eid0 = reg.async_get_entity_id("light", DOMAIN, "TEST-SN-1_ch0")
    assert hass.states.get(eid0).state == "off"


async def test_color_light_rgbww(hass: HomeAssistant, setup_entry) -> None:
    reg = er.async_get(hass)
    eid = reg.async_get_entity_id("light", DOMAIN, "TEST-SN-1_color")
    state = hass.states.get(eid)
    assert state.state == "on"
    # mapping: r=idx3(20), g=none, b=idx2(10), cw=idx0(0), ww=idx1(50)
    r, g, b, cw, ww = state.attributes["rgbww_color"]
    assert (r, g, b, cw, ww) == (51, 0, 26, 0, 127)


async def test_program_select(hass: HomeAssistant, setup_entry) -> None:
    reg = er.async_get(hass)
    eid = reg.async_get_entity_id("select", DOMAIN, "TEST-SN-1_program")
    state = hass.states.get(eid)
    assert state.state == "Daily"
    assert "Manual" in state.attributes["options"]


async def test_sensors(hass: HomeAssistant, setup_entry) -> None:
    reg = er.async_get(hass)
    eid = reg.async_get_entity_id("sensor", DOMAIN, "TEST-SN-1_silicon_temp")
    assert hass.states.get(eid).state == "48.0"
    eid_fw = reg.async_get_entity_id("sensor", DOMAIN, "TEST-SN-1_firmware")
    assert hass.states.get(eid_fw).state == "2.2.1"


async def test_service_set_channels_forces_manual(
    hass: HomeAssistant, setup_entry, fake_client
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "set_channels",
        {"values": [10, 20, 30, 40]},
        blocking=True,
    )
    # current program is 4 != manual(1) -> must switch first
    fake_client.set_current_program.assert_awaited_with(1)
    fake_client.set_light.assert_awaited_with([10, 20, 30, 40])


async def test_service_run_program(
    hass: HomeAssistant, setup_entry, fake_client
) -> None:
    await hass.services.async_call(
        DOMAIN, "run_program", {"program_id": 1}, blocking=True
    )
    fake_client.set_current_program.assert_awaited_with(1)


async def test_service_create_daily(
    hass: HomeAssistant, setup_entry, fake_client
) -> None:
    points = [[{"time": 420, "value": 0}, {"time": 720, "value": 100}]] * 4
    await hass.services.async_call(
        DOMAIN,
        "create_daily",
        {"name": "Test day", "points": points},
        blocking=True,
    )
    assert fake_client.save_program.await_count == 1
    saved = fake_client.save_program.await_args.args[0]
    assert saved["type"] == "DAILYG"
    assert saved["name"] == "Test day"


async def test_service_set_timetable(
    hass: HomeAssistant, setup_entry, fake_client
) -> None:
    await hass.services.async_call(
        DOMAIN, "set_timetable", {"monday": 11, "work_mode": 1}, blocking=True
    )
    fake_client.set_basic_timetable.assert_awaited()
    tt = fake_client.set_basic_timetable.await_args.args[0]
    assert tt["monday"] == 11
    assert tt["workMode"] == 1


async def test_light_turn_on_sets_channel(
    hass: HomeAssistant, setup_entry, fake_client
) -> None:
    reg = er.async_get(hass)
    eid = reg.async_get_entity_id("light", DOMAIN, "TEST-SN-1_ch3")  # Red
    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": eid, "brightness": 255},
        blocking=True,
    )
    # Red is index 3; others keep current [0,50,10,20] -> [0,50,10,100]
    fake_client.set_light.assert_awaited_with([0, 50, 10, 100])
