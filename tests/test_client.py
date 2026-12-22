"""Tests für den Vereinsflieger-HTTP-Client (Session-Handling, Fehlerfälle)."""

from __future__ import annotations

import hashlib

import httpx
import pytest

from vereinsflieger_mcp.client import (
    VereinsfliegerAPIError,
    VereinsfliegerAuthError,
    VereinsfliegerClient,
)
from vereinsflieger_mcp.config import VereinsfliegerConfig


def _config() -> VereinsfliegerConfig:
    return VereinsfliegerConfig(
        base_url="https://example.test",
        username="testuser",
        password="secret",
        appkey="key123",
    )


def _client_with_handler(handler) -> VereinsfliegerClient:
    client = VereinsfliegerClient(_config())
    client._http = httpx.AsyncClient(base_url=_config().base_url, transport=httpx.MockTransport(handler))
    return client


@pytest.mark.asyncio
async def test_login_hashes_password_and_reuses_token() -> None:
    calls = {"accesstoken": 0, "signin": 0, "flight": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/interface/rest/auth/accesstoken":
            calls["accesstoken"] += 1
            return httpx.Response(200, json={"accesstoken": "tok0"})
        if path == "/interface/rest/auth/signin":
            calls["signin"] += 1
            form = dict(httpx.QueryParams(request.content.decode()))
            assert form["password"] == hashlib.md5(b"secret").hexdigest()
            assert form["appkey"] == "key123"
            return httpx.Response(200)
        if path == "/interface/rest/flight/list/today":
            calls["flight"] += 1
            return httpx.Response(200, json=[{"flid": 1}])
        return httpx.Response(404)

    client = _client_with_handler(handler)
    await client.call("POST", "/interface/rest/flight/list/today")
    await client.call("POST", "/interface/rest/flight/list/today")

    assert calls["accesstoken"] == 1
    assert calls["signin"] == 1
    assert calls["flight"] == 2
    await client.aclose()


@pytest.mark.asyncio
async def test_expired_session_triggers_relogin() -> None:
    state = {"logins": 0, "attempt": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/interface/rest/auth/accesstoken":
            state["logins"] += 1
            return httpx.Response(200, json={"accesstoken": f"tok{state['logins']}"})
        if path == "/interface/rest/auth/signin":
            return httpx.Response(200)
        if path == "/interface/rest/flight/list/today":
            state["attempt"] += 1
            if state["attempt"] == 1:
                return httpx.Response(401)
            return httpx.Response(200, json=[{"flid": 1}])
        return httpx.Response(404)

    client = _client_with_handler(handler)
    result = await client.call("POST", "/interface/rest/flight/list/today")

    assert result == [{"flid": 1}]
    assert state["logins"] == 2
    await client.aclose()


@pytest.mark.asyncio
async def test_2fa_required_raises_auth_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/interface/rest/auth/accesstoken":
            return httpx.Response(200, json={"accesstoken": "tok"})
        if request.url.path == "/interface/rest/auth/signin":
            return httpx.Response(403, json={"error": "2FA", "need_2fa": 1})
        return httpx.Response(404)

    client = _client_with_handler(handler)
    with pytest.raises(VereinsfliegerAuthError, match="Zwei-Faktor"):
        await client.call("POST", "/interface/rest/flight/list/today")
    await client.aclose()


@pytest.mark.asyncio
async def test_api_error_includes_status_code() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/interface/rest/auth/accesstoken":
            return httpx.Response(200, json={"accesstoken": "tok"})
        if request.url.path == "/interface/rest/auth/signin":
            return httpx.Response(200)
        if request.url.path == "/interface/rest/flight/get/999":
            return httpx.Response(400, text="Ungültige Anfrage")
        return httpx.Response(404)

    client = _client_with_handler(handler)
    with pytest.raises(VereinsfliegerAPIError) as exc_info:
        await client.call("POST", "/interface/rest/flight/get/999")
    assert exc_info.value.status_code == 400
    await client.aclose()


@pytest.mark.asyncio
async def test_public_calendar_does_not_authenticate() -> None:
    accesstoken_calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/interface/rest/auth/accesstoken":
            accesstoken_calls["count"] += 1
            return httpx.Response(200, json={"accesstoken": "tok"})
        if request.url.path == "/interface/rest/calendar/list/public":
            form = dict(httpx.QueryParams(request.content.decode()))
            assert form["hpaccesscode"] == "abc"
            return httpx.Response(200, json=[{"title": "Vereinsfest"}])
        return httpx.Response(404)

    client = _client_with_handler(handler)
    result = await client.call_public("/interface/rest/calendar/list/public", {"hpaccesscode": "abc"})

    assert result == [{"title": "Vereinsfest"}]
    assert accesstoken_calls["count"] == 0
    await client.aclose()


@pytest.mark.asyncio
async def test_call_binary_returns_raw_bytes() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/interface/rest/auth/accesstoken":
            return httpx.Response(200, json={"accesstoken": "tok"})
        if request.url.path == "/interface/rest/auth/signin":
            return httpx.Response(200)
        if request.url.path == "/interface/rest/backup/getzip":
            assert request.url.params["accesstoken"] == "tok"
            return httpx.Response(200, content=b"PK\x03\x04fakezip")
        return httpx.Response(404)

    client = _client_with_handler(handler)
    result = await client.call_binary("GET", "/interface/rest/backup/getzip")

    assert result == b"PK\x03\x04fakezip"
    await client.aclose()
