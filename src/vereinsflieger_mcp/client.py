"""HTTP-Client für die Vereinsflieger REST-API inklusive Session-Handling.

Die Vereinsflieger-API verlangt pro Sitzung zunächst ein `accesstoken`
(Abschnitt 2.1 der REST-API-Spezifikation) und darauf aufbauend eine
Anmeldung mit Benutzername/Passwort (Abschnitt 2.2). Dieser Client kapselt
diesen Ablauf, hält das Token für nachfolgende Aufrufe vor und meldet sich
bei einer abgelaufenen Sitzung transparent neu an.
"""

from __future__ import annotations

import hashlib
from typing import Any

import httpx

from .config import VereinsfliegerConfig

_AUTH_ACCESSTOKEN_PATH = "/interface/rest/auth/accesstoken"
_AUTH_SIGNIN_PATH = "/interface/rest/auth/signin"
_AUTH_SIGNOUT_PATH = "/interface/rest/auth/signout/{accesstoken}"


class VereinsfliegerAuthError(RuntimeError):
    """Die Anmeldung bei Vereinsflieger ist fehlgeschlagen."""


class VereinsfliegerAPIError(RuntimeError):
    """Die Vereinsflieger-API hat einen Fehler zurückgegeben."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class VereinsfliegerClient:
    """Verwaltet das Session-Token und führt HTTP-Aufrufe gegen die API aus."""

    def __init__(self, config: VereinsfliegerConfig) -> None:
        self._config = config
        self._http = httpx.AsyncClient(base_url=config.base_url, timeout=30.0)
        self._accesstoken: str | None = None

    async def aclose(self) -> None:
        """Meldet die Sitzung ab (falls vorhanden) und schließt den HTTP-Client."""
        token, self._accesstoken = self._accesstoken, None
        if token:
            try:
                await self._http.delete(_AUTH_SIGNOUT_PATH.format(accesstoken=token))
            except httpx.HTTPError:
                pass
        await self._http.aclose()

    async def _login(self) -> str:
        """Fordert ein Accesstoken an und meldet den konfigurierten Benutzer an."""
        resp = await self._http.get(_AUTH_ACCESSTOKEN_PATH)
        resp.raise_for_status()
        accesstoken = resp.json().get("accesstoken")
        if not accesstoken:
            raise VereinsfliegerAuthError("Vereinsflieger hat kein accesstoken zurückgegeben.")

        payload: dict[str, Any] = {
            "accesstoken": accesstoken,
            "username": self._config.username,
            "password": hashlib.md5(self._config.password.encode("utf-8")).hexdigest(),
            "appkey": self._config.appkey,
        }
        if self._config.cid is not None:
            payload["cid"] = self._config.cid
        if self._config.auth_secret:
            payload["auth_secret"] = self._config.auth_secret

        resp = await self._http.post(_AUTH_SIGNIN_PATH, data=payload)
        if resp.status_code == 403:
            details: dict[str, Any] = {}
            try:
                details = resp.json()
            except ValueError:
                pass
            if details.get("need_2fa"):
                raise VereinsfliegerAuthError(
                    "Für dieses Konto ist die Zwei-Faktor-Authentifizierung aktiv. "
                    "Bitte den aktuellen Code über die Umgebungsvariable VF_AUTH_SECRET bereitstellen."
                )
            raise VereinsfliegerAuthError(
                f"Anmeldung bei Vereinsflieger fehlgeschlagen: {details.get('error', resp.text)}"
            )
        resp.raise_for_status()

        self._accesstoken = accesstoken
        return accesstoken

    async def _ensure_token(self) -> str:
        if self._accesstoken is None:
            await self._login()
        assert self._accesstoken is not None
        return self._accesstoken

    async def call(self, method: str, path: str, params: dict[str, Any] | None = None) -> Any:
        """Führt einen authentifizierten Aufruf gegen die Vereinsflieger-API aus.

        Bei abgelaufener Sitzung (HTTP 401) wird automatisch einmal neu
        angemeldet und der Aufruf wiederholt.
        """
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        for attempt in range(2):
            token = await self._ensure_token()
            clean_params["accesstoken"] = token
            request_kwargs: dict[str, Any] = (
                {"params": clean_params} if method == "GET" else {"data": clean_params}
            )
            resp = await self._http.request(method, path, **request_kwargs)

            if resp.status_code == 401 and attempt == 0:
                self._accesstoken = None
                continue

            return self._parse_response(resp, method, path)

        raise VereinsfliegerAPIError(
            f"Anfrage an {method} {path} ist auch nach erneuter Anmeldung nicht autorisiert.",
            status_code=401,
        )

    async def call_public(self, path: str, params: dict[str, Any]) -> Any:
        """Führt einen nicht authentifizierten Aufruf aus (z. B. öffentlicher Kalender)."""
        clean_params = {k: v for k, v in params.items() if v is not None}
        resp = await self._http.post(path, data=clean_params)
        return self._parse_response(resp, "POST", path)

    async def call_binary(self, method: str, path: str) -> bytes:
        """Führt einen authentifizierten Aufruf aus, dessen Antwort eine Binärdatei ist
        (z. B. die Datensicherungs-ZIP-Datei, Abschnitt 11.1)."""
        for attempt in range(2):
            token = await self._ensure_token()
            resp = await self._http.request(method, path, params={"accesstoken": token})

            if resp.status_code == 401 and attempt == 0:
                self._accesstoken = None
                continue

            if resp.status_code >= 400:
                raise VereinsfliegerAPIError(
                    f"Vereinsflieger-API-Fehler {resp.status_code} bei {method} {path}: {resp.text}",
                    status_code=resp.status_code,
                )
            return resp.content

        raise VereinsfliegerAPIError(
            f"Anfrage an {method} {path} ist auch nach erneuter Anmeldung nicht autorisiert.",
            status_code=401,
        )

    @staticmethod
    def _parse_response(resp: httpx.Response, method: str, path: str) -> Any:
        if resp.status_code >= 400:
            raise VereinsfliegerAPIError(
                f"Vereinsflieger-API-Fehler {resp.status_code} bei {method} {path}: {resp.text}",
                status_code=resp.status_code,
            )
        if not resp.content:
            return None
        try:
            return resp.json()
        except ValueError:
            return resp.text


_client: VereinsfliegerClient | None = None


def get_client() -> VereinsfliegerClient:
    """Liefert den (lazy erzeugten) globalen Vereinsflieger-Client."""
    global _client
    if _client is None:
        _client = VereinsfliegerClient(VereinsfliegerConfig.from_env())
    return _client


async def close_client() -> None:
    """Schließt den globalen Client, falls er erzeugt wurde (Aufräumen beim Beenden)."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
