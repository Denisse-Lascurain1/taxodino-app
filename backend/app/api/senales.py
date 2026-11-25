"""Favoritos y eventos: /v1/favoritos/..., /v1/interacciones."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.core import limite as Lim
from app.core.dependencias import SesionDB, UsuarioActual
from app.models import TipoInteraccion
from app.schemas.comunes import Error, Pagina
from app.schemas.dinosaurios import DinosaurioResumen, InteraccionEntrada
from app.services import senales

router = APIRouter(tags=["señales"], responses={401: {"model": Error}})
IdDinosaurio = Annotated[int, Path(ge=1)]


@router.get("/favoritos", summary="Mis favoritos")
def favoritos(
    usuario: UsuarioActual,
    sesion: SesionDB,
    pagina: Annotated[int, Query(ge=1)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=50)] = 20,
) -> Pagina[DinosaurioResumen]:
    elementos, total = senales.listar_favoritos(sesion, usuario, pagina, por_pagina)
    return Pagina(elementos=elementos, total=total, pagina=pagina, por_pagina=por_pagina)


@router.put(
    "/favoritos/{dinosaurio_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": Error}},
    summary="Agregar a favoritos",
)
def agregar_favorito(dinosaurio_id: IdDinosaurio, usuario: UsuarioActual, sesion: SesionDB) -> None:
    """Idempotente. Quita «no me interesa» si estaba marcado."""
    senales.marcar(sesion, usuario, dinosaurio_id, TipoInteraccion.FAVORITO)


@router.delete(
    "/favoritos/{dinosaurio_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": Error}},
    summary="Quitar de favoritos",
)
def quitar_favorito(dinosaurio_id: IdDinosaurio, usuario: UsuarioActual, sesion: SesionDB) -> None:
    senales.desmarcar(sesion, usuario, dinosaurio_id, TipoInteraccion.FAVORITO)


@router.post(
    "/interacciones",
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": Error}, 429: {"model": Error}},
    summary="Registrar una vista o una búsqueda",
)
def registrar_interaccion(
    datos: InteraccionEntrada, usuario: UsuarioActual, sesion: SesionDB
) -> None:
    """Eventos que alimentan al recomendador (vista = 1, búsqueda = 2). Máximo 120 por minuto."""
    Lim.limitador.comprobar(f"interacciones:{usuario.id}", Lim.INTERACCIONES_POR_USUARIO)
    senales.registrar_evento(sesion, usuario, datos)
