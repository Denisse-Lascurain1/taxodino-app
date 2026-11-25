"""Rutas del catálogo y de las señales sobre un dinosaurio: /v1/dinosaurios/..."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.core.dependencias import SesionDB, UsuarioActual, UsuarioOpcional
from app.models import Grupo, TipoInteraccion
from app.schemas.comunes import Error, Pagina
from app.schemas.dinosaurios import DinosaurioDetalle, DinosaurioResumen, ResultadoBusqueda
from app.services import catalogo, senales

router = APIRouter(prefix="/dinosaurios", tags=["dinosaurios"])

CACHE_PUBLICO = "public, max-age=3600"
IdDinosaurio = Annotated[int, Path(ge=1)]


@router.get("", summary="Listar dinosaurios")
def listar(
    response: Response,
    sesion: SesionDB,
    pagina: Annotated[int, Query(ge=1)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=50)] = 20,
    grupo: Grupo | None = None,
    periodo: Annotated[str | None, Query(max_length=60)] = None,
    dieta: Annotated[str | None, Query(max_length=40)] = None,
    pais: Annotated[str | None, Query(min_length=2, max_length=2)] = None,
    continente: Annotated[str | None, Query(max_length=40)] = None,
    orden: catalogo.Orden = "nombre",
) -> Pagina[DinosaurioResumen]:
    """Todos los dinosaurios, con filtros opcionales.

    La ficha completa es solo un indicador: no filtra (ADR-0010).
    """
    elementos, total = catalogo.listar(
        sesion,
        pagina=pagina,
        por_pagina=por_pagina,
        grupo=grupo.value if grupo else None,
        periodo=periodo,
        dieta=dieta,
        pais=pais,
        continente=continente,
        orden=orden,
    )
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return Pagina(elementos=elementos, total=total, pagina=pagina, por_pagina=por_pagina)


# IMPORTANTE: /buscar se declara ANTES que /{dinosaurio_id}; si no, "buscar" se intentaría leer
# como id (hay una prueba de esto).
@router.get("/buscar", summary="Buscar por nombre (tolera errores de ortografía)")
def buscar(
    response: Response, sesion: SesionDB, q: Annotated[str, Query(min_length=2, max_length=50)]
) -> list[ResultadoBusqueda]:
    response.headers["Cache-Control"] = CACHE_PUBLICO
    return catalogo.buscar(sesion, q.strip())


@router.get(
    "/{dinosaurio_id}",
    responses={404: {"model": Error}, 401: {"model": Error}},
    summary="Ficha de un dinosaurio",
)
def detalle(
    dinosaurio_id: IdDinosaurio, response: Response, sesion: SesionDB, usuario: UsuarioOpcional
) -> DinosaurioDetalle:
    """Con sesión iniciada incluye `mi_estado` (favorito, me gusta, no me interesa)."""
    response.headers["Cache-Control"] = "private, no-store" if usuario else CACHE_PUBLICO
    return catalogo.detalle(sesion, dinosaurio_id, usuario)


@router.put(
    "/{dinosaurio_id}/me-gusta",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": Error}, 404: {"model": Error}},
    summary="Marcar «me gusta»",
)
def poner_me_gusta(dinosaurio_id: IdDinosaurio, usuario: UsuarioActual, sesion: SesionDB) -> None:
    """Quita «no me interesa» si estaba marcado."""
    senales.marcar(sesion, usuario, dinosaurio_id, TipoInteraccion.ME_GUSTA)


@router.delete(
    "/{dinosaurio_id}/me-gusta",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": Error}, 404: {"model": Error}},
    summary="Quitar «me gusta»",
)
def quitar_me_gusta(dinosaurio_id: IdDinosaurio, usuario: UsuarioActual, sesion: SesionDB) -> None:
    senales.desmarcar(sesion, usuario, dinosaurio_id, TipoInteraccion.ME_GUSTA)


@router.put(
    "/{dinosaurio_id}/no-me-interesa",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": Error}, 404: {"model": Error}},
    summary="Marcar «no me interesa»",
)
def poner_no_me_interesa(
    dinosaurio_id: IdDinosaurio, usuario: UsuarioActual, sesion: SesionDB
) -> None:
    """Quita «me gusta» y «favorito» si estaban marcados."""
    senales.marcar(sesion, usuario, dinosaurio_id, TipoInteraccion.NO_ME_INTERESA)


@router.delete(
    "/{dinosaurio_id}/no-me-interesa",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={401: {"model": Error}, 404: {"model": Error}},
    summary="Quitar «no me interesa»",
)
def quitar_no_me_interesa(
    dinosaurio_id: IdDinosaurio, usuario: UsuarioActual, sesion: SesionDB
) -> None:
    senales.desmarcar(sesion, usuario, dinosaurio_id, TipoInteraccion.NO_ME_INTERESA)
