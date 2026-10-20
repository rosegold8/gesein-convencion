"""Configuración leída de variables de entorno."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
DEFAULT_EVENT_CONFIG = PROJECT_ROOT / "config" / "event.json"
DEFAULT_STATIC_DIR = APP_DIR / "static"
DB_FILENAME = "gesein.db"


@dataclass(frozen=True)
class Settings:
    """Ajustes de la aplicación.

    - ``DATA_DIR``: carpeta donde vive la BD SQLite (por defecto ``./data``).
    - ``EVENT_CONFIG``: ruta a ``event.json`` (por defecto ``config/event.json``).
    - ``ADMIN_TOKEN``: token para ``GET /api/registrations``; vacío = admin deshabilitado.
    - ``ADMIN_USER`` / ``ADMIN_PASSWORD``: acceso al panel ``/admin``; vacíos = panel deshabilitado.
    - ``SECRET_KEY``: firma de la cookie de sesión; vacío = se genera y guarda en ``DATA_DIR``.
    - ``STATIC_DIR``: carpeta del frontend estático (por defecto ``app/static``).
    """

    data_dir: Path = field(default_factory=lambda: Path("data"))
    event_config: Path = DEFAULT_EVENT_CONFIG
    admin_token: str | None = None
    admin_user: str | None = None
    admin_password: str | None = None
    secret_key: str | None = None
    static_dir: Path = DEFAULT_STATIC_DIR

    @property
    def db_path(self) -> Path:
        return self.data_dir / DB_FILENAME

    @property
    def admin_enabled(self) -> bool:
        return bool(self.admin_user and self.admin_password)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Settings":
        env = dict(os.environ if env is None else env)
        def _opt(name: str) -> str | None:
            return (env.get(name) or "").strip() or None

        return cls(
            data_dir=Path(env.get("DATA_DIR") or "data"),
            event_config=Path(env.get("EVENT_CONFIG") or DEFAULT_EVENT_CONFIG),
            admin_token=_opt("ADMIN_TOKEN"),
            admin_user=_opt("ADMIN_USER"),
            admin_password=_opt("ADMIN_PASSWORD"),
            secret_key=_opt("SECRET_KEY"),
            static_dir=Path(env.get("STATIC_DIR") or DEFAULT_STATIC_DIR),
        )


def load_event_config(path: Path) -> dict[str, Any]:
    """Lee y parsea ``event.json``."""
    with Path(path).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def department_ids(event: dict[str, Any]) -> list[str]:
    """Ids de departamento definidos en ``event.json`` (en orden)."""
    return [d["id"] for d in event.get("departments", []) if "id" in d]
