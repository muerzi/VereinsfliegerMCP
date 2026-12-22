"""Tests für die MCP-Tool-Registrierung und die Parameterweitergabe an den Client."""

from __future__ import annotations

from typing import Any

import pytest
from fastmcp import Client
from fastmcp.utilities.types import File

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

    async def call_binary(self, method: str, path: str) -> bytes:
        self.calls.append((method, path, {}))
        return self._response


@pytest.mark.asyncio
async def test_all_tools_are_registered() -> None:
    async with Client(srv.mcp) as client:
        tools = await client.list_tools()
    names = {t.name for t in tools}
    assert len(names) == 40
    assert "vereinsflieger_get_current_user" in names
    assert "vereinsflieger_create_flight" in names
    assert "vereinsflieger_delete_appointment" in names
    assert "vereinsflieger_list_members" in names
    assert "vereinsflieger_list_active_reservations" in names
    assert "vereinsflieger_get_airplane_maintenance" in names
    assert "vereinsflieger_create_booking" in names
    assert "vereinsflieger_list_bookings_by_daterange" in names
    assert "vereinsflieger_create_workhours" in names
    assert "vereinsflieger_list_workhour_categories" in names
    assert "vereinsflieger_create_sale" in names
    assert "vereinsflieger_get_backup" in names
    assert "vereinsflieger_create_voucher" in names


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


@pytest.mark.asyncio
async def test_list_members_calls_user_list(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=[{"uid": 1, "lastname": "Mustermann"}])
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_list_members()

    assert result == [{"uid": 1, "lastname": "Mustermann"}]
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/user/list"
    assert params == {}


@pytest.mark.asyncio
async def test_list_active_reservations_calls_reservation_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=[{"prid": 1}])
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_list_active_reservations()

    assert result == [{"prid": 1}]
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/reservation/list/active"
    assert params == {}


@pytest.mark.asyncio
async def test_airplane_maintenance_uses_callsign_in_path_and_body(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response={"motortime": 123.4, "towcount": 7})
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_get_airplane_maintenance(callsign="D-TEST")

    assert result == {"motortime": 123.4, "towcount": 7}
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/maintenance/airplane/D-TEST"
    assert params["callsign"] == "D-TEST"


@pytest.mark.asyncio
async def test_create_booking_sends_minimal_required_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response={"adid": 1})
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_create_booking(
        bookingdate="2026-01-15",
        value=42.5,
        debitaccount="1000",
        creditaccount="2000",
    )

    assert result == {"adid": 1}
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/account/add"
    assert params["bookingdate"] == "2026-01-15"
    assert params["value"] == 42.5
    assert params["debitaccount"] == "1000"
    assert params["creditaccount"] == "2000"


@pytest.mark.asyncio
async def test_update_booking_uses_adid_in_url(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient()
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    await srv.vereinsflieger_update_booking(adid=99, bookingtext="Korrektur")

    method, path, params = fake.calls[0]
    assert method == "PUT"
    assert path == "/interface/rest/account/edit/99"
    assert "adid" not in params
    assert params["bookingtext"] == "Korrektur"


@pytest.mark.asyncio
async def test_list_bookings_by_year_passes_year(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=[{"adid": 1}])
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_list_bookings_by_year(year=2026)

    assert result == [{"adid": 1}]
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/account/list/year"
    assert params["year"] == 2026


@pytest.mark.asyncio
async def test_create_workhours_sends_required_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response={"whid": 1})
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_create_workhours(
        uid=5,
        jobdate="2026-01-15",
        jobtext="Rasenmähen",
        hours="02:30",
        category=1,
    )

    assert result == {"whid": 1}
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/workhours/add"
    assert params["uid"] == 5
    assert params["jobtext"] == "Rasenmähen"
    assert params["hours"] == "02:30"
    # None-Werte werden vom echten Client herausgefiltert (siehe test_client.py).


@pytest.mark.asyncio
async def test_list_sales_modified_passes_days(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=[{"saleid": 1}])
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_list_sales_modified(days=14)

    assert result == [{"saleid": 1}]
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/sale/list/modified"
    assert params["days"] == 14


@pytest.mark.asyncio
async def test_create_sale_only_sends_provided_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response={"saleid": 1})
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_create_sale(
        bookingdate="2026-01-15",
        articleid="ART-1",
        amount=2.0,
    )

    assert result == {"saleid": 1}
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/sale/add"
    assert params["articleid"] == "ART-1"


@pytest.mark.asyncio
async def test_get_backup_returns_file(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response=b"PK\x03\x04fakezip")
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_get_backup()

    assert isinstance(result, File)
    assert result.data == b"PK\x03\x04fakezip"
    method, path, _ = fake.calls[0]
    assert method == "GET"
    assert path == "/interface/rest/backup/getzip"


@pytest.mark.asyncio
async def test_create_voucher_sends_required_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RecordingClient(response={"vid": 1})
    monkeypatch.setattr(srv, "get_client", lambda: fake)

    result = await srv.vereinsflieger_create_voucher(
        voucherid="GS-1",
        title="Rundflug",
        value=99.0,
        insertnewuser=0,
    )

    assert result == {"vid": 1}
    method, path, params = fake.calls[0]
    assert method == "POST"
    assert path == "/interface/rest/voucher/add"
    assert params["voucherid"] == "GS-1"
