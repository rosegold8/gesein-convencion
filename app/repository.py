"""Operaciones sobre la tabla ``registrations``."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from typing import Any

from .schemas import RegistrationIn

_BOOL_FIELDS = ("attends_bbq", "attends_paintball", "plus_one", "brings_board_game")


class DuplicateEmailError(Exception):
    """Ya existe un registro con ese email (case-insensitive)."""


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    for key in _BOOL_FIELDS:
        data[key] = bool(data[key])
    return data


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def create_registration(
    conn: sqlite3.Connection,
    reg: RegistrationIn,
    welcome_message: str = "",
    created_at: str | None = None,
) -> dict[str, Any]:
    """Inserta un registro. Lanza ``DuplicateEmailError`` si el email existe."""
    params = {
        "full_name": reg.full_name,
        "email": reg.email.lower(),
        "department": reg.department,
        "attends_bbq": int(reg.attends_bbq),
        "attends_paintball": int(reg.attends_paintball),
        "dietary": reg.dietary,
        "tshirt_size": reg.tshirt_size,
        "plus_one": int(reg.plus_one),
        "brings_board_game": int(reg.brings_board_game),
        "welcome_message": welcome_message,
        "created_at": created_at or _now_iso(),
    }
    try:
        cur = conn.execute(
            """
            INSERT INTO registrations (full_name, email, department, attends_bbq,
                attends_paintball, dietary, tshirt_size, plus_one, brings_board_game,
                welcome_message, created_at)
            VALUES (:full_name, :email, :department, :attends_bbq, :attends_paintball,
                :dietary, :tshirt_size, :plus_one, :brings_board_game,
                :welcome_message, :created_at)
            """,
            params,
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        if "UNIQUE" in str(exc).upper():
            raise DuplicateEmailError(reg.email) from exc
        raise
    created = get_registration(conn, int(cur.lastrowid))
    if created is None:
        raise RuntimeError(f"No se pudo leer la inscripción recién creada (id={cur.lastrowid})")
    return created


def get_registration(conn: sqlite3.Connection, reg_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM registrations WHERE id = ?", (reg_id,)).fetchone()
    return _row_to_dict(row) if row else None


def get_by_email(conn: sqlite3.Connection, email: str) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT * FROM registrations WHERE email = ?", (email.strip().lower(),)
    ).fetchone()
    return _row_to_dict(row) if row else None


def email_exists(conn: sqlite3.Connection, email: str) -> bool:
    return get_by_email(conn, email) is not None


def list_registrations(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM registrations ORDER BY id").fetchall()
    return [_row_to_dict(r) for r in rows]


# Filtros sí/no del panel de admin: clave del query string -> columna.
ADMIN_FLAG_FILTERS: dict[str, str] = {
    "bbq": "attends_bbq",
    "paintball": "attends_paintball",
    "plus_one": "plus_one",
    "board_game": "brings_board_game",
}


def search_registrations(
    conn: sqlite3.Connection,
    query: str = "",
    department: str = "",
    flags: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Listado filtrado, más recientes primero.

    ``query`` busca en nombre y email (sin distinguir mayúsculas); ``flags``
    son claves de ``ADMIN_FLAG_FILTERS`` que deben estar a sí.
    """
    where: list[str] = []
    params: list[Any] = []
    query = query.strip().lower()
    if query:
        like = "%" + query.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
        where.append("(lower(full_name) LIKE ? ESCAPE '!' OR email LIKE ? ESCAPE '!')")
        params += [like, like]
    if department:
        where.append("department = ?")
        params.append(department)
    for flag in flags:
        column = ADMIN_FLAG_FILTERS.get(flag)
        if column:
            where.append(f"{column} = 1")
    sql = "SELECT * FROM registrations"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY created_at DESC, id DESC"
    return [_row_to_dict(r) for r in conn.execute(sql, params).fetchall()]


def delete_registration(conn: sqlite3.Connection, reg_id: int) -> bool:
    cur = conn.execute("DELETE FROM registrations WHERE id = ?", (reg_id,))
    conn.commit()
    return cur.rowcount > 0


def get_stats(conn: sqlite3.Connection, department_ids: list[str] | None = None) -> dict[str, Any]:
    """Estadísticas agregadas, sin datos personales.

    ``by_department`` incluye todos los ``department_ids`` (con 0 si no hay
    registros) más cualquier otro departamento presente en la BD.
    """
    totals = conn.execute(
        """
        SELECT COUNT(*)                            AS total,
               COALESCE(SUM(attends_paintball), 0) AS paintball,
               COALESCE(SUM(attends_bbq), 0)       AS bbq,
               COALESCE(SUM(plus_one), 0)          AS plus_ones,
               COALESCE(SUM(brings_board_game), 0) AS board_games
        FROM registrations
        """
    ).fetchone()
    by_department: dict[str, int] = {d: 0 for d in (department_ids or [])}
    for row in conn.execute(
        "SELECT department, COUNT(*) AS n FROM registrations GROUP BY department ORDER BY department"
    ):
        by_department[row["department"]] = row["n"]
    return {
        "total": totals["total"],
        "by_department": by_department,
        "paintball": totals["paintball"],
        "bbq": totals["bbq"],
        "plus_ones": totals["plus_ones"],
        "board_games": totals["board_games"],
    }
