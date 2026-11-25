"""Punto de entrada de la API de Taxodino."""

import logging

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import auth, catalogos, dinosaurios, perfil, recomendaciones, salud, senales
from app.core.config import obtener_configuracion, validar_configuracion
from app.core.errores import registrar_manejadores

PREFIJO_API = "/v1"  # ADR-0014: versionado de la API


def crear_app() -> FastAPI:
    """Crea y configura la aplicación FastAPI. No arranca si la configuración es insegura."""
    config = obtener_configuracion()
    validar_configuracion(config)
    logging.basicConfig(level=logging.INFO)

    app = FastAPI(
        title="Taxodino API",
        version=__version__,
        description=(
            "API de la app educativa de dinosaurios Taxodino. Todas las rutas van bajo /v1."
        ),
    )
    # CORS restringido a los orígenes configurados en CORS_ORIGINS.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.lista_cors,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    registrar_manejadores(app)

    v1 = APIRouter(prefix=PREFIJO_API)
    for modulo in (salud, auth, dinosaurios, catalogos, perfil, senales, recomendaciones):
        v1.include_router(modulo.router)
    app.include_router(v1)
    # /health también fuera de /v1: lo usa Render como chequeo de salud (ADR-0014).
    app.include_router(salud.router, include_in_schema=False)
    return app


app = crear_app()
