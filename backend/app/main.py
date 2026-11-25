"""Punto de entrada de la API de Taxodino."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import salud
from app.core.config import obtener_configuracion


def crear_app() -> FastAPI:
    """Crea y configura la aplicación FastAPI."""
    config = obtener_configuracion()
    app = FastAPI(
        title="Taxodino API",
        version=__version__,
        description="API de la app educativa de dinosaurios Taxodino.",
    )
    # CORS restringido a los orígenes configurados en CORS_ORIGINS.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.lista_cors,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(salud.router)
    return app


app = crear_app()
