"""Ruta de salud: permite saber si el servidor está despierto."""

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__

router = APIRouter(tags=["salud"])


class EstadoServidor(BaseModel):
    """Respuesta de `/health`."""

    estado: str
    version: str


@router.get("/health", summary="Estado del servidor")
def health() -> EstadoServidor:
    """Responde `ok` si el servidor está funcionando. No toca la base de datos."""
    return EstadoServidor(estado="ok", version=__version__)
