"""Entorno de Alembic.

Usa la conexión DIRECTA de Neon (DATABASE_URL_DIRECTA) con el driver psycopg 3:
    postgresql+psycopg://usuario:password@host/db?sslmode=require
La conexión pooled (DATABASE_URL) es solo para la app.
"""

from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app.core.config import obtener_configuracion

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

url = obtener_configuracion().database_url_directa
if not url:
    raise RuntimeError("Falta DATABASE_URL_DIRECTA en el .env (ver .env.example).")
if not url.startswith("postgresql+psycopg://"):
    raise RuntimeError("DATABASE_URL_DIRECTA debe empezar con postgresql+psycopg://")
# configparser interpreta '%': se escapa antes de guardarla.
config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))

# Los modelos llegan en la v0.2.0; entonces aquí irá Base.metadata.
target_metadata = None


def ejecutar_offline() -> None:
    """Genera el SQL de las migraciones sin conectarse a la base."""
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def ejecutar_online() -> None:
    """Aplica las migraciones conectándose a la base."""
    motor = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with motor.connect() as conexion:
        context.configure(connection=conexion, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    ejecutar_offline()
else:
    ejecutar_online()
