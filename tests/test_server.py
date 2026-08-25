"""Tests für die MCP-Tool-Registrierung und die Parameterweitergabe an den Client."""

from __future__ import annotations

from typing import Any

import pytest
from fastmcp import Client

import vereinsflieger_mcp.server as srv


class _RecordingClient:
    """Ersetzt den echten Vereinsflieger-Client und protokolliert Aufrufe."""

    def __init__(self, response: Any = None) -> None:
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self.public_calls: list[tuple[str, dict[str, Any]]] = []
        self._response = response if response is not None else {"ok": True}

    async def call(self, method: str, path: str, params: dict[str, Any]) -> Any:
        self.calls.append((method, path, params))
        return self._response

    async def call_public(self, path: str, params: dict[str, Any]) -> Any:
        self.public_calls.append((path, params))
        return self._response


@pytest.mark.asyncio
async def test_all_tools_are_registered() -> None:
    async with Client(srv.mcp) as client:
        tools = await client.list_tools()
    names = {t.name for t in tools}
    assert len(names) == 19
    assert "vereinsflieger_get_current_user" in names
    assert "vereinsflieger_create_flight" in names
    assert "vereinsflieger_delete_appointment" in names


@pytest.mark.asyncio
async def test_create_flight_only_sends_provided_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient()
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    await srv.vereinsflieger_create_flight(callsign="D-TEST", chargemode=2)

    assert len(fake.calls) == 1
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/flight/add"
    assert params["callsign"] == "D-TEST"
    assert params["chargemode"] == 2
    # None-Werte werden vom echten Client herausgefiltert; hier prüfen wir nur,
    # dass die Nicht-None-Felder korrekt durchgereicht werden.


@pytest.mark.asyncio
async def test_update_flight_uses_flid_in_url(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient()
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    await srv.vereinsflieger_update_flight(flid=42, comment="Testflug")

    method, path, params = fake.calls[0]
    assert method == "PUT"
    assert path == "/interface/rest/flight/edit/42"
    assert "flid" not in params
    assert params["comment"] == "Testflug"


@pytest.mark.asyncio
async def test_delete_flight_returns_confirmation(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=None)
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_delete_flight(flid=7)

    assert result == {"deleted": True, "flid": 7}
    method, path, _ = fake.calls[0]
    assert method == "DELETE"
    assert path == "/interface/rest/flight/delete/7"


@pytest.mark.asyncio
async def test_public_calendar_uses_call_public(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=[{"title": "Vereinsfest"}])
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_list_public_calendar(hpaccesscode="abc123")

    assert result == [{"title": "Vereinsfest"}]
    assert fake.calls == []
    path, params = fake.public_calls[0]
    assert path == "/interface/rest/calendar/list/public"
    assert params["hpaccesscode"] == "abc123"
