"""Panel de administración en ``/admin``: listado de inscritos con login por sesión.

Las credenciales salen de ``ADMIN_USER`` / ``ADMIN_PASSWORD`` (ver ``.env.example``);
si falta alguna, todas las rutas del panel responden 404.
"""

from __future__ import annotations

import csv
import hmac
import io
import os
import secrets
from collections.abc import Callable
from datetime import datetime, tzinfo
from functools import wraps
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from . import db, repository
from .config import Settings, load_event_config

bp = Blueprint("admin", __name__, url_prefix="/admin")

SESSION_KEY = "admin_user"
CSRF_KEY = "admin_csrf"
# Nombre de fichero, no un secreto (falso positivo de ruff/bandit).
SECRET_KEY_FILE = ".secret_key"  # noqa: S105  # nosec B105

try:
    LOCAL_TZ: tzinfo | None = ZoneInfo("Europe/Madrid")
except ZoneInfoNotFoundError:  # sin base de datos de zonas horarias: se muestra UTC
    LOCAL_TZ = None

# Columnas del CSV: (cabecera, clave del registro).
CSV_COLUMNS: tuple[tuple[str, str], ...] = (
    ("id", "id"),
    ("nombre", "full_name"),
    ("email", "email"),
    ("departamento", "department"),
    ("barbacoa", "attends_bbq"),
    ("paintball", "attends_paintball"),
    ("dieta", "dietary"),
    ("talla", "tshirt_size"),
    ("acompañante", "plus_one"),
    ("juego_de_mesa", "brings_board_game"),
    ("pagado", "paid"),
    ("fecha_registro", "created_at"),
)


def resolve_secret_key(settings: Settings) -> str:
    """``SECRET_KEY`` del entorno o, si falta, una clave guardada en ``DATA_DIR``.

    Persistirla en el volumen hace que todos los workers de gunicorn compartan
    la misma clave y que las sesiones sobrevivan a reinicios.
    """
    if settings.secret_key:
        return settings.secret_key
    path = Path(settings.data_dir) / SECRET_KEY_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return path.read_text(encoding="utf-8").strip()
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        key = secrets.token_hex(32)
        fh.write(key)
    return key


def _settings() -> Settings:
    return current_app.config["SETTINGS"]


def _check_credentials(user: str, password: str) -> bool:
    s = _settings()
    # Se comparan ambos campos siempre para no filtrar cuál falló por tiempo.
    ok_user = hmac.compare_digest(user.encode("utf-8"), (s.admin_user or "").encode("utf-8"))
    ok_pass = hmac.compare_digest(
        password.encode("utf-8"), (s.admin_password or "").encode("utf-8")
    )
    return ok_user and ok_pass


def _csrf_token() -> str:
    if CSRF_KEY not in session:
        session[CSRF_KEY] = secrets.token_urlsafe(32)
    return session[CSRF_KEY]


def _check_csrf() -> None:
    sent = request.form.get("csrf_token", "")
    expected = session.get(CSRF_KEY, "")
    if not expected or not hmac.compare_digest(sent.encode("utf-8"), expected.encode("utf-8")):
        abort(400)


