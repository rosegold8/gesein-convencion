"""Aplicación FastAPI: API + frontend estático."""

from __future__ import annotations

import secrets
import sqlite3
from collections.abc import Iterator
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, db, repository
from .assistant import WelcomeGenerator, get_default_generator
from .config import Settings, department_ids, load_event_config
from .ics import build_ics
from .schemas import RegistrationIn, RegistrationOut, Stats, UnknownDepartmentError, check_department


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_event(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Lee ``event.json`` en cada petición (editable sin reiniciar)."""
    try:
        return load_event_config(settings.event_config)
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configuración del evento no disponible",
        ) from exc


def get_conn(settings: Settings = Depends(get_settings)) -> Iterator[sqlite3.Connection]:
    with db.connection(settings.db_path) as conn:
        yield conn


def get_generator(request: Request) -> WelcomeGenerator:
    return request.app.state.welcome_generator


def require_admin(
    settings: Settings = Depends(get_settings),
    x_admin_token: str | None = Header(default=None),
) -> None:
    expected = settings.admin_token
    if not expected or not x_admin_token or not secrets.compare_digest(
        x_admin_token.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acceso denegado")


def create_app(
    settings: Settings | None = None,
    welcome_generator: WelcomeGenerator | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    db.init_db(settings.db_path)

    app = FastAPI(
        title="GESEIN Fest 2026 API",
        version=__version__,
        description="API de registro de la convención GESEIN Fest 2026 (deploy --final 2026).",
    )
    app.state.settings = settings
    app.state.welcome_generator = welcome_generator or get_default_generator()

    @app.get("/api/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/event", tags=["event"])
    def event(event_cfg: dict[str, Any] = Depends(get_event)) -> dict[str, Any]:
        return event_cfg

    @app.post(
        "/api/registrations",
        status_code=status.HTTP_201_CREATED,
        response_model=RegistrationOut,
        tags=["registrations"],
        responses={409: {"description": "Email ya registrado"}},
    )
    def create_registration(
        payload: RegistrationIn,
        event_cfg: dict[str, Any] = Depends(get_event),
        conn: sqlite3.Connection = Depends(get_conn),
        generator: WelcomeGenerator = Depends(get_generator),
    ) -> dict[str, Any]:
        try:
            dept = check_department(payload.department, department_ids(event_cfg))
        except UnknownDepartmentError as exc:
            raise RequestValidationError(
                [
                    {
                        "type": "value_error",
                        "loc": ("body", "department"),
                        "msg": str(exc),
                        "input": payload.department,
                    }
                ]
            ) from exc
        reg = payload.model_copy(update={"department": dept})
        if repository.email_exists(conn, reg.email):
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Este email ya está registrado")
        welcome = generator.generate(reg)
        try:
            return repository.create_registration(conn, reg, welcome_message=welcome)
        except repository.DuplicateEmailError as exc:  # carrera entre peticiones
            raise HTTPException(
                status.HTTP_409_CONFLICT, detail="Este email ya está registrado"
            ) from exc

    @app.get(
        "/api/registrations",
        response_model=list[RegistrationOut],
        tags=["registrations"],
        dependencies=[Depends(require_admin)],
    )
    def list_registrations(conn: sqlite3.Connection = Depends(get_conn)) -> list[dict[str, Any]]:
        return repository.list_registrations(conn)

    @app.get("/api/stats", response_model=Stats, tags=["registrations"])
    def stats(
        event_cfg: dict[str, Any] = Depends(get_event),
        conn: sqlite3.Connection = Depends(get_conn),
    ) -> dict[str, Any]:
        return repository.get_stats(conn, department_ids(event_cfg))

    @app.get("/api/calendar.ics", tags=["event"])
    def calendar(event_cfg: dict[str, Any] = Depends(get_event)) -> Response:
        return Response(
            content=build_ics(event_cfg),
            media_type="text/calendar; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="gesein-fest-2026.ics"'},
        )

    @app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   include_in_schema=False)
    def api_not_found(path: str) -> JSONResponse:
        return JSONResponse({"detail": "No encontrado"}, status_code=404)

    # El frontend estático se monta al final para no tapar las rutas /api.
    if settings.static_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="static")

    return app


app = create_app()
