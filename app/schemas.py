"""Modelos Pydantic v2 del contrato de API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationInfo, field_validator

TShirtSize = Literal["XS", "S", "M", "L", "XL", "XXL"]
TSHIRT_SIZES: tuple[str, ...] = ("XS", "S", "M", "L", "XL", "XXL")


class UnknownDepartmentError(ValueError):
    """El departamento no existe en ``event.json``."""


def check_department(value: str, valid_ids: list[str] | tuple[str, ...] | set[str]) -> str:
    """Devuelve el id normalizado o lanza ``UnknownDepartmentError``."""
    normalized = value.strip().lower()
    if normalized not in set(valid_ids):
        raise UnknownDepartmentError(
            f"Departamento desconocido '{value}'. Válidos: {', '.join(valid_ids)}"
        )
    return normalized


class RegistrationIn(BaseModel):
    """Cuerpo de ``POST /api/registrations``.

    La pertenencia de ``department`` a ``event.json`` se comprueba si se pasa
    ``context={"departments": [...]}`` a ``model_validate``; el endpoint lo
    comprueba además explícitamente.
    """

    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    department: str = Field(min_length=1, max_length=40)
    attends_bbq: bool = False
    attends_paintball: bool = False
    dietary: str | None = Field(default=None, max_length=200)
    tshirt_size: TShirtSize
    plus_one: bool = False
    brings_board_game: bool = False

    @field_validator("full_name")
    @classmethod
    def _collapse_spaces(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("tshirt_size", mode="before")
    @classmethod
    def _upper_size(cls, v: object) -> object:
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator("dietary")
    @classmethod
    def _empty_dietary(cls, v: str | None) -> str | None:
        return v or None

    @field_validator("department")
    @classmethod
    def _department(cls, v: str, info: ValidationInfo) -> str:
        ctx = info.context or {}
        valid = ctx.get("departments")
        if valid is None:
            return v.lower()
        return check_department(v, valid)


class RegistrationOut(BaseModel):
    """Respuesta 201 y elementos del listado de admin."""

    id: int
    full_name: str
    email: str
    department: str
    attends_bbq: bool
    attends_paintball: bool
    dietary: str | None
    tshirt_size: str
    plus_one: bool
    brings_board_game: bool
    created_at: str
    welcome_message: str


class Stats(BaseModel):
    total: int
    by_department: dict[str, int]
    paintball: int
    bbq: int
    plus_ones: int
    board_games: int
