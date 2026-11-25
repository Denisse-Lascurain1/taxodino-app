"""Pruebas de la migración contra un PostgreSQL real (marcadas `db`)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from alembic import command
from tests.conftest import URL_PRUEBAS

pytestmark = pytest.mark.db

RAIZ_BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def config_alembic(monkeypatch: pytest.MonkeyPatch) -> Config:
    # alembic/env.py lee DATABASE_URL_DIRECTA: la apuntamos a la base de pruebas.
    monkeypatch.setenv("DATABASE_URL_DIRECTA", URL_PRUEBAS)
    from app.core.config import obtener_configuracion

    obtener_configuracion.cache_clear()
    config = Config(str(RAIZ_BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(RAIZ_BACKEND / "alembic"))
    return config


@pytest.fixture
def motor() -> Iterator[Engine]:
    motor = create_engine(URL_PRUEBAS)
    yield motor
    motor.dispose()


def test_upgrade_downgrade_upgrade(config_alembic: Config, motor: Engine) -> None:
    command.upgrade(config_alembic, "head")
    tablas = set(inspect(motor).get_table_names())
    assert {"dinosaurios", "usuarios", "interacciones", "modelos", "recomendaciones"} <= tablas

    with motor.connect() as conexion:
        extensiones = {r[0] for r in conexion.execute(text("SELECT extname FROM pg_extension"))}
        assert {"vector", "pg_trgm"} <= extensiones
        indices = {i["name"] for i in inspect(conexion).get_indexes("dinosaurios")}
        assert "ix_dinosaurios_nombre_trgm" in indices
        assert "ix_dinosaurios_nombre_cientifico_trgm" in indices

    command.downgrade(config_alembic, "base")
    assert set(inspect(motor).get_table_names()) <= {"alembic_version"}

    command.upgrade(config_alembic, "head")
    assert "dinosaurios" in inspect(motor).get_table_names()


def test_restricciones_basicas(config_alembic: Config, motor: Engine) -> None:
    command.upgrade(config_alembic, "head")
    with motor.begin() as conexion:
        conexion.execute(text("DELETE FROM dinosaurios WHERE nombre_cientifico = 'Prueba'"))
        conexion.execute(
            text(
                "INSERT INTO dinosaurios (nombre, nombre_cientifico, grupo) VALUES (:n, :n, 'ave')"
            ),
            {"n": "Prueba"},
        )
        # El grupo solo admite valores fijos.
        with pytest.raises(IntegrityError, match="ck_dinosaurios_grupo"):
            with conexion.begin_nested():
                conexion.execute(
                    text(
                        "INSERT INTO dinosaurios (nombre, nombre_cientifico, grupo) "
                        "VALUES ('X', 'X', 'pterosaurio')"
                    )
                )
        # Búsqueda tolerante a errores con pg_trgm.
        similares = conexion.execute(
            text("SELECT nombre FROM dinosaurios WHERE nombre % 'Prueva'")
        ).all()
        assert similares
        conexion.execute(text("DELETE FROM dinosaurios WHERE nombre_cientifico = 'Prueba'"))


def test_preferencias_solo_admiten_tipos_del_cuestionario(
    config_alembic: Config, motor: Engine
) -> None:
    command.upgrade(config_alembic, "head")
    with motor.begin() as conexion:
        conexion.execute(text("DELETE FROM usuarios WHERE username = 'prueba_pref'"))
        usuario_id = conexion.execute(
            text(
                "INSERT INTO usuarios (nombre, username, email, password_hash) "
                "VALUES ('Prueba', 'prueba_pref', 'prueba_pref@ejemplo.com', 'x') RETURNING id"
            )
        ).scalar_one()
        for tipo in ("dieta", "periodo", "grupo", "region"):
            conexion.execute(
                text("INSERT INTO preferencias_usuario VALUES (:u, :t, 'valor')"),
                {"u": usuario_id, "t": tipo},
            )
        # "tamaño" ya no es una pregunta del cuestionario (ADR-0009).
        with pytest.raises(IntegrityError, match="ck_preferencias_usuario_tipo_preferencia"):
            with conexion.begin_nested():
                conexion.execute(
                    text("INSERT INTO preferencias_usuario VALUES (:u, 'tamano', 'grande')"),
                    {"u": usuario_id},
                )
        # Borrado de cuenta: las preferencias se van en cascada.
        conexion.execute(text("DELETE FROM usuarios WHERE id = :u"), {"u": usuario_id})
        restantes = conexion.execute(
            text("SELECT count(*) FROM preferencias_usuario WHERE usuario_id = :u"),
            {"u": usuario_id},
        ).scalar_one()
        assert restantes == 0
