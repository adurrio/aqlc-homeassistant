"""Tests for AqlcClient using a fake aiohttp session (no network, no HA)."""

from __future__ import annotations

import aiohttp
import pytest

from custom_components.aqlc.api import AqlcClient, AqlcError


class _FakeResponse:
    def __init__(self, body: str = "", status: int = 200):
        self._body = body
        self.status = status
        self.content_length = len(body)

    def raise_for_status(self):
        if self.status >= 400:
            raise aiohttp.ClientError(f"HTTP {self.status}")

    async def text(self):
        return self._body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _FakeSession:
    """Records requests and replays a queue (or default) of responses."""

    def __init__(self, default_body='{"ok":true}'):
        self.calls: list[dict] = []
        self.default_body = default_body
        self.responses: dict[tuple[str, str], _FakeResponse] = {}

    def set(self, method, url_suffix, body="", status=200):
        self.responses[(method, url_suffix)] = _FakeResponse(body, status)

    def request(self, method, url, json=None):
        self.calls.append({"method": method, "url": url, "json": json})
        for (m, suffix), resp in self.responses.items():
            if m == method and url.endswith(suffix):
                return resp
        return _FakeResponse(self.default_body)


@pytest.fixture
def session():
    return _FakeSession()


@pytest.fixture
def client(session):
    return AqlcClient("10.10.2.20", session)


def test_base_url_normalisation():
    s = _FakeSession()
    assert AqlcClient("10.10.2.20", s)._base == "http://10.10.2.20/api"
    assert AqlcClient("http://host/", s)._base == "http://host/api"
    assert AqlcClient(" https://h ", s)._base == "https://h/api"


@pytest.mark.asyncio
async def test_set_light_payload_and_method(client, session):
    await client.set_light([50, 30, 10, 0])
    call = session.calls[-1]
    assert call["method"] == "PUT"
    assert call["url"] == "http://10.10.2.20/api/light"
    assert call["json"] == {"values": [50, 30, 10, 0]}


@pytest.mark.asyncio
async def test_set_current_program(client, session):
    await client.set_current_program("4")
    call = session.calls[-1]
    assert call["json"] == {"id": 4}
    assert call["url"].endswith("/currentProgram")


@pytest.mark.asyncio
async def test_save_program_create_strips_id(client, session):
    await client.save_program({"id": 0, "name": "X", "type": "STATIC", "data": {}})
    call = session.calls[-1]
    assert call["method"] == "POST"
    assert call["url"].endswith("/programs")
    assert "id" not in call["json"]


@pytest.mark.asyncio
async def test_save_program_update_uses_put_with_id(client, session):
    await client.save_program({"id": 7, "name": "X", "type": "STATIC", "data": {}})
    call = session.calls[-1]
    assert call["method"] == "PUT"
    assert call["url"].endswith("/programs/7")
    assert call["json"]["id"] == 7


@pytest.mark.asyncio
async def test_delete_program(client, session):
    await client.delete_program(5)
    call = session.calls[-1]
    assert call["method"] == "DELETE"
    assert call["url"].endswith("/programs/5")


@pytest.mark.asyncio
async def test_set_basic_timetable(client, session):
    tt = {"workMode": 1, "monday": 4}
    await client.set_basic_timetable(tt)
    call = session.calls[-1]
    assert call["method"] == "PUT"
    assert call["url"].endswith("/basicTimetable")
    assert call["json"] == tt


@pytest.mark.asyncio
async def test_set_settings_lights_puts_full_body(client, session):
    body = {"names": ["A", "B"], "gamma": 1.8}
    await client.set_settings_lights(body)
    call = session.calls[-1]
    assert call["method"] == "PUT"
    assert call["url"].endswith("/settings/lights")
    assert call["json"] == body


@pytest.mark.asyncio
async def test_set_gamma_read_modify_write_preserves_names(client, session):
    session.set("GET", "/settings/lights", body='{"names": ["White", "WFS"], "gamma": 2.2}')
    await client.set_gamma(1.5)
    # last call must be the PUT with names preserved and gamma updated
    put = session.calls[-1]
    assert put["method"] == "PUT"
    assert put["url"].endswith("/settings/lights")
    assert put["json"]["names"] == ["White", "WFS"]
    assert put["json"]["gamma"] == 1.5


@pytest.mark.asyncio
async def test_set_gamma_rounds_to_two_decimals(client, session):
    session.set("GET", "/settings/lights", body='{"names": [], "gamma": 2.2}')
    await client.set_gamma(1.8349)
    assert session.calls[-1]["json"]["gamma"] == 1.83


@pytest.mark.asyncio
async def test_get_parses_json(client, session):
    session.set("GET", "/summary", body='{"programId": 4, "lights": [0,1,2,3]}')
    data = await client.summary()
    assert data["programId"] == 4
    assert data["lights"] == [0, 1, 2, 3]


@pytest.mark.asyncio
async def test_http_error_raises_aqlcerror(client, session):
    session.set("GET", "/deviceInfo", body="boom", status=500)
    with pytest.raises(AqlcError):
        await client.device_info()
