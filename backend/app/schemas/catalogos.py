"""Esquemas de los catálogos (filtros, cuestionario y mapa) y de los créditos."""

from pydantic import BaseModel


class GrupoSalida(BaseModel):
    valor: str
    nombre: str
    silueta: str
    dinosaurios: int


class PeriodoSalida(BaseModel):
    nombre: str
    inicio_ma: float | None
    fin_ma: float | None
    dinosaurios: int


class DietaSalida(BaseModel):
    nombre: str
    dinosaurios: int


class PaisSalida(BaseModel):
    iso: str
    nombre: str
    continente: str | None
    lat: float | None
    lng: float | None
    dinosaurios: int
    registros: int


class FuenteCredito(BaseModel):
    nombre: str
    url: str
    licencia: str
    uso: str


class LicenciaImagenes(BaseModel):
    licencia: str
    imagenes: int


class Creditos(BaseModel):
    fuentes: list[FuenteCredito]
    licencias_imagenes: list[LicenciaImagenes]
    descripciones: int
    nota: str
