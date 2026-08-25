"""Konfiguration des Vereinsflieger-MCP-Servers über Umgebungsvariablen."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Wird ausgelöst, wenn eine erforderliche Konfiguration fehlt oder ungültig ist."""


@dataclass(frozen=True)
class VereinsfliegerConfig:
    """Zugangsdaten und Basis-URL für die Vereinsflieger REST-API."""

    base_url: str
    username: str
    password: str
    appkey: str
    cid: int | None = None
    auth_secret: str | None = None

    @classmethod
    def from_env(cls) -> "VereinsfliegerConfig":
        """Lädt die Konfiguration aus Umgebungsvariablen (siehe README.md)."""
        base_url = os.environ.get("VF_BASE_URL", "https://www.vereinsflieger.de").rstrip("/")
        username = _require_env("VF_USERNAME")
        password = _require_env("VF_PASSWORD")
        appkey = _require_env("VF_APPKEY")

        cid_raw = os.environ.get("VF_CID", "").strip()
        cid: int | None = None
        if cid_raw:
            try:
                cid = int(cid_raw)
            except ValueError as exc:
                raise ConfigError(
                    f"Umgebungsvariable VF_CID muss eine Zahl sein, ist aber '{cid_raw}'."
                ) from exc

        auth_secret = os.environ.get("VF_AUTH_SECRET", "").strip() or None

        return cls(
            base_url=base_url,
            username=username,
            password=password,
            appkey=appkey,
            cid=cid,
            auth_secret=auth_secret,
        )


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(
            f"Umgebungsvariable {name} ist nicht gesetzt. Siehe README.md, Abschnitt 'Konfiguration'."
        )
    return value
