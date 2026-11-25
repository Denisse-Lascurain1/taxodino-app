"""Esquemas compartidos por varias rutas."""

from pydantic import BaseModel, ConfigDict


class Entrada(BaseModel):
    """Base de los cuerpos de petición: rechaza campos desconocidos y recorta espacios."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Pagina[T](BaseModel):
    elementos: list[T]
    total: int
    pagina: int
    por_pagina: int


class Error(BaseModel):
    detalle: str
