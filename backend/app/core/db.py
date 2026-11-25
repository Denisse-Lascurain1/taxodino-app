"""Conexión a la base de datos para la app (conexión pooled de Neon)."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import obtener_configuracion


@lru_cache
def obtener_motor() -> Engine:
    """Crea el motor una sola vez. Usa DATABASE_URL (pooled)."""
    url = obtener_configuracion().database_url
    if not url:
        raise RuntimeError("Falta DATABASE_URL en el .env (ver .env.example).")
    return create_engine(
        url,
        pool_pre_ping=True,  # Neon suspende el cómputo: verifica la conexión antes de usarla.
        pool_size=5,
        max_overflow=5,
        # El pooler de Neon (PgBouncer en modo transacción) no admite bien sentencias preparadas.
        connect_args={"prepare_threshold": None},
    )


@lru_cache
def _fabrica_sesiones() -> sessionmaker[Session]:
    return sessionmaker(bind=obtener_motor(), expire_on_commit=False)


def obtener_sesion() -> Iterator[Session]:
    """Dependencia de FastAPI: abre una sesión por petición y la cierra al terminar."""
    with _fabrica_sesiones()() as sesion:
        yield sesion
