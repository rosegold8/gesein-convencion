"""Acceso a SQLite (stdlib, sin ORM)."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS registrations (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name         TEXT    NOT NULL,
    email             TEXT    NOT NULL UNIQUE,  -- siempre en minúsculas
    department        TEXT    NOT NULL,
    attends_bbq       INTEGER NOT NULL DEFAULT 0,
    attends_paintball INTEGER NOT NULL DEFAULT 0,
    dietary           TEXT,
    tshirt_size       TEXT    NOT NULL,
    plus_one          INTEGER NOT NULL DEFAULT 0,
    brings_board_game INTEGER NOT NULL DEFAULT 0,
    welcome_message   TEXT    NOT NULL DEFAULT '',
    created_at        TEXT    NOT NULL,
    CHECK (email = lower(email))
);
CREATE INDEX IF NOT EXISTS idx_registrations_department ON registrations(department);

-- Una fila por inscrito para llevar el control de pagos.
--   id               -> llave primaria (PK): identifica cada fila de ESTA tabla.
--   registration_id  -> llave foránea (FK): apunta al id de registrations.
--   UNIQUE           -> cada inscrito tiene como mucho una fila de pago (relación 1 a 1).
--   ON DELETE CASCADE-> si se borra el inscrito, se borra también su fila de pago.
CREATE TABLE IF NOT EXISTS payments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_id INTEGER NOT NULL UNIQUE
                    REFERENCES registrations(id) ON DELETE CASCADE,
    full_name       TEXT    NOT NULL,
    email           TEXT    NOT NULL,
    paid            INTEGER NOT NULL DEFAULT 0 CHECK (paid IN (0, 1))
);
"""

# Crea la fila de pago (paid = 0) de los inscritos que aún no la tengan.
BACKFILL_PAYMENTS = """
INSERT INTO payments (registration_id, full_name, email, paid)
SELECT id, full_name, email, 0 FROM registrations
WHERE id NOT IN (SELECT registration_id FROM payments)
"""

# Columnas añadidas después de la primera versión: (nombre, definición).
# init_db las añade a bases de datos existentes sin tocar los registros.
MIGRATIONS: tuple[tuple[str, str], ...] = (("brings_board_game", "INTEGER NOT NULL DEFAULT 0"),)


def connect(db_path: Path | str) -> sqlite3.Connection:
    """Abre una conexión nueva con ``Row`` como fábrica de filas."""
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path | str) -> None:
    """Crea la carpeta y el esquema si no existen (idempotente)."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    try:
        # DELETE (no WAL): la BD vive en una carpeta de Windows compartida con Docker, donde WAL falla.
        conn.execute("PRAGMA journal_mode = DELETE")
        conn.executescript(SCHEMA)
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(registrations)")}
        for name, definition in MIGRATIONS:
            if name not in existing:
                conn.execute(f"ALTER TABLE registrations ADD COLUMN {name} {definition}")
        conn.execute(BACKFILL_PAYMENTS)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def connection(db_path: Path | str) -> Iterator[sqlite3.Connection]:
    """Conexión de vida corta (una por petición)."""
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()