def login_required[F: Callable[..., Any]](view: F) -> F:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if session.get(SESSION_KEY) != _settings().admin_user:
            return redirect(url_for("admin.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


@bp.before_request
def _panel_enabled() -> None:
    if not _settings().admin_enabled:
        abort(404)


@bp.after_request
def _no_cache(resp: Response) -> Response:
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp


@bp.app_context_processor
def _inject_csrf() -> dict[str, Any]:
    return {"csrf_token": _csrf_token} if request.blueprint == "admin" else {}


# --- filtros ---------------------------------------------------------------------


def _departments() -> dict[str, str]:
    """id -> nombre visible, según ``event.json`` (vacío si no se puede leer)."""
    try:
        event = load_event_config(_settings().event_config)
    except (OSError, ValueError):
        return {}
    return {d["id"]: d.get("name", d["id"]) for d in event.get("departments", []) if "id" in d}


def _filters() -> dict[str, Any]:
    flags = tuple(f for f in request.args.getlist("f") if f in repository.ADMIN_FLAG_FILTERS)
    return {
        "query": request.args.get("q", "").strip()[:100],
        "department": request.args.get("dept", "").strip()[:40],
        "flags": flags,
    }


def _rows(filters: dict[str, Any]) -> list[dict[str, Any]]:
    with db.connection(_settings().db_path) as conn:
        return repository.search_registrations(conn, **filters)


def _csv_cell(value: Any) -> Any:
    """Evita inyección de fórmulas al abrir el CSV en Excel."""
    if isinstance(value, bool):
        return "sí" if value else "no"
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return "" if value is None else value


def _local_time(iso: str) -> str:
    """``2026-10-20T19:44:17+00:00`` -> ``20/10/2026 21:44`` en hora de Madrid."""
    try:
        dt = datetime.fromisoformat(iso)
    except ValueError:
        return iso
    if dt.tzinfo is not None and LOCAL_TZ is not None:
        dt = dt.astimezone(LOCAL_TZ)
    return dt.strftime("%d/%m/%Y %H:%M")


# --- rutas -------------------------------------------------------------------------


@bp.route("/login", methods=["GET", "POST"])
def login() -> Any:
    error = None
    if request.method == "POST":
        _check_csrf()
        user = request.form.get("username", "")
        password = request.form.get("password", "")
        if _check_credentials(user, password):
            session.clear()
            session.permanent = True
            session[SESSION_KEY] = _settings().admin_user
            target = request.args.get("next", "")
            # Solo redirecciones internas al propio panel.
            if not target.startswith("/admin") or target.startswith("//"):
                target = url_for("admin.index")
            return redirect(target)
        error = "Usuario o contraseña incorrectos"
    return render_template("admin/login.html", error=error), 401 if error else 200


@bp.post("/logout")
def logout() -> Any:
    _check_csrf()
    session.clear()
    return redirect(url_for("admin.login"))


@bp.get("")
@bp.get("/")
@login_required
def index() -> Any:
    filters = _filters()
    rows = _rows(filters)
    with db.connection(_settings().db_path) as conn:
        stats = repository.get_stats(conn)
        stats["paid"] = repository.count_paid(conn)
    departments = _departments()
    for row in rows:
        row["department_name"] = departments.get(row["department"], row["department"])
        row["created_local"] = _local_time(row["created_at"])
    return render_template(
        "admin/panel.html",
        rows=rows,
        stats=stats,
        departments=departments,
        filters=filters,
        flag_labels={
            "bbq": "Barbacoa",
            "paintball": "Paintball",
            "plus_one": "Acompañante",
            "board_game": "Juego de mesa",
            "paid": "Pagado",
            "unpaid": "Pendiente de pago",
        },
        is_filtered=bool(filters["query"] or filters["department"] or filters["flags"]),
    )


@bp.post("/registrations/<int:reg_id>/paid")
@login_required
def toggle_paid(reg_id: int) -> Any:
    """Interruptor 0/1 de pago; vuelve al listado con los mismos filtros."""
    _check_csrf()
    paid = request.form.get("paid") == "1"
    with db.connection(_settings().db_path) as conn:
        if not repository.set_paid(conn, reg_id, paid):
            abort(404)
    target = request.form.get("next", "")
    if not target.startswith("/admin") or target.startswith("//"):
        target = url_for("admin.index")
    return redirect(target)


@bp.get("/export.csv")
@login_required
def export_csv() -> Response:
    rows = _rows(_filters())
    buf = io.StringIO()
    # ``;`` y BOM para que Excel en español lo abra con columnas y tildes bien.
    writer = csv.writer(buf, delimiter=";")
    writer.writerow([header for header, _ in CSV_COLUMNS])
    for row in rows:
        writer.writerow([_csv_cell(row.get(key)) for _, key in CSV_COLUMNS])
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    return Response(
        "﻿" + buf.getvalue(),
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="inscritos-{stamp}.csv"'},
    )
