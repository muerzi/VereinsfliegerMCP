"""FastMCP-Server mit Tools für die Vereinsflieger.de REST-API.

Diese Ausbaustufe deckt die komplette REST-API-Spezifikation vom 29.07.2025
ab: Abschnitt 2 (Anmeldefunktionen), 3 (Flugdatenerfassung), 4.1–4.6
(Kalender und Termine), 5 (Mitglieder), 6 (Reservierungen), 7
(Instandhaltung), 8 (Finanzen - Buchungen), 9 (Arbeitsstunden), 10
(Allgemeiner Verkauf), 11 (Datensicherung) und 12 (Gutscheine).

Die eigentliche Sitzungsverwaltung (Abschnitte 2.1–2.3: Accesstoken
anfordern, Anmelden, Abmelden) wird transparent von `VereinsfliegerClient`
übernommen und daher nicht als eigene Tools angeboten – ein Agent muss sich
nicht um Tokens kümmern. Abschnitt 2.4 (Benutzerinformationen) ist als Tool
verfügbar, da es einen eigenständigen Nutzen hat.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Optional

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.utilities.types import File
from pydantic import Field

from .client import VereinsfliegerAPIError, VereinsfliegerAuthError, get_client
from .config import ConfigError

DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"
DATETIME_PATTERN = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$"
TIME_PATTERN = r"^\d{2}:\d{2}$"

mcp = FastMCP(
    name="vereinsflieger_mcp",
    instructions=(
        "Werkzeuge für die komplette Vereinsflieger.de REST-API: Benutzerinfo, "
        "Flugdatenerfassung, Kalender und Termine, Mitglieder, Reservierungen, "
        "Instandhaltung, Finanzen/Buchungen, Arbeitsstunden, Allgemeiner Verkauf, "
        "Datensicherung und Gutscheine. Zugangsdaten werden über Umgebungsvariablen "
        "konfiguriert, die Anmeldung erfolgt automatisch."
    ),
)


async def _call(method: str, path: str, **params: Any) -> Any:
    """Ruft die Vereinsflieger-API authentifiziert auf und wandelt Fehler in ToolError um."""
    try:
        return await get_client().call(method, path, params)
    except VereinsfliegerAuthError as exc:
        raise ToolError(f"Anmeldung bei Vereinsflieger fehlgeschlagen: {exc}") from exc
    except VereinsfliegerAPIError as exc:
        raise ToolError(str(exc)) from exc
    except ConfigError as exc:
        raise ToolError(str(exc)) from exc


async def _call_public(path: str, **params: Any) -> Any:
    """Ruft einen öffentlichen (nicht authentifizierten) Endpunkt auf."""
    try:
        return await get_client().call_public(path, params)
    except VereinsfliegerAPIError as exc:
        raise ToolError(str(exc)) from exc
    except ConfigError as exc:
        raise ToolError(str(exc)) from exc


async def _call_binary(method: str, path: str) -> bytes:
    """Ruft einen authentifizierten Endpunkt auf, der eine Binärdatei liefert."""
    try:
        return await get_client().call_binary(method, path)
    except VereinsfliegerAuthError as exc:
        raise ToolError(f"Anmeldung bei Vereinsflieger fehlgeschlagen: {exc}") from exc
    except VereinsfliegerAPIError as exc:
        raise ToolError(str(exc)) from exc
    except ConfigError as exc:
        raise ToolError(str(exc)) from exc


# ---------------------------------------------------------------------------
# 2. Anmeldefunktionen
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_get_current_user",
    annotations={
        "title": "Angemeldeten Benutzer abrufen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_get_current_user() -> Any:
    """Liefert die Stammdaten des aktuell angemeldeten Vereinsflieger-Benutzers.

    Entspricht dem Endpunkt `auth/getuser` (Abschnitt 2.4). Die Anmeldung
    erfolgt automatisch anhand der konfigurierten Umgebungsvariablen
    (VF_USERNAME, VF_PASSWORD, VF_APPKEY, ggf. VF_CID/VF_AUTH_SECRET).

    Rückgabe (JSON): uid, firstname, lastname, memberid, status,
    roles (Liste der zugeordneten Rollen), email.
    """
    return await _call("POST", "/interface/rest/auth/getuser")


# ---------------------------------------------------------------------------
# 3. Flugdatenerfassung
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_create_flight",
    annotations={
        "title": "Flug anlegen",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_create_flight(
    callsign: Annotated[str, Field(description="LFZ-Kennzeichen, z. B. 'D-EXYZ'.", min_length=1)],
    pilotname: Annotated[Optional[str], Field(description="Name des Piloten (alternativ uidpilot).")] = None,
    uidpilot: Annotated[Optional[int], Field(description="Eindeutige Vereinsflieger-Id des Piloten.")] = None,
    attendantname: Annotated[Optional[str], Field(description="Name des Begleiters bzw. Fluglehrers (FI).")] = None,
    uidattendant: Annotated[Optional[int], Field(description="Id des Begleiters/FI.")] = None,
    attendantname2: Annotated[Optional[str], Field(description="Name des 2. Begleiters.")] = None,
    uidattendant2: Annotated[Optional[int], Field(description="Id des 2. Begleiters.")] = None,
    attendantname3: Annotated[Optional[str], Field(description="Name des 3. Begleiters.")] = None,
    uidattendant3: Annotated[Optional[int], Field(description="Id des 3. Begleiters.")] = None,
    starttype: Annotated[Optional[Literal["E", "W", "F"]], Field(description="Startart: E=Eigenstart, W=Winde, F=Flugzeugschlepp.")] = None,
    departuretime: Annotated[Optional[str], Field(description="Startzeit in UTC, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)] = None,
    departurelocation: Annotated[Optional[str], Field(description="Startort: Name, ICAO-Code oder Koordinaten 'LAT,LON'.")] = None,
    arrivaltime: Annotated[Optional[str], Field(description="Landezeit in UTC, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)] = None,
    flighttime: Annotated[Optional[int], Field(description="Flugzeit in Minuten (optional, wird sonst berechnet).", ge=0)] = None,
    arrivallocation: Annotated[Optional[str], Field(description="Landeort.")] = None,
    landingcount: Annotated[Optional[int], Field(description="Anzahl der Landungen (Standard: 1).", ge=0)] = None,
    ftid: Annotated[Optional[int], Field(description="Id der Flugart (Standardflug=10, Schulflug=8, siehe Stammdaten Flugarten).")] = None,
    km: Annotated[Optional[int], Field(description="Geflogene Strecke in Kilometern.", ge=0)] = None,
    chargemode: Annotated[Optional[Literal[1, 2, 3, 4, 5, 7]], Field(description="Abrechnungsmodus: 1=keine, 2=Pilot, 3=Begleiter, 4=Gast, 5=Pilot+Begleiter, 7=Anderes Mitglied.")] = None,
    uidcharge: Annotated[Optional[int], Field(description="Id des zahlenden Mitglieds (bei chargemode=7).")] = None,
    comment: Annotated[Optional[str], Field(description="Freitext-Bemerkung zum Flug.")] = None,
    towcallsign: Annotated[Optional[str], Field(description="Kennzeichen des Schleppflugzeugs (bei F-Schlepp).")] = None,
    towpilotname: Annotated[Optional[str], Field(description="Name des Schlepppiloten.")] = None,
    towuidpilot: Annotated[Optional[int], Field(description="Id des Schlepppiloten.")] = None,
    towtime: Annotated[Optional[int], Field(description="Schleppzeit in Minuten.", ge=0)] = None,
    towheight: Annotated[Optional[int], Field(description="Schlepphöhe in Metern.", ge=0)] = None,
    offblock: Annotated[Optional[str], Field(description="Offblock-Zeit in UTC, Format 'HH:ii'.", pattern=TIME_PATTERN)] = None,
    onblock: Annotated[Optional[str], Field(description="Onblock-Zeit in UTC, Format 'HH:ii'.", pattern=TIME_PATTERN)] = None,
    blocktime: Annotated[Optional[int], Field(description="Blockzeit in Minuten (optional, wird sonst berechnet).", ge=0)] = None,
    motorstart: Annotated[Optional[str], Field(description="Motorzählerstand bei Start: 'HH:ii' oder Industriestunde, z. B. '12.34567'.")] = None,
    motorend: Annotated[Optional[str], Field(description="Motorzählerstand bei Landung: 'HH:ii' oder Industriestunde.")] = None,
    wid: Annotated[Optional[int], Field(description="Id der Winde (bei Windenstart).")] = None,
    uidwinch: Annotated[Optional[int], Field(description="Id des Windenfahrers.")] = None,
    uidfi: Annotated[Optional[int], Field(description="Id des Fluglehrers bei einem Flugauftrag.")] = None,
) -> Any:
    """Legt einen neuen Flug an (Endpunkt `flight/add`, Abschnitt 3.1).

    Nur `callsign` ist zwingend erforderlich. Personen können wahlweise per
    Name (z. B. `pilotname`) oder per eindeutiger Vereinsflieger-Id
    (z. B. `uidpilot`) angegeben werden.

    Rückgabe: Der vollständige, neu angelegte Flugdatensatz als JSON
    (gleiches Format wie `vereinsflieger_get_flight`).
    """
    params = dict(locals())
    return await _call("POST", "/interface/rest/flight/add", **params)


@mcp.tool(
    name="vereinsflieger_update_flight",
    annotations={
        "title": "Flug bearbeiten",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_update_flight(
    flid: Annotated[int, Field(description="Eindeutige Flugnummer des zu bearbeitenden Fluges.")],
    callsign: Annotated[Optional[str], Field(description="LFZ-Kennzeichen.")] = None,
    pilotname: Annotated[Optional[str], Field(description="Name des Piloten (alternativ uidpilot).")] = None,
    uidpilot: Annotated[Optional[int], Field(description="Eindeutige Vereinsflieger-Id des Piloten.")] = None,
    attendantname: Annotated[Optional[str], Field(description="Name des Begleiters bzw. Fluglehrers (FI).")] = None,
    uidattendant: Annotated[Optional[int], Field(description="Id des Begleiters/FI.")] = None,
    attendantname2: Annotated[Optional[str], Field(description="Name des 2. Begleiters.")] = None,
    uidattendant2: Annotated[Optional[int], Field(description="Id des 2. Begleiters.")] = None,
    attendantname3: Annotated[Optional[str], Field(description="Name des 3. Begleiters.")] = None,
    uidattendant3: Annotated[Optional[int], Field(description="Id des 3. Begleiters.")] = None,
    starttype: Annotated[Optional[Literal["E", "W", "F"]], Field(description="Startart: E=Eigenstart, W=Winde, F=Flugzeugschlepp.")] = None,
    departuretime: Annotated[Optional[str], Field(description="Startzeit in UTC, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)] = None,
    departurelocation: Annotated[Optional[str], Field(description="Startort: Name, ICAO-Code oder Koordinaten 'LAT,LON'.")] = None,
    arrivaltime: Annotated[Optional[str], Field(description="Landezeit in UTC, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)] = None,
    arrivallocation: Annotated[Optional[str], Field(description="Landeort.")] = None,
    landingcount: Annotated[Optional[int], Field(description="Anzahl der Landungen.", ge=0)] = None,
    ftid: Annotated[Optional[int], Field(description="Id der Flugart (Standardflug=10, Schulflug=8).")] = None,
    km: Annotated[Optional[int], Field(description="Geflogene Strecke in Kilometern.", ge=0)] = None,
    chargemode: Annotated[Optional[Literal[1, 2, 3, 4, 5, 7]], Field(description="Abrechnungsmodus: 1=keine, 2=Pilot, 3=Begleiter, 4=Gast, 5=Pilot+Begleiter, 7=Anderes Mitglied.")] = None,
    uidcharge: Annotated[Optional[int], Field(description="Id des zahlenden Mitglieds (bei chargemode=7).")] = None,
    comment: Annotated[Optional[str], Field(description="Freitext-Bemerkung zum Flug.")] = None,
    towcallsign: Annotated[Optional[str], Field(description="Kennzeichen des Schleppflugzeugs (bei F-Schlepp).")] = None,
    towpilotname: Annotated[Optional[str], Field(description="Name des Schlepppiloten.")] = None,
    towuidpilot: Annotated[Optional[int], Field(description="Id des Schlepppiloten.")] = None,
    towtime: Annotated[Optional[int], Field(description="Schleppzeit in Minuten.", ge=0)] = None,
    towheight: Annotated[Optional[int], Field(description="Schlepphöhe in Metern.", ge=0)] = None,
    offblock: Annotated[Optional[str], Field(description="Offblock-Zeit in UTC, Format 'HH:ii'.", pattern=TIME_PATTERN)] = None,
    onblock: Annotated[Optional[str], Field(description="Onblock-Zeit in UTC, Format 'HH:ii'.", pattern=TIME_PATTERN)] = None,
    motorstart: Annotated[Optional[str], Field(description="Motorzählerstand bei Start: 'HH:ii' oder Industriestunde.")] = None,
    motorend: Annotated[Optional[str], Field(description="Motorzählerstand bei Landung: 'HH:ii' oder Industriestunde.")] = None,
    wid: Annotated[Optional[int], Field(description="Id der Winde (bei Windenstart).")] = None,
    uidwinch: Annotated[Optional[int], Field(description="Id des Windenfahrers.")] = None,
    uidfi: Annotated[Optional[int], Field(description="Id des Fluglehrers bei einem Flugauftrag.")] = None,
) -> Any:
    """Bearbeitet einen bestehenden Flug (Endpunkt `flight/edit/{flid}`, Abschnitt 3.2).

    Alle Felder außer `flid` sind optional; nur angegebene Felder werden geändert.

    Rückgabe: Der aktualisierte Flugdatensatz als JSON.
    """
    params = dict(locals())
    flid_value = params.pop("flid")
    return await _call("PUT", f"/interface/rest/flight/edit/{flid_value}", **params)


@mcp.tool(
    name="vereinsflieger_delete_flight",
    annotations={
        "title": "Flug löschen",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_delete_flight(
    flid: Annotated[int, Field(description="Eindeutige Flugnummer des zu löschenden Fluges.")],
) -> Any:
    """Löscht einen Flug unwiderruflich (Endpunkt `flight/delete/{flid}`, Abschnitt 3.3)."""
    await _call("DELETE", f"/interface/rest/flight/delete/{flid}")
    return {"deleted": True, "flid": flid}


@mcp.tool(
    name="vereinsflieger_join_tow_flights",
    annotations={
        "title": "F-Schlepp-Flüge verbinden",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_join_tow_flights(
    flid: Annotated[int, Field(description="Flugnummer des Segelflugzeugs.")],
    flidtow: Annotated[int, Field(description="Flugnummer des Schleppflugzeugs.")],
) -> Any:
    """Verbindet zwei bereits erfasste Flüge zu einem F-Schlepp (Endpunkt `flight/jointowflights`, Abschnitt 3.4).

    Nützlich, wenn Schlepp- und Segelflug zunächst getrennt angelegt wurden.
    Schlägt fehl, wenn einer der Flüge nicht existiert, kein Schlepp-LFZ
    beteiligt ist oder der Schlepp bereits verbunden wurde.
    """
    await _call("PUT", "/interface/rest/flight/jointowflights", flid=flid, flidtow=flidtow)
    return {"joined": True, "flid": flid, "flidtow": flidtow}


@mcp.tool(
    name="vereinsflieger_get_flight",
    annotations={
        "title": "Flug auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_get_flight(
    flid: Annotated[int, Field(description="Eindeutige Flugnummer.")],
) -> Any:
    """Liest die vollständigen Details eines einzelnen Fluges aus (Endpunkt `flight/get/{flid}`, Abschnitt 3.5).

    Rückgabe (JSON) u. a.: flid, callsign, pilotname/uidpilot, dateofflight,
    departuretime/-location, arrivaltime/-location, flighttime, landingcount,
    starttype, chargemode, planetype, invoiceinfo (Fluggebühren, falls bereits
    abgerechnet).
    """
    return await _call("POST", f"/interface/rest/flight/get/{flid}")


@mcp.tool(
    name="vereinsflieger_list_flights_today",
    annotations={
        "title": "Heutige Flüge auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_flights_today() -> Any:
    """Listet alle Flüge auf, die heute gestartet oder gelandet sind (Endpunkt `flight/list/today`, Abschnitt 3.6)."""
    return await _call("POST", "/interface/rest/flight/list/today")


@mcp.tool(
    name="vereinsflieger_list_flights_by_date",
    annotations={
        "title": "Flüge eines Tages auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_flights_by_date(
    dateparam: Annotated[str, Field(description="Datum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Listet alle Flüge eines bestimmten Tages auf (Endpunkt `flight/list/date`, Abschnitt 3.7)."""
    return await _call("POST", "/interface/rest/flight/list/date", dateparam=dateparam)


