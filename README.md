# VereinsfliegerMCP

Ein [MCP](https://modelcontextprotocol.io)-Server (Model Context Protocol) für die REST-API von
[Vereinsflieger.de](https://www.vereinsflieger.de) bzw. [Flightcenterplus.de](https://www.flightcenterplus.de).
Er macht die Vereinsflieger-API als Werkzeuge ("Tools") für KI-Assistenten wie Claude nutzbar –
zum Beispiel: *"Trage meinen heutigen Flug mit der D-EXYZ ein"* oder *"Zeig mir alle Flüge der
letzten Woche"*.

Gebaut mit [FastMCP](https://gofastmcp.com) (Python).

> ⚠️ Dies ist ein inoffizielles Projekt und steht in keiner Verbindung zu Vereinsflieger.de.

## Inhaltsverzeichnis

- [Funktionsumfang](#funktionsumfang)
- [Voraussetzungen](#voraussetzungen)
- [Installation](#installation)
  - [Variante A: Als Python-Paket](#variante-a-als-python-paket)
  - [Variante B: Mit Docker](#variante-b-mit-docker)
- [Konfiguration](#konfiguration)
- [Nutzung mit einem MCP-Client](#nutzung-mit-einem-mcp-client-zb-claude-desktop)
- [Verfügbare Werkzeuge](#verfügbare-werkzeuge)
- [Wichtige Hinweise zur Vereinsflieger-API](#wichtige-hinweise-zur-vereinsflieger-api)
- [Testen](#testen)
- [Entwicklung](#entwicklung)
- [Lizenz](#lizenz)

## Funktionsumfang

Dieser Server deckt die **komplette** REST-API-Spezifikation von
Vereinsflieger.de (Stand 29.07.2025) ab – Abschnitt 2 bis 12:

- **Anmeldung** – automatische Sitzungsverwaltung im Hintergrund, plus Abruf der
  eigenen Benutzerdaten.
- **Flugdatenerfassung** – Flüge anlegen, bearbeiten, löschen, F-Schlepp-Flüge
  verbinden sowie Flüge über verschiedene Filter auslesen (heute, ein Tag, ein
  Zeitraum, pro Luftfahrzeug, pro Person, eigene Flüge, zuletzt geändert).
- **Kalender und Termine** – öffentlichen Kalender und eigenen Kalender
  auslesen sowie Vereinstermine auslesen, anlegen, bearbeiten und löschen.
- **Mitglieder** – vollständige Mitgliederliste auslesen.
- **Reservierungen** – aktuelle Reservierungen auslesen.
- **Instandhaltung** – aktuelle Zellenzeiten (Motorzeit, Flugzeit, Landungen,
  Schleppstarts) eines Luftfahrzeugs auslesen.
- **Finanzen / Buchungen** – Buchungen anlegen, bearbeiten, einzeln auslesen
  sowie über heutigen Tag, ein Jahr oder einen Zeitraum auflisten.
- **Arbeitsstunden** – Arbeitsstunden auslesen und anlegen sowie
  Arbeitsstundenkategorien auslesen.
- **Allgemeiner Verkauf** – Artikelliste auslesen, Verkäufe über verschiedene
  Filter auflisten (Zeitraum, zuletzt geändert, Datum, heute) sowie Verkäufe
  anlegen.
- **Datensicherung** – aktuelle Datensicherungsdatei (ZIP) abrufen.
- **Gutscheine** – Gutscheinliste auslesen und Gutscheine anlegen.

Insgesamt stehen **40 Werkzeuge** zur Verfügung (Details siehe
[Verfügbare Werkzeuge](#verfügbare-werkzeuge)).

## Voraussetzungen

- Ein Vereinsflieger- oder Flightcenterplus-Konto mit den nötigen Rechten für
  die gewünschten Aktionen (z. B. Flugdatenerfassung).
- Ein **AppKey**: erstellst du in deinem Vereinsflieger-Konto unter
  *Einstellungen → REST Interface*. Die Nutzung ist auf **500 Anfragen pro
  Tag und AppKey** begrenzt (Limit der Vereinsflieger-API, siehe
  [Wichtige Hinweise](#wichtige-hinweise-zur-vereinsflieger-api)).
- Python 3.10 oder neuer **oder** Docker – je nachdem, welche
  Installationsvariante du wählst.

## Installation

### Variante A: Als Python-Paket

```bash
git clone https://github.com/muerzi/VereinsfliegerMCP.git
cd VereinsfliegerMCP
pip install .
```

Danach steht der Befehl `vereinsflieger-mcp` zur Verfügung. Zum Entwickeln
empfiehlt sich eine editierbare Installation mit Testabhängigkeiten:

```bash
pip install -e ".[dev]"
```

### Variante B: Mit Docker

```bash
git clone https://github.com/muerzi/VereinsfliegerMCP.git
cd VereinsfliegerMCP
docker build -t vereinsflieger-mcp .
```

Start mit stdio-Transport (Standard – für MCP-Clients, die den Container
selbst starten und über stdin/stdout ansprechen):

```bash
docker run -i --rm --env-file .env vereinsflieger-mcp
```

Start mit HTTP-Transport (für einen dauerhaft laufenden, per Netzwerk
erreichbaren Server):

```bash
docker run -d --rm --name vereinsflieger-mcp \
  --env-file .env \
  -e VF_MCP_TRANSPORT=streamable-http \
  -p 8000:8000 \
  vereinsflieger-mcp
```

Der Server ist danach unter `http://localhost:8000/mcp` erreichbar.

#### Mit Docker Compose

Für den dauerhaften Betrieb liegt eine `docker-compose.yml` bei, die den
Server automatisch baut, mit HTTP-Transport startet und bei einem Neustart
des Hosts automatisch wieder hochfährt:

```bash
git clone https://github.com/muerzi/VereinsfliegerMCP.git
cd VereinsfliegerMCP
cp .env.example .env
# .env mit den eigenen Zugangsdaten befüllen (siehe Konfiguration weiter unten)

docker compose up -d --build
```

Der Server ist danach unter `http://localhost:8000/mcp` erreichbar. Logs
lassen sich mit `docker compose logs -f` verfolgen, gestoppt wird mit
`docker compose down`.

## Konfiguration

Die Konfiguration erfolgt ausschließlich über Umgebungsvariablen. Eine
Vorlage findest du in [`.env.example`](.env.example) – kopiere sie nach
`.env` und trage deine Daten ein:

```bash
cp .env.example .env
```

| Variable            | Pflicht | Beschreibung                                                                                          |
|----------------------|:-------:|--------------------------------------------------------------------------------------------------------|
| `VF_USERNAME`        |   ✅    | Dein Vereinsflieger-Benutzername.                                                                      |
| `VF_PASSWORD`        |   ✅    | Dein Vereinsflieger-Passwort (im Klartext – wird lokal vor dem Versand per MD5 gehasht, siehe unten).  |
| `VF_APPKEY`          |   ✅    | Dein persönlicher AppKey aus *Einstellungen → REST Interface*.                                         |
| `VF_CID`             |   –     | Vereinsnummer, nur nötig, wenn dein Benutzer in mehreren Vereinen existiert.                            |
| `VF_AUTH_SECRET`     |   –     | Aktueller Zwei-Faktor-Code, nur nötig, wenn 2FA für dein Konto aktiv ist.                               |
| `VF_BASE_URL`        |   –     | API-Basis-URL. Standard: `https://www.vereinsflieger.de`. Flightcenter-Kunden: `https://www.flightcenterplus.de`. |
| `VF_MCP_TRANSPORT`   |   –     | `stdio` (Standard), `streamable-http`, `http` oder `sse`.                                              |
| `VF_MCP_HOST`        |   –     | Host-Adresse bei HTTP-Transporten. Standard: `0.0.0.0`.                                                |
| `VF_MCP_PORT`        |   –     | Port bei HTTP-Transporten. Standard: `8000`.                                                           |

**Hinweis zur Anmeldung:** Der Server fordert bei Bedarf automatisch ein
Sitzungstoken an und meldet sich mit deinen Zugangsdaten an
(Abschnitte 2.1/2.2 der API-Spezifikation). Läuft die Sitzung ab, wird
automatisch neu angemeldet. Du musst dich um Tokens nicht selbst kümmern –
deshalb gibt es dafür auch keine eigenen Werkzeuge.

## Nutzung mit einem MCP-Client (z. B. Claude Desktop)

Beispielkonfiguration für einen Client, der den Server per stdio startet
(z. B. `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "vereinsflieger": {
      "command": "vereinsflieger-mcp",
      "env": {
        "VF_USERNAME": "dein-benutzername",
        "VF_PASSWORD": "dein-passwort",
        "VF_APPKEY": "dein-appkey"
      }
    }
  }
}
```

Alternativ mit Docker als `command`:

```json
{
  "mcpServers": {
    "vereinsflieger": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "--env-file", "/pfad/zu/.env", "vereinsflieger-mcp"]
    }
  }
}
```

Läuft der Server per HTTP (siehe oben), kann er stattdessen über die URL
`http://localhost:8000/mcp` als "remote MCP server" eingebunden werden.

## Verfügbare Werkzeuge

Alle Werkzeugnamen beginnen mit `vereinsflieger_`, um Namenskonflikte mit
anderen MCP-Servern zu vermeiden. Die Spaltenangabe verweist auf den
jeweiligen Abschnitt der REST-API-Spezifikation.

### Anmeldung (Abschnitt 2)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_get_current_user` | 2.4 | Stammdaten des angemeldeten Benutzers abrufen. |

### Flugdatenerfassung (Abschnitt 3)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_create_flight` | 3.1 | Neuen Flug anlegen. |
| `vereinsflieger_update_flight` | 3.2 | Bestehenden Flug bearbeiten. |
| `vereinsflieger_delete_flight` | 3.3 | Flug löschen. |
| `vereinsflieger_join_tow_flights` | 3.4 | Segelflug und Schleppflug zu einem F-Schlepp verbinden. |
| `vereinsflieger_get_flight` | 3.5 | Einen einzelnen Flug auslesen. |
| `vereinsflieger_list_flights_today` | 3.6 | Alle heutigen Flüge auflisten. |
| `vereinsflieger_list_flights_by_date` | 3.7 | Alle Flüge eines bestimmten Tages auflisten. |
| `vereinsflieger_list_flights_by_plane` | 3.8 | Letzte Flüge eines Luftfahrzeugs auflisten. |
| `vereinsflieger_list_my_flights` | 3.9 | Eigene letzten Flüge auflisten (als Pilot und als FI). |
| `vereinsflieger_list_flights_by_user` | 3.10 | Letzte Flüge einer bestimmten Person auflisten. |
| `vereinsflieger_list_modified_flights` | 3.11 | Zuletzt geänderte Flüge auflisten. |
| `vereinsflieger_list_flights_by_daterange` | 3.12 | Alle Flüge für einen Zeitraum auflisten. |

### Kalender und Termine (Abschnitt 4.1–4.6)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_list_public_calendar` | 4.1 | Öffentlichen Kalender auslesen (keine Anmeldung nötig). |
| `vereinsflieger_list_my_calendar` | 4.2 | Eigenen Kalender (ICS-Einstellung) auslesen. |
| `vereinsflieger_list_appointments` | 4.3 | Vereinstermine für einen Zeitraum auslesen. |
| `vereinsflieger_create_appointment` | 4.4 | Neuen Termin anlegen. |
| `vereinsflieger_update_appointment` | 4.5 | Bestehenden Termin bearbeiten. |
| `vereinsflieger_delete_appointment` | 4.6 | Termin löschen. |

### Mitglieder (Abschnitt 5)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_list_members` | 5.1 | Vollständige Mitgliederliste auslesen (benötigt das Recht 'Mitgliederdaten bearbeiten'). |

### Reservierungen (Abschnitt 6)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_list_active_reservations` | 6.1 | Aktuelle Reservierungen auslesen. |

### Instandhaltung (Abschnitt 7)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_get_airplane_maintenance` | 7.1 | Aktuelle Zellenzeiten (Motorzeit, Flugzeit, Landungen, Schleppstarts) eines Luftfahrzeugs auslesen. |

### Finanzen – Buchungen (Abschnitt 8)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_create_booking` | 8.1 | Neue Buchung anlegen (erfordert Buchhaltungsmodus Version 2). |
| `vereinsflieger_update_booking` | 8.2 | Bestehende Buchung bearbeiten. |
| `vereinsflieger_get_booking` | 8.3 | Einzelne Buchung auslesen. |
| `vereinsflieger_list_bookings_today` | 8.4 | Buchungen mit heutigem Buchungsdatum auflisten. |
| `vereinsflieger_list_bookings_by_year` | 8.5 | Buchungen eines Jahres auflisten. |
| `vereinsflieger_list_bookings_by_daterange` | 8.6 | Buchungen für einen Zeitraum auflisten. |

### Arbeitsstunden (Abschnitt 9)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_list_workhours` | 9.1 | Arbeitsstunden für einen Zeitraum auslesen. |
| `vereinsflieger_create_workhours` | 9.2 | Neuen Arbeitsstunden-Datensatz anlegen. |
| `vereinsflieger_list_workhour_categories` | 9.3 | Arbeitsstundenkategorien auslesen. |

### Allgemeiner Verkauf (Abschnitt 10)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_list_articles` | 10.1 | Artikelliste auslesen. |
| `vereinsflieger_list_sales_by_daterange` | 10.2 | Verkäufe für einen Zeitraum auflisten. |
| `vereinsflieger_list_sales_modified` | 10.3 | Zuletzt geänderte Verkäufe auflisten. |
| `vereinsflieger_list_sales_by_date` | 10.4 | Verkäufe für ein bestimmtes Leistungsdatum auflisten. |
| `vereinsflieger_list_sales_today` | 10.5 | Heutige Verkäufe auflisten. |
| `vereinsflieger_create_sale` | 10.6 | Neuen Verkauf anlegen. |

### Datensicherung (Abschnitt 11)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_get_backup` | 11.1 | Aktuelle Datensicherungsdatei (ZIP) abrufen. |

### Gutscheine (Abschnitt 12)

| Werkzeug | API-Abschnitt | Beschreibung |
|---|---|---|
| `vereinsflieger_list_vouchers` | 12.1 | Gutscheinliste auslesen. |
| `vereinsflieger_create_voucher` | 12.2 | Neuen Gutschein anlegen. |

## Wichtige Hinweise zur Vereinsflieger-API

- **Rate-Limit**: Vereinsflieger begrenzt die Nutzung auf **500 Anfragen pro
  Tag je AppKey** (alle Aufrufe zusammengerechnet, unabhängig vom Endpunkt).
- **Keine kommerzielle Nutzung**: Laut Spezifikation ist die kommerzielle
  Nutzung der Schnittstelle grundsätzlich untersagt.
- **Passwort-Übertragung**: Die API verlangt das Passwort MD5-gehasht. Dieser
  Server übernimmt das Hashing automatisch – das Klartext-Passwort verlässt
  deine Umgebung nur verschlüsselt über HTTPS in gehashter Form. MD5 ist
  kein modernes Hash-Verfahren, sondern eine Vorgabe der Vereinsflieger-API
  selbst; die eigentliche Absicherung erfolgt über HTTPS.
- **UTC-Zeiten**: Start- und Landezeiten werden von der API in UTC erwartet
  bzw. geliefert.

## Testen

Es gibt drei sinnvolle Teststufen – von "läuft der Code?" bis "funktioniert
das echte Konto?".

### 1. Automatisierte Tests (keine Zugangsdaten nötig)

```bash
pip install -e ".[dev]"
pytest
```

Die Tests verwenden einen simulierten HTTP-Transport (`httpx.MockTransport`)
und benötigen daher keine echten Vereinsflieger-Zugangsdaten.

### 2. Werkzeug-Katalog prüfen (keine Zugangsdaten nötig)

Prüft, ob der Server startet und alle Werkzeuge mit korrekten Schemas
registriert sind – ohne dass eine Anmeldung bei Vereinsflieger stattfindet:

```bash
pip install .
fastmcp list --command "vereinsflieger-mcp"
```

(`fastmcp` kommt mit der `fastmcp`-Abhängigkeit automatisch mit; falls der
Befehl nicht gefunden wird, zusätzlich `pip install fastmcp` ausführen.)

### 3. Echter Funktionstest mit deinem Vereinsflieger-Konto

Zuerst `.env` anlegen (siehe [Konfiguration](#konfiguration)) und laden:

```bash
cp .env.example .env   # Zugangsdaten eintragen
set -a && source .env && set +a
```

Einzelnes Werkzeug aufrufen, z. B. den eigenen Benutzer abrufen:

```bash
fastmcp call --command "vereinsflieger-mcp" --target vereinsflieger_get_current_user
```

Oder mit Parametern, z. B. die letzten 5 eigenen Flüge:

```bash
fastmcp call --command "vereinsflieger-mcp" --target vereinsflieger_list_my_flights count=5
```

Bei falscher oder fehlender Konfiguration liefert der Server eine klare
deutsche Fehlermeldung statt eines Absturzes (z. B. "Umgebungsvariable
VF_USERNAME ist nicht gesetzt...").

Für eine interaktive Oberfläche eignet sich der offizielle
[MCP Inspector](https://github.com/modelcontextprotocol/inspector):

```bash
npx @modelcontextprotocol/inspector vereinsflieger-mcp
```

Dort lassen sich alle 40 Werkzeuge einzeln mit beliebigen Parametern
aufrufen und die JSON-Antworten direkt einsehen.

### 4. Im echten MCP-Client (z. B. Claude Desktop)

Siehe [Nutzung mit einem MCP-Client](#nutzung-mit-einem-mcp-client-zb-claude-desktop)
weiter oben – dort direkt mit dem Assistenten in natürlicher Sprache testen.

## Entwicklung

Projektstruktur:

```
src/vereinsflieger_mcp/
  config.py    # Konfiguration aus Umgebungsvariablen
  client.py    # HTTP-Client inkl. Session-/Token-Verwaltung
  server.py    # FastMCP-Server mit allen Werkzeug-Definitionen
  __main__.py  # CLI-Einstiegspunkt (vereinsflieger-mcp)
tests/         # Unit-Tests
```

## Lizenz

Dieses Projekt steht unter der [Apache License 2.0](LICENSE).

Die REST-API selbst gehört Vereinsflieger.de (Anne-Frank-Straße 5, 35428
Langgöns, info@vereinsflieger.de). Für Fragen zur API selbst wende dich
bitte direkt an Vereinsflieger.de.
