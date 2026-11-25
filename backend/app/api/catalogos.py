"""Catálogos para filtros, cuestionario y mapa, y créditos: /v1/catalogos/..., /v1/creditos."""

from fastapi import APIRouter, Response

from app.core.dependencias import SesionDB
from app.schemas.catalogos import Creditos, DietaSalida, GrupoSalida, PaisSalida, PeriodoSalida
from app.services import catalogo

router = APIRouter(tags=["catálogos"])
CACHE_PUBLICO = "public, max-age=3600"


@router.get("/catalogos/grupos", summary="Grupos (con su silueta y conteo)")
def grupos(response: Response, sesion: SesionDB) -> list[GrupoSalida]:
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return catalogo.grupos(sesion)


@router.get("/catalogos/periodos", summary="Periodos en orden cronológico")
def periodos(response: Response, sesion: SesionDB) -> list[PeriodoSalida]:
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return catalogo.periodos(sesion)


@router.get("/catalogos/dietas", summary="Dietas")
def dietas(response: Response, sesion: SesionDB) -> list[DietaSalida]:
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return catalogo.dietas(sesion)


@router.get("/catalogos/paises", summary="Países con hallazgos (para el mapa)")
def paises(response: Response, sesion: SesionDB) -> list[PaisSalida]:
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return catalogo.paises(sesion)


@router.get("/creditos", tags=["créditos"], summary="Fuentes y licencias de los datos")
def creditos(response: Response, sesion: SesionDB) -> Creditos:
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return catalogo.creditos(sesion)
