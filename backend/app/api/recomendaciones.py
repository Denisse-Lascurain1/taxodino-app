"""Recomendaciones "Según tus gustos" (ADR-0015): /v1/recomendaciones/segun-gustos."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.dependencias import SesionDB, UsuarioActual
from app.schemas.comunes import Error
from app.schemas.dinosaurios import Recomendacion, Recomendaciones
from app.schemas.perfil import Gustos
from app.services import catalogo, perfil, recomendaciones

router = APIRouter(prefix="/recomendaciones", tags=["recomendaciones"])
Limite = Annotated[int, Query(ge=1, le=recomendaciones.MAX_RECOMENDACIONES)]


def _salida(base: str, recomendados: list[recomendaciones.Recomendado]) -> Recomendaciones:
    return Recomendaciones(
        basado_en=base,
        elementos=[
            Recomendacion(
                **catalogo.resumen(r.dinosaurio), puntuacion=r.puntuacion, explicacion=r.explicacion
            )
            for r in recomendados
        ],
    )


@router.get(
    "/segun-gustos",
    responses={401: {"model": Error}},
    summary="Según tus gustos (con sesión)",
)
def segun_mis_gustos(
    usuario: UsuarioActual, sesion: SesionDB, response: Response, limite: Limite = 10
) -> Recomendaciones:
    """Usa los gustos guardados y excluye favoritos, me gusta y no me interesa. Sin cuestionario
    responde con dinosaurios de ficha completa (`basado_en: "fichas_completas"`)."""
    response.headers["Cache-Control"] = "private, no-store"
    gustos = Gustos(**perfil.obtener_gustos(sesion, usuario).model_dump())
    excluir = recomendaciones.ids_excluidos(sesion, usuario)
    base, recomendados = recomendaciones.recomendar_por_gustos(sesion, gustos, excluir, limite)
    return _salida(base, recomendados)


@router.post(
    "/segun-gustos",
    responses={422: {"model": Error}},
    summary="Según tus gustos (invitados: gustos guardados en el teléfono)",
)
def segun_gustos_invitado(
    gustos: Gustos, sesion: SesionDB, response: Response, limite: Limite = 10
) -> Recomendaciones:
    """Para quien usa la app sin cuenta: recibe el cuestionario guardado en el teléfono. No guarda
    nada; los valores se validan contra los catálogos."""
    response.headers["Cache-Control"] = "no-store"
    perfil.validar_gustos(sesion, gustos)
    base, recomendados = recomendaciones.recomendar_por_gustos(sesion, gustos, limite=limite)
    return _salida(base, recomendados)
