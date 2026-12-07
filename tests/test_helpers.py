"""Unit tests for pure helper logic (no Home Assistant required)."""

from __future__ import annotations

import pytest

from custom_components.aqlc import helpers
from custom_components.aqlc.const import (
    CONF_IDX_BLUE,
    CONF_IDX_COLD_WHITE,
    CONF_IDX_GREEN,
    CONF_IDX_RED,
    CONF_IDX_WARM_WHITE,
    WEEKDAYS,
)


@pytest.mark.parametrize(
    "pct,expected",
    [(0, 0), (100, 255), (50, 127), (10, 26), (200, 255), (-5, 0)],
)
def test_pct_to_255(pct, expected):
    assert helpers.pct_to_255(pct) == expected


@pytest.mark.parametrize(
    "val,expected",
    [(0, 0), (255, 100), (128, 50), (26, 10), (300, 100), (-1, 0)],
)
def test_v255_to_pct(val, expected):
    assert helpers.v255_to_pct(val) == expected


def test_roundtrip_is_stable():
    for pct in (0, 10, 25, 50, 75, 100):
        assert helpers.v255_to_pct(helpers.pct_to_255(pct)) == pct


def test_clamp_pct():
    assert helpers.clamp_pct(150) == 100
    assert helpers.clamp_pct(-3) == 0
    assert helpers.clamp_pct(42) == 42


def test_guess_mapping_device_default_names():
    # device order: White, WFS, Blue, Red
    m = helpers.guess_mapping(["White", "WFS", "Blue", "Red"])
    assert m[CONF_IDX_RED] == 3
    assert m[CONF_IDX_BLUE] == 2
    assert m[CONF_IDX_WARM_WHITE] == 1  # WFS
    assert m[CONF_IDX_COLD_WHITE] == 0  # White
    assert m[CONF_IDX_GREEN] == -1


def test_guess_mapping_user_rbwcwfs_order():
    # user's physical order: R, B, WC, WFS
    m = helpers.guess_mapping(["R", "B", "WC", "WFS"])
    assert m[CONF_IDX_WARM_WHITE] == 3  # WFS
    assert m[CONF_IDX_COLD_WHITE] == 2  # WC
    assert m[CONF_IDX_GREEN] == -1
    # every mapped role resolves to a distinct channel (ignoring green=-1)
    used = [v for k, v in m.items() if k != CONF_IDX_GREEN]
    assert len(set(used)) == len(used)


def test_build_static_program():
    p = helpers.build_static_program("Scene", [80, 20, 10, 0], None, True)
    assert p["type"] == "STATIC"
    assert p["data"]["value"] == [80, 20, 10, 0]
    assert p["data"]["appliesTo"] == [True, True, True, True]
    assert p["deletable"] is True
    assert "id" not in p


def test_build_static_clamps_and_applies():
    p = helpers.build_static_program("S", [150, -5], [True, False], False)
    assert p["data"]["value"] == [100, 0]
    assert p["data"]["appliesTo"] == [True, False]
    assert p["pinup"] is False


def test_build_daily_sorts_and_clamps():
    points = [
        [{"time": 1260, "value": 0}, {"time": 420, "value": 120}],
        [{"time": 720, "value": 50}],
    ]
    p = helpers.build_daily_program("Day", points, True)
    assert p["type"] == "DAILYG"
    ch0 = p["data"]["points"][0]
    assert [pt["time"] for pt in ch0] == [420, 1260]  # sorted
    assert ch0[0]["value"] == 100  # clamped from 120
    assert p["data"]["effects"] == []
    assert "id" not in p


def test_build_daily_with_id_for_overwrite():
    p = helpers.build_daily_program("Day", [[{"time": 0, "value": 0}]], True, None, 7)
    assert p["id"] == 7


def test_build_daily_id_zero_is_create():
    p = helpers.build_daily_program("Day", [[{"time": 0, "value": 0}]], True, None, 0)
    assert "id" not in p


def test_merge_timetable():
    cur = {"workMode": 0, "monday": 4, "tuesday": 4}
    out = helpers.merge_timetable(cur, {"work_mode": 1, "monday": 11}, WEEKDAYS)
    assert out["workMode"] == 1
    assert out["monday"] == 11
    assert out["tuesday"] == 4  # untouched
    # original not mutated
    assert cur["workMode"] == 0


def test_program_name_for_id():
    progs = [{"id": 1, "name": "Manual"}, {"id": 4, "name": "Daily"}]
    assert helpers.program_name_for_id(progs, 4) == "Daily"
    assert helpers.program_name_for_id(progs, 99) is None