@mcp.tool(
    name="vereinsflieger_list_flights_by_plane",
    annotations={
        "title": "Letzte Flüge eines Luftfahrzeugs auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_flights_by_plane(
    callsign: Annotated[str, Field(description="Kennzeichen des Luftfahrzeugs.", min_length=1)],
    count: Annotated[int, Field(description="Anzahl der zurückzugebenden Flüge.", ge=1, le=100)] = 20,
) -> Any:
    """Listet die letzten Flüge eines Luftfahrzeugs auf (Endpunkt `flight/list/plane`, Abschnitt 3.8)."""
    return await _call("POST", "/interface/rest/flight/list/plane", callsign=callsign, count=count)


@mcp.tool(
    name="vereinsflieger_list_my_flights",
    annotations={
        "title": "Eigene letzte Flüge auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_my_flights(
    count: Annotated[int, Field(description="Anzahl der zurückzugebenden Flüge.", ge=1, le=1000)] = 20,
) -> Any:
    """Listet die letzten eigenen Flüge auf – sowohl als Pilot als auch als Fluglehrer (Endpunkt `flight/list/myflights`, Abschnitt 3.9)."""
    return await _call("POST", "/interface/rest/flight/list/myflights", count=count)


@mcp.tool(
    name="vereinsflieger_list_flights_by_user",
    annotations={
        "title": "Letzte Flüge einer Person auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_flights_by_user(
    uid: Annotated[int, Field(description="Eindeutige Vereinsflieger-Id der Person.")],
    count: Annotated[int, Field(description="Anzahl der zurückzugebenden Flüge.", ge=1, le=100)] = 20,
) -> Any:
    """Listet die letzten Flüge einer bestimmten Person auf – als Pilot und als Fluglehrer (Endpunkt `flight/list/user`, Abschnitt 3.10)."""
    return await _call("POST", "/interface/rest/flight/list/user", uid=uid, count=count)


@mcp.tool(
    name="vereinsflieger_list_modified_flights",
    annotations={
        "title": "Zuletzt geänderte Flüge auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_modified_flights(
    days: Annotated[int, Field(description="Anzahl der Tage rückblickend.", ge=1, le=28)] = 7,
) -> Any:
    """Listet Flüge auf, die innerhalb der letzten X Tage angelegt oder geändert wurden (Endpunkt `flight/list/modified`, Abschnitt 3.11)."""
    return await _call("POST", "/interface/rest/flight/list/modified", days=days)


@mcp.tool(
    name="vereinsflieger_list_flights_by_daterange",
    annotations={
        "title": "Flüge für einen Zeitraum auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_flights_by_daterange(
    datefrom: Annotated[str, Field(description="Startdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    dateto: Annotated[str, Field(description="Enddatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Listet alle Flüge auf, die innerhalb eines Zeitraums gestartet oder gelandet sind (Endpunkt `flight/list/daterange`, Abschnitt 3.12)."""
    return await _call("POST", "/interface/rest/flight/list/daterange", datefrom=datefrom, dateto=dateto)


# ---------------------------------------------------------------------------
# 4. Kalender und Termine (bis 4.6)
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_list_public_calendar",
    annotations={
        "title": "Öffentlichen Kalender auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_public_calendar(
    hpaccesscode: Annotated[
        str,
        Field(
            description=(
                "Homepage-Zugangscode aus Administration -> Homepageerweiterungen -> "
                "Kalender. Für diesen Endpunkt ist keine Vereinsflieger-Anmeldung nötig."
            ),
            min_length=1,
        ),
    ],
) -> Any:
    """Liest den öffentlichen Kalender eines Vereins aus (Endpunkt `calendar/list/public`, Abschnitt 4.1).

    Dieser Endpunkt benötigt keine Anmeldung, sondern nur den vereinsspezifischen
    `hpaccesscode`. Rückgabe (JSON): Liste mit title, datefrom, dateto, wholeday,
    location, comment, daterange, duration.
    """
    return await _call_public("/interface/rest/calendar/list/public", hpaccesscode=hpaccesscode)


@mcp.tool(
    name="vereinsflieger_list_my_calendar",
    annotations={
        "title": "Eigenen Kalender auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_my_calendar() -> Any:
    """Liest den eigenen Kalender des angemeldeten Benutzers aus (Endpunkt `calendar/list/mycalendar`, Abschnitt 4.2).

    Es wird die im Vereinsflieger hinterlegte ICS-Kalendereinstellung
    verwendet (z. B. welche Kalendergruppen enthalten sind).
    """
    return await _call("GET", "/interface/rest/calendar/list/mycalendar")


@mcp.tool(
    name="vereinsflieger_list_appointments",
    annotations={
        "title": "Termine auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_appointments(
    datefrom: Annotated[str, Field(description="Startdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    dateto: Annotated[str, Field(description="Enddatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Liest Vereinstermine für einen Zeitraum aus (Endpunkt `calendar/list`, Abschnitt 4.3).

    Rückgabe (JSON): Liste mit apoid, title, datefrom, dateto, exthomepage,
    location, comment, appointmenturl.
    """
    return await _call("GET", "/interface/rest/calendar/list", datefrom=datefrom, dateto=dateto)


@mcp.tool(
    name="vereinsflieger_create_appointment",
    annotations={
        "title": "Termin anlegen",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_create_appointment(
    title: Annotated[str, Field(description="Titel des Termins.", min_length=1)],
    datefrom: Annotated[str, Field(description="Beginn, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)],
    dateto: Annotated[str, Field(description="Ende, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)],
    exthomepage: Annotated[Optional[Literal[0, 1]], Field(description="1 = Anzeige auf der externen Homepage, sonst 0.")] = None,
    location: Annotated[Optional[str], Field(description="Ort des Termins.")] = None,
    comment: Annotated[Optional[str], Field(description="Beschreibung des Termins.")] = None,
    appointmenturl: Annotated[Optional[str], Field(description="Optionale URL mit weiteren Informationen.")] = None,
) -> Any:
    """Legt einen neuen Vereinstermin an (Endpunkt `calendar/add`, Abschnitt 4.4).

    Hinweis: Laut API ist die Sichtbarkeit eines neu angelegten Termins immer
    'Alle Personen'.

    Rückgabe: Der neu angelegte Termin als JSON.
    """
    params = dict(locals())
    return await _call("POST", "/interface/rest/calendar/add", **params)


@mcp.tool(
    name="vereinsflieger_update_appointment",
    annotations={
        "title": "Termin bearbeiten",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_update_appointment(
    apoid: Annotated[int, Field(description="Eindeutige Id des zu bearbeitenden Termins.")],
    datefrom: Annotated[str, Field(description="Beginn, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)],
    dateto: Annotated[str, Field(description="Ende, Format 'YYYY-mm-dd HH:ii'.", pattern=DATETIME_PATTERN)],
    title: Annotated[Optional[str], Field(description="Titel des Termins.")] = None,
    exthomepage: Annotated[Optional[Literal[0, 1]], Field(description="1 = Anzeige auf der externen Homepage, sonst 0.")] = None,
    location: Annotated[Optional[str], Field(description="Ort des Termins.")] = None,
    comment: Annotated[Optional[str], Field(description="Beschreibung des Termins.")] = None,
    appointmenturl: Annotated[Optional[str], Field(description="Optionale URL mit weiteren Informationen.")] = None,
) -> Any:
    """Bearbeitet einen bestehenden Vereinstermin (Endpunkt `calendar/edit/{apoid}`, Abschnitt 4.5).

    Rückgabe: Der aktualisierte Termin als JSON.
    """
    params = dict(locals())
    apoid_value = params.pop("apoid")
    return await _call("PUT", f"/interface/rest/calendar/edit/{apoid_value}", **params)


@mcp.tool(
    name="vereinsflieger_delete_appointment",
    annotations={
        "title": "Termin löschen",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_delete_appointment(
    apoid: Annotated[int, Field(description="Eindeutige Id des zu löschenden Termins.")],
) -> Any:
    """Löscht einen Vereinstermin unwiderruflich (Endpunkt `calendar/delete/{apoid}`, Abschnitt 4.6)."""
    await _call("DELETE", f"/interface/rest/calendar/delete/{apoid}")
    return {"deleted": True, "apoid": apoid}


# ---------------------------------------------------------------------------
# 5. Mitglieder
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_list_members",
    annotations={
        "title": "Mitgliederliste auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_members() -> Any:
    """Liest die vollständige Mitgliederliste des Vereins aus (Endpunkt `user/list`, Abschnitt 5.1).

    Hinweis: Hierfür wird im Vereinsflieger-Konto das Recht 'Mitgliederdaten
    bearbeiten' benötigt, sonst liefert die API einen 401-Fehler.

    Rückgabe (JSON je Mitglied) u. a.: uid, title, firstname, lastname, careof,
    street, zipcode, town, email, gender, birthday, birthplace, homenumber,
    mobilenumber, phonenumber, phonenumber2, carlicenseplate, identification,
    natoid, policecert_validto, ice_contact1, ice_contact2, memberid,
    memberbegin, memberend, lettertitle, memberstatus, country,
    bankaccountname, directdebitauth, iban, bic, mandate, mandatedate,
    roles (Liste), mailrecipient, sector (Liste), functions (Liste),
    educations (nicht beendete Lehrpläne), prop(x) (weitere Eigenschaften),
    accounts (Sachkonten), keymanagement (zugeordnete Schlüssel),
    stateassociation (Mitgliedsstatus im Landesverband).
    """
    return await _call("POST", "/interface/rest/user/list")


# ---------------------------------------------------------------------------
# 6. Reservierungen
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_list_active_reservations",
    annotations={
        "title": "Aktuelle Reservierungen auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_active_reservations() -> Any:
    """Liest die aktuellen Reservierungen aus (Endpunkt `reservation/list/active`, Abschnitt 6.1).

    Rückgabe (JSON je Reservierung): prid (ReservierungsId), datefrom, dateto,
    comment, freeseats (freie Sitze), uid/user (Pilot), uidfi/fi (Fluglehrer),
    type (Art der Reservierung), ressource (Bezeichnung der Ressource, z. B.
    Luftfahrzeug), daterange (Zeitraum im Klartext), duration (Dauer im Klartext).
    """
    return await _call("POST", "/interface/rest/reservation/list/active")


# ---------------------------------------------------------------------------
# 7. Instandhaltung
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_get_airplane_maintenance",
    annotations={
        "title": "Zellenzeiten eines Luftfahrzeugs auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_get_airplane_maintenance(
    callsign: Annotated[str, Field(description="Kennzeichen des Luftfahrzeugs, z. B. 'D-EXYZ'.", min_length=1)],
) -> Any:
    """Liest die aktuellen Zellenzeiten eines Luftfahrzeugs aus (Endpunkt `maintenance/airplane/{callsign}`, Abschnitt 7.1).

    Rückgabe (JSON): motortime (aktueller Motorzählerstand in Industriestunden),
    flighttime (aktueller Flugzeitenstand), landingcount (aktuelle Anzahl der
    Landungen), towcount (aktuelle Anzahl der Schleppstarts).
    """
    return await _call(
        "POST",
        f"/interface/rest/maintenance/airplane/{callsign}",
        callsign=callsign,
    )


# ---------------------------------------------------------------------------
# 8. Finanzen - Buchungen
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_create_booking",
    annotations={
        "title": "Buchung anlegen",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_create_booking(
    bookingdate: Annotated[str, Field(description="Buchungsdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    value: Annotated[float, Field(description="Bruttobetrag der Buchung (muss größer als 0,00 sein).", gt=0)],
    debitaccount: Annotated[str, Field(description="Sachkontennummer des Sollkontos.", min_length=1)],
    creditaccount: Annotated[str, Field(description="Sachkontennummer des Habenkontos.", min_length=1)],
    salestax: Annotated[Optional[float], Field(description="Mehrwertsteuer in Prozent (gültiger MwSt-Eintrag aus den Stammdaten).", ge=0)] = None,
    taxaccount: Annotated[Optional[str], Field(description="Sachkontennummer des Steuerkontos.")] = None,
    accountreference: Annotated[Optional[str], Field(description="Belegart (Kurzbezeichnung aus den Stammdaten).")] = None,
    accountreferenceid: Annotated[Optional[int], Field(description="Belegnummer.")] = None,
    bookingtext: Annotated[Optional[str], Field(description="Buchungstext.")] = None,
    costtype: Annotated[Optional[str], Field(description="Gebührenbereich.")] = None,
    spid: Annotated[Optional[int], Field(description="Id der Sphäre.")] = None,
) -> Any:
    """Legt eine neue Buchung an (Endpunkt `account/add`, Abschnitt 8.1).

    Voraussetzung ist, dass der Verein den Buchhaltungsmodus Version 2
    verwendet. `bookingdate`, `value`, `debitaccount` und `creditaccount`
    bilden die Mindestangaben für eine gültige doppelte Buchung.

    Rückgabe: Die neu angelegte Buchung als JSON (gleiches Format wie
    `vereinsflieger_get_booking`).
    """
    params = dict(locals())
    return await _call("POST", "/interface/rest/account/add", **params)


@mcp.tool(
    name="vereinsflieger_update_booking",
    annotations={
        "title": "Buchung bearbeiten",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_update_booking(
    adid: Annotated[int, Field(description="Eindeutige Buchungsnummer der zu bearbeitenden Buchung.")],
    bookingdate: Annotated[Optional[str], Field(description="Buchungsdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)] = None,
    value: Annotated[Optional[float], Field(description="Bruttobetrag der Buchung (muss größer als 0,00 sein).", gt=0)] = None,
    salestax: Annotated[Optional[float], Field(description="Mehrwertsteuer in Prozent (gültiger MwSt-Eintrag aus den Stammdaten).", ge=0)] = None,
    debitaccount: Annotated[Optional[str], Field(description="Sachkontennummer des Sollkontos.")] = None,
    creditaccount: Annotated[Optional[str], Field(description="Sachkontennummer des Habenkontos.")] = None,
    taxaccount: Annotated[Optional[str], Field(description="Sachkontennummer des Steuerkontos.")] = None,
    accountreference: Annotated[Optional[str], Field(description="Belegart (Kurzbezeichnung aus den Stammdaten).")] = None,
    accountreferenceid: Annotated[Optional[int], Field(description="Belegnummer.")] = None,
    bookingtext: Annotated[Optional[str], Field(description="Buchungstext.")] = None,
    costtype: Annotated[Optional[str], Field(description="Gebührenbereich.")] = None,
    spid: Annotated[Optional[int], Field(description="Id der Sphäre.")] = None,
) -> Any:
    """Bearbeitet eine bestehende Buchung (Endpunkt `account/edit/{adid}`, Abschnitt 8.2).

    Alle Felder außer `adid` sind optional; nur angegebene Felder werden geändert.

    Rückgabe: Die aktualisierte Buchung als JSON.
    """
    params = dict(locals())
    adid_value = params.pop("adid")
    return await _call("PUT", f"/interface/rest/account/edit/{adid_value}", **params)


@mcp.tool(
    name="vereinsflieger_get_booking",
    annotations={
        "title": "Einzelne Buchung auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_get_booking(
    adid: Annotated[int, Field(description="Eindeutige Buchungsnummer.")],
) -> Any:
    """Liest die Details einer einzelnen Buchung aus (Endpunkt `account/get/{adid}`, Abschnitt 8.3).

    Rückgabe (JSON): adid, createtime, modifytime, bookingdate, bookingtext,
    value (Bruttowert), netvalue (Nettowert), salestax, debitaccount,
    creditaccount, taxaccount, accountreference, accountreferenceid,
    costtype, spid, bookingerror (1 = Buchung ist fehlerhaft).
    """
    return await _call("POST", f"/interface/rest/account/get/{adid}")


@mcp.tool(
    name="vereinsflieger_list_bookings_today",
    annotations={
        "title": "Heutige Buchungen auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_bookings_today() -> Any:
    """Listet alle Buchungen mit dem heutigen Buchungsdatum auf (Endpunkt `account/list/today`, Abschnitt 8.4)."""
    return await _call("POST", "/interface/rest/account/list/today")


@mcp.tool(
    name="vereinsflieger_list_bookings_by_year",
    annotations={
        "title": "Buchungen eines Jahres auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_bookings_by_year(
    year: Annotated[int, Field(description="Buchungsjahr, z. B. 2026.")],
) -> Any:
    """Listet alle Buchungen eines bestimmten Jahres auf (Endpunkt `account/list/year`, Abschnitt 8.5)."""
    return await _call("POST", "/interface/rest/account/list/year", year=year)


@mcp.tool(
    name="vereinsflieger_list_bookings_by_daterange",
    annotations={
        "title": "Buchungen für einen Zeitraum auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_bookings_by_daterange(
    datefrom: Annotated[str, Field(description="Startdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    dateto: Annotated[str, Field(description="Enddatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Listet alle Buchungen auf, deren Buchungsdatum in einem Zeitraum liegt (Endpunkt `account/list/daterange`, Abschnitt 8.6)."""
    return await _call("POST", "/interface/rest/account/list/daterange", datefrom=datefrom, dateto=dateto)


# ---------------------------------------------------------------------------
# 9. Arbeitsstunden
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_list_workhours",
    annotations={
        "title": "Arbeitsstunden auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_workhours(
    datefrom: Annotated[str, Field(description="Startdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    dateto: Annotated[str, Field(description="Enddatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Listet alle Arbeitsstunden-Einträge auf, deren Datum in einem Zeitraum liegt (Endpunkt `workhours/list/daterange`, Abschnitt 9.1).

    Rückgabe (JSON-Liste): whid, createtime, modifytime, uid, username,
    jobdate, jobtext, hours, timefrom, timeto, status, statusinfo, category,
    categoryinfo, comment.
    """
    return await _call("POST", "/interface/rest/workhours/list/daterange", datefrom=datefrom, dateto=dateto)


@mcp.tool(
    name="vereinsflieger_create_workhours",
    annotations={
        "title": "Arbeitsstunden anlegen",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_create_workhours(
    uid: Annotated[int, Field(description="Id der Person, für die die Arbeitsstunden erfasst werden.")],
    jobdate: Annotated[str, Field(description="Arbeitsstundendatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    jobtext: Annotated[str, Field(description="Beschreibung der durchgeführten Tätigkeit.", min_length=1)],
    hours: Annotated[str, Field(description="Dauer der Arbeit im Format 'HH:ii', z. B. '02:30'.", pattern=TIME_PATTERN)],
    category: Annotated[int, Field(description="Id der Arbeitsstundenkategorie (siehe vereinsflieger_list_workhour_categories).")],
    timefrom: Annotated[Optional[str], Field(description="Uhrzeit ab im Format 'HH:ii'.", pattern=TIME_PATTERN)] = None,
    timeto: Annotated[Optional[str], Field(description="Uhrzeit bis im Format 'HH:ii'.", pattern=TIME_PATTERN)] = None,
    status: Annotated[Optional[Literal[1, 2, 3]], Field(description="Status: 1 = Angelegt, 2 = Akzeptiert, 3 = Abgelehnt.")] = None,
    comment: Annotated[Optional[str], Field(description="Kommentar.")] = None,
) -> Any:
    """Legt einen neuen Arbeitsstunden-Datensatz an (Endpunkt `workhours/add`, Abschnitt 9.2).

    Rückgabe: Der neu angelegte Datensatz als JSON.
    """
    params = dict(locals())
    return await _call("POST", "/interface/rest/workhours/add", **params)


@mcp.tool(
    name="vereinsflieger_list_workhour_categories",
    annotations={
        "title": "Arbeitsstundenkategorien auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_workhour_categories() -> Any:
    """Listet alle Arbeitsstundenkategorien auf (Endpunkt `workhourcategories/list`, Abschnitt 9.3).

    Rückgabe (JSON-Liste): category (eindeutige Id), name (Bezeichnung).
    """
    return await _call("POST", "/interface/rest/workhourcategories/list")


# ---------------------------------------------------------------------------
# 10. Allgemeiner Verkauf
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_list_articles",
    annotations={
        "title": "Artikelliste auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_articles() -> Any:
    """Listet alle Artikel auf (Endpunkt `articles/list`, Abschnitt 10.1).

    Rückgabe (JSON-Liste): articleid, designation, description, unittype,
    costtype, spid, account, stockarticle, stock sowie prices (Liste mit
    validfrom, validto, salestax, unitprice).
    """
    return await _call("POST", "/interface/rest/articles/list")


@mcp.tool(
    name="vereinsflieger_list_sales_by_daterange",
    annotations={
        "title": "Verkäufe für einen Zeitraum auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_sales_by_daterange(
    datefrom: Annotated[str, Field(description="Startdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    dateto: Annotated[str, Field(description="Enddatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Listet alle Verkäufe auf, deren Leistungsdatum in einem Zeitraum liegt (Endpunkt `sale/list/daterange`, Abschnitt 10.2)."""
    return await _call("POST", "/interface/rest/sale/list/daterange", datefrom=datefrom, dateto=dateto)


@mcp.tool(
    name="vereinsflieger_list_sales_modified",
    annotations={
        "title": "Zuletzt geänderte Verkäufe auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_sales_modified(
    days: Annotated[int, Field(description="Anzahl der Tage, für die zuletzt geänderte Verkäufe abgerufen werden.", ge=1, le=28)] = 7,
) -> Any:
    """Listet alle Verkäufe auf, die in den letzten x Tagen geändert wurden (Endpunkt `sale/list/modified`, Abschnitt 10.3)."""
    return await _call("POST", "/interface/rest/sale/list/modified", days=days)


@mcp.tool(
    name="vereinsflieger_list_sales_by_date",
    annotations={
        "title": "Verkäufe für einen Tag auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_sales_by_date(
    date: Annotated[str, Field(description="Leistungsdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
) -> Any:
    """Listet alle Verkäufe eines bestimmten Leistungsdatums auf (Endpunkt `sale/list/date`, Abschnitt 10.4)."""
    return await _call("POST", "/interface/rest/sale/list/date", date=date)


@mcp.tool(
    name="vereinsflieger_list_sales_today",
    annotations={
        "title": "Heutige Verkäufe auflisten",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_sales_today() -> Any:
    """Listet alle Verkäufe mit dem heutigen Leistungsdatum auf (Endpunkt `sale/list/today`, Abschnitt 10.5)."""
    return await _call("POST", "/interface/rest/sale/list/today")


@mcp.tool(
    name="vereinsflieger_create_sale",
    annotations={
        "title": "Verkauf anlegen",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_create_sale(
    bookingdate: Annotated[str, Field(description="Datum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)],
    articleid: Annotated[str, Field(description="Artikelnummer (siehe vereinsflieger_list_articles).", min_length=1)],
    amount: Annotated[float, Field(description="Menge.")],
    memberid: Annotated[Optional[int], Field(description="Mitgliedsnummer des Käufers.")] = None,
    callsign: Annotated[Optional[str], Field(description="Callsign bzw. Verwendung.")] = None,
    salestax: Annotated[Optional[float], Field(description="Mehrwertsteuer in Prozent.", ge=0)] = None,
    totalprice: Annotated[Optional[float], Field(description="Bruttopreis.")] = None,
    counter: Annotated[Optional[float], Field(description="Zählerstand.")] = None,
    comment: Annotated[Optional[str], Field(description="Kommentar.")] = None,
    costtype: Annotated[Optional[str], Field(description="Gebührenbereich.")] = None,
    caid2: Annotated[Optional[int], Field(description="Id des Habenkontos (muss ein Aufwand- oder Ertragskonto sein).")] = None,
    spid: Annotated[Optional[int], Field(description="Id der Sphäre.")] = None,
    paymentmode: Annotated[
        Optional[int],
        Field(
            description=(
                "Zahlungsart, nur bei Verwendung des Kassenbuchs relevant. "
                "0 = Nicht im Kassenbuch auflisten, 1 = Barkasse, 2 = EC-Zahlung, "
                "4 bis 8 = frei belegbare Zahlungsarten."
            ),
        ),
    ] = None,
) -> Any:
    """Legt einen neuen Verkauf an (Endpunkt `sale/add`, Abschnitt 10.6).

    Rückgabe: Der neu angelegte Verkauf als JSON.
    """
    params = dict(locals())
    return await _call("POST", "/interface/rest/sale/add", **params)


# ---------------------------------------------------------------------------
# 11. Datensicherung
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_get_backup",
    annotations={
        "title": "Datensicherungsdatei abrufen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_get_backup() -> File:
    """Ruft die aktuelle Datensicherungsdatei des Vereins ab (Endpunkt `backup/getzip`, Abschnitt 11.1).

    Rückgabe: Eine ZIP-Datei mit den Vereinsdaten.
    """
    data = await _call_binary("GET", "/interface/rest/backup/getzip")
    return File(data=data, format="zip", name="vereinsflieger_backup")


# ---------------------------------------------------------------------------
# 12. Gutscheine
# ---------------------------------------------------------------------------


@mcp.tool(
    name="vereinsflieger_list_vouchers",
    annotations={
        "title": "Gutscheinliste auslesen",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def vereinsflieger_list_vouchers() -> Any:
    """Listet alle Gutscheine auf (Endpunkt `voucher/list`, Abschnitt 12.1).

    Rückgabe (JSON-Liste): vid, voucherid, title, createtime, value, comment,
    voucherdate, gender, firstname, lastname, street, zipcode, town, email,
    phonenumber, expiredate, passenger, statustext.
    """
    return await _call("POST", "/interface/rest/voucher/list")


@mcp.tool(
    name="vereinsflieger_create_voucher",
    annotations={
        "title": "Gutschein anlegen",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def vereinsflieger_create_voucher(
    voucherid: Annotated[str, Field(description="Gutscheinnummer.", min_length=1)],
    title: Annotated[str, Field(description="Titel des Gutscheins.", min_length=1)],
    value: Annotated[float, Field(description="Betrag des Gutscheins.")],
    insertnewuser: Annotated[int, Field(description="1 = die Person zusätzlich als Mitglied in die Mitgliederverwaltung aufnehmen, sonst 0.")],
    comment: Annotated[Optional[str], Field(description="Kommentar.")] = None,
    voucherdate: Annotated[Optional[str], Field(description="Ausstellungsdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)] = None,
    gender: Annotated[Optional[Literal["m", "w", "d"]], Field(description="Geschlecht: m = Männlich, w = Weiblich, d = divers.")] = None,
    firstname: Annotated[Optional[str], Field(description="Vorname.")] = None,
    lastname: Annotated[Optional[str], Field(description="Nachname.")] = None,
    street: Annotated[Optional[str], Field(description="Straße.")] = None,
    zipcode: Annotated[Optional[str], Field(description="Postleitzahl.")] = None,
    town: Annotated[Optional[str], Field(description="Stadt.")] = None,
    email: Annotated[Optional[str], Field(description="E-Mail-Adresse.")] = None,
    phonenumber: Annotated[Optional[str], Field(description="Telefonnummer.")] = None,
    expiredate: Annotated[Optional[str], Field(description="Ablaufdatum im Format 'YYYY-mm-dd'.", pattern=DATE_PATTERN)] = None,
    passenger: Annotated[Optional[str], Field(description="Gast/Passagier.")] = None,
    status: Annotated[
        Optional[Literal[1, 2, 3, 4, 5, 6]],
        Field(description="Status: 1 = Erstellt, 2 = Aktiviert, 3 = Eingelöst, 4 = Abgelaufen, 5 = Storniert, 6 = Teilweise eingelöst."),
    ] = None,
) -> Any:
    """Legt einen neuen Gutschein an (Endpunkt `voucher/add`, Abschnitt 12.2).

    Rückgabe: Der neu angelegte Gutschein als JSON.
    """
    params = dict(locals())
    return await _call("POST", "/interface/rest/voucher/add", **params)
