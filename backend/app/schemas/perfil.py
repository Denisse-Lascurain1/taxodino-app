"""Esquemas de perfil, gustos y borrado de cuenta."""

from pydantic import BaseModel, Field, model_validator

from app.schemas.auth import PasswordNueva, Username
from app.schemas.comunes import Entrada

MAX_VALORES_POR_TIPO = 5
Valores = list[str]


class PerfilActualizar(Entrada):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    username: Username | None = None

    @model_validator(mode="after")
    def al_menos_uno(self) -> "PerfilActualizar":
        if self.nombre is None and self.username is None:
            raise ValueError("Envía al menos un campo para actualizar.")
        return self


class CambioContrasena(Entrada):
    actual: str = Field(min_length=1, max_length=256)
    nueva: PasswordNueva


class BorrarCuenta(Entrada):
    password: str = Field(min_length=1, max_length=256)


def _sin_repetidos(valores: list[str]) -> list[str]:
    return list(dict.fromkeys(v.strip() for v in valores if v.strip()))


class Gustos(Entrada):
    """Respuestas del cuestionario (ADR-0009). Cada lista admite hasta 5 valores."""

    dieta: Valores = Field(default_factory=list, max_length=MAX_VALORES_POR_TIPO)
    periodo: Valores = Field(default_factory=list, max_length=MAX_VALORES_POR_TIPO)
    grupo: Valores = Field(default_factory=list, max_length=MAX_VALORES_POR_TIPO)
    region: Valores = Field(default_factory=list, max_length=MAX_VALORES_POR_TIPO)

    @model_validator(mode="after")
    def limpiar(self) -> "Gustos":
        for campo in ("dieta", "periodo", "grupo", "region"):
            setattr(self, campo, _sin_repetidos(getattr(self, campo)))
        return self


class GustosSalida(BaseModel):
    dieta: Valores
    periodo: Valores
    grupo: Valores
    region: Valores
