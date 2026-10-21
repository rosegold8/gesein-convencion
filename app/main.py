"""Aplicación Flask: API JSON en ``/api`` + frontend estático en ``/``."""

from __future__ import annotations

import secrets
import sqlite3
from datetime import timedelta
from pathlib import Path
from typing import Any

from flask import Flask, Response, current_app, g, jsonify, request, send_from_directory
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException, NotFound

from . import __version__, admin, db, repository
from .assistant import WelcomeGenerator, get_default_generator
from .config import Settings, department_ids, load_event_config
from .ics import build_ics
from .schemas import (
    RegistrationIn,
    RegistrationOut,
    Stats,
    UnknownDepartmentError,
    check_department,
)

DUPLICATE_MSG = "Este email ya está registrado"


class APIError(Exception):
    """Error HTTP con cuerpo JSON ``{"detail": ...}`` (mismo formato que FastAPI)."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _json(data: Any, status: int = 200) -> Response:
    resp = jsonify(data)
    resp.status_code = status
    return resp


def _validation_detail(exc: ValidationError) -> list[dict[str, Any]]:
    """Convierte un ``ValidationError`` de Pydantic al ``detail`` estilo FastAPI."""
    return [
        {
            "type": err["type"],
            "loc": ["body", *err["loc"]],
            "msg": err["msg"],
            "input": err.get("input"),
        }
        for err in exc.errors(include_url=False, include_context=False)
    ]


# --- "dependencias" por petición ------------------------------------------------


def _settings() -> Settings:
    return current_app.config["SETTINGS"]


def get_event() -> dict[str, Any]:
    """Lee ``event.json`` en cada petición (editable sin reiniciar)."""
    try:
        return load_event_config(_settings().event_config)
    except (OSError, ValueError) as exc:
        raise APIError(503, "Configuración del evento no disponible") from exc


def get_conn() -> sqlite3.Connection:
    """Conexión SQLite de vida corta, una por petición (se cierra en el teardown)."""
    if "db_conn" not in g:
        g.db_conn = db.connect(_settings().db_path)
    return g.db_conn


def _close_conn(_exc: BaseException | None = None) -> None:
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def require_admin() -> None:
    expected = _settings().admin_token
    token = request.headers.get("X-Admin-Token")
    if (
        not expected
        or not token
        or not secrets.compare_digest(token.encode("utf-8"), expected.encode("utf-8"))
    ):
        raise APIError(403, "Acceso denegado")


# --- OpenAPI mínima ----------------------------------------------------------------


def _openapi() -> dict[str, Any]:
    ref = "#/components/schemas/{}".format
    detail = {"description": "Error", "content": {"application/json": {}}}
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "GESEIN Fest 2026 API",
            "version": __version__,
            "description": "API de registro de la convención GESEIN Fest 2026 (deploy --final 2026).",
        },
        "paths": {
            "/api/health": {
                "get": {
                    "summary": "Estado del servicio",
                    "responses": {"200": {"description": "OK"}},
                }
            },
            "/api/event": {
                "get": {
                    "summary": "Datos del evento (config/event.json)",
                    "responses": {"200": {"description": "OK"}, "503": detail},
                }
            },
            "/api/registrations": {
                "post": {
                    "summary": "Alta de participante",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {"schema": {"$ref": ref("RegistrationIn")}}
                        },
                    },
                    "responses": {
                        "201": {
                            "description": "Registro creado",
                            "content": {
                                "application/json": {"schema": {"$ref": ref("RegistrationOut")}}
                            },
                        },
                        "409": {"description": "Email ya registrado"},
                        "422": {"description": "Error de validación"},
                    },
                },
                "get": {
                    "summary": "Listado completo (cabecera X-Admin-Token)",
                    "parameters": [
                        {
                            "name": "X-Admin-Token",
                            "in": "header",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {"$ref": ref("RegistrationOut")},
                                    }
                                }
                            },
                        },
                        "403": {"description": "Acceso denegado"},
                    },
                },
            },
            "/api/stats": {
                "get": {
                    "summary": "Totales sin datos personales",
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {"application/json": {"schema": {"$ref": ref("Stats")}}},
                        }
                    },
                }
            },
            "/api/calendar.ics": {
                "get": {
                    "summary": "Evento iCalendar",
                    "responses": {"200": {"description": "OK", "content": {"text/calendar": {}}}},
                }
            },
        },
        "components": {
            "schemas": {
                "RegistrationIn": RegistrationIn.model_json_schema(),
                "RegistrationOut": RegistrationOut.model_json_schema(),
                "Stats": Stats.model_json_schema(),
            }
        },
    }


# --- app factory -------------------------------------------------------------------


def create_app(
    settings: Settings | None = None,
    welcome_generator: WelcomeGenerator | None = None,
) -> Flask:
    settings = settings or Settings.from_env()
    db.init_db(settings.db_path)

    # El estático se sirve con rutas propias para no interferir con /api.
    app = Flask(__name__, static_folder=None)
    app.json.sort_keys = False  # type: ignore[attr-defined]
    app.json.ensure_ascii = False  # type: ignore[attr-defined]
    app.config["SETTINGS"] = settings
    app.extensions["welcome_generator"] = welcome_generator or get_default_generator()
    app.teardown_appcontext(_close_conn)
    app.config.update(
        SECRET_KEY=admin.resolve_secret_key(settings),
        SESSION_COOKIE_NAME="gesein_admin",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    app.register_blueprint(admin.bp)

    @app.errorhandler(APIError)
    def _api_error(exc: APIError) -> Response:
        return _json({"detail": exc.detail}, exc.status_code)

    @app.errorhandler(HTTPException)
    def _http_error(exc: HTTPException) -> Response | HTTPException:
        if request.path == "/api" or request.path.startswith("/api/"):
            detail = "No encontrado" if exc.code == 404 else exc.name
            return _json({"detail": detail}, exc.code or 500)
        return exc

    # --- API ---------------------------------------------------------------------

    @app.get("/api/health")
    def health() -> Response:
        return _json({"status": "ok"})

    @app.get("/api/openapi.json")
    def openapi() -> Response:
        return _json(_openapi())

    @app.get("/api/event")
    def event() -> Response:
        return _json(get_event())

    @app.post("/api/registrations")
    def create_registration() -> Response:
        event_cfg = get_event()
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            raise APIError(
                422,
                [
                    {
                        "type": "model_attributes_type",
                        "loc": ["body"],
                        "msg": "Input should be a valid dictionary or object to extract fields from",
                        "input": body,
                    }
                ],
            )
        try:
            payload = RegistrationIn.model_validate(body)
        except ValidationError as exc:
            raise APIError(422, _validation_detail(exc)) from exc
        try:
            dept = check_department(payload.department, department_ids(event_cfg))
        except UnknownDepartmentError as exc:
            raise APIError(
                422,
                [
                    {
                        "type": "value_error",
                        "loc": ["body", "department"],
                        "msg": str(exc),
                        "input": payload.department,
                    }
                ],
            ) from exc
        reg = payload.model_copy(update={"department": dept})
        conn = get_conn()
        if repository.email_exists(conn, reg.email):
            raise APIError(409, DUPLICATE_MSG)
        generator: WelcomeGenerator = current_app.extensions["welcome_generator"]
        welcome = generator.generate(reg)
        try:
            created = repository.create_registration(conn, reg, welcome_message=welcome)
        except repository.DuplicateEmailError as exc:  # carrera entre peticiones
            raise APIError(409, DUPLICATE_MSG) from exc
        return _json(RegistrationOut.model_validate(created).model_dump(), 201)

    @app.get("/api/registrations")
    def list_registrations() -> Response:
        require_admin()
        rows = repository.list_registrations(get_conn())
        return _json([RegistrationOut.model_validate(r).model_dump() for r in rows])

    @app.get("/api/stats")
    def stats() -> Response:
        event_cfg = get_event()
        data = repository.get_stats(get_conn(), department_ids(event_cfg))
        return _json(Stats.model_validate(data).model_dump())

    @app.get("/api/calendar.ics")
    def calendar() -> Response:
        return Response(
            build_ics(get_event()),
            content_type="text/calendar; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="gesein-fest-2026.ics"'},
        )

    @app.route("/api", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    @app.route("/api/<path:_path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def api_not_found(_path: str = "") -> Response:
        return _json({"detail": "No encontrado"}, 404)

    # --- frontend estático -------------------------------------------------------

    static_dir = Path(settings.static_dir).resolve()

    @app.get("/")
    @app.get("/<path:filename>")
    def static_files(filename: str = "") -> Response:
        if not static_dir.is_dir():
            raise NotFound()
        target = static_dir / filename
        if filename == "" or target.is_dir():
            filename = f"{filename.rstrip('/')}/index.html".lstrip("/")
        return send_from_directory(static_dir, filename)

    return app


app = create_app()
