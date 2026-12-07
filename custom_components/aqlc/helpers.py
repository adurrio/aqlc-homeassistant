"""Pure helper logic for AQLC (no Home Assistant imports).

Kept dependency-free so it can be unit-tested without a running HA instance.
"""

from __future__ import annotations

from typing import Any

from .const import (
    CONF_IDX_BLUE,
    CONF_IDX_COLD_WHITE,
    CONF_IDX_GREEN,
    CONF_IDX_RED,
    CONF_IDX_WARM_WHITE,
    NAME_HINTS,
)


def pct_to_255(pct: float) -> int:
    """Device percent (0..100) -> HA brightness (0..255)."""
    return max(0, min(255, round(float(pct) * 2.55)))


def v255_to_pct(val: float) -> int:
    """HA brightness (0..255) -> device percent (0..100)."""
    return max(0, min(100, round(float(val) / 2.55)))


def clamp_pct(v: Any) -> int:
    return max(0, min(100, int(v)))


def guess_mapping(names: list[str]) -> dict[str, int]:
    """Best-effort guess of colour roles from channel names.

    Returns a dict of CONF_IDX_* -> channel index. Green is -1 (no physical
    green channel on this hardware).
    """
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
    n = len(names)
    out.setdefault(CONF_IDX_RED, 3 if n > 3 else 0)
    out.setdefault(CONF_IDX_BLUE, 2 if n > 2 else 0)
    out.setdefault(CONF_IDX_COLD_WHITE, 0)
    out.setdefault(CONF_IDX_WARM_WHITE, 1 if n > 1 else 0)
    out[CONF_IDX_GREEN] = -1
    return out


def build_static_program(
    name: str, value: list[int], applies_to: list[bool] | None, pinup: bool
) -> dict:
    """Build a STATIC program object for POST/PUT api/programs."""
    vals = [clamp_pct(v) for v in value]
    if applies_to is None:
        applies_to = [True] * len(vals)
    applies = [bool(x) for x in applies_to][: len(vals)]
    while len(applies) < len(vals):
        applies.append(True)
    return {
        "name": name,
        "type": "STATIC",
        "pinup": bool(pinup),
        "deletable": True,
        "data": {"value": vals, "appliesTo": applies},
    }


def build_daily_program(
    name: str,
    points: list[list[dict]],
    pinup: bool,
    effects: list | None = None,
    program_id: int | None = None,
) -> dict:
    """Build a DAILYG program object. Points are sorted by time per channel."""
    norm = [
        sorted(
            ({"time": int(p["time"]), "value": clamp_pct(p["value"])} for p in channel),
            key=lambda p: p["time"],
        )
        for channel in points
    ]
    prog: dict = {
        "name": name,
        "type": "DAILYG",
        "pinup": bool(pinup),
        "deletable": True,
        "data": {"points": norm, "effects": effects or []},
    }
    if program_id is not None and int(program_id) > 0:
        prog["id"] = int(program_id)
    return prog


def merge_timetable(current: dict, updates: dict, weekdays: list[str]) -> dict:
    """Merge weekday/work_mode updates onto the current timetable dict."""
    tt = dict(current or {})
    if "work_mode" in updates:
        tt["workMode"] = int(updates["work_mode"])
    for day in weekdays:
        if day in updates:
            tt[day] = int(updates[day])
    return tt


def program_name_for_id(programs: list[dict], program_id: Any) -> str | None:
    for p in programs:
        if p.get("id") == program_id:
            return p.get("name")
    return None
