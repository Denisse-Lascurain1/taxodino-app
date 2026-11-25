"""Pruebas del script seed contra un PostgreSQL real (marcadas `db`)."""

from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select, text

from alembic import command
from app.models import Curiosidad, Dinosaurio, Imagen, RegistroFosil
from scripts.seed import cargar
from tests.conftest import URL_PRUEBAS
from tests.test_migraciones import config_alembic  # noqa: F401  (fixture reutilizada)

pytestmark = pytest.mark.db

DATOS = Path(__file__).resolve().parent / "datos_seed"


def contar(conexion, modelo) -> int:
    return conexion.execute(select(func.count()).select_from(modelo)).scalar_one()


def test_seed_carga_y_es_idempotente(config_alembic) -> None:  # noqa: F811
    command.downgrade(config_alembic, "base")
    command.upgrade(config_alembic, "head")
    motor = create_engine(URL_PRUEBAS)
    try:
        with motor.begin() as conexion:
            conteos = cargar(conexion, DATOS)
        assert conteos["dinosaurios"] == 8

        # Segunda carga: no duplica nada.
        with motor.begin() as conexion:
            cargar(conexion, DATOS)
        with motor.connect() as conexion:
            assert contar(conexion, Dinosaurio) == 8
            assert contar(conexion, Imagen) == 2
            assert contar(conexion, Curiosidad) == 1
            assert contar(conexion, RegistroFosil) == 7

            trex = conexion.execute(
                select(Dinosaurio).where(Dinosaurio.nombre_cientifico == "Tyrannosaurus")
            ).one()
            assert trex.grupo == "teropodo"
            assert trex.altura_m == 3.6
            assert trex.embedding is None

            arch = conexion.execute(
                select(Dinosaurio).where(Dinosaurio.nombre_cientifico == "Archaeopteryx")
            ).one()
            # Campos sin dato quedan vacíos (no se inventan).
            assert arch.dieta_id is None and arch.altura_m is None
            assert arch.fuentes["pbdb_id"]["fuente"] == "Paleobiology Database"

            # Latitud negativa (hemisferio sur) se conserva.
            lat = conexion.execute(
                text("SELECT lat FROM registros_fosiles WHERE paleodb_id = 2")
            ).scalar()
            assert lat == -45.5
            # Registro sin país queda con pais_id NULL.
            sin_pais = conexion.execute(
                text("SELECT pais_id FROM registros_fosiles WHERE paleodb_id = 3")
            ).scalar()
            assert sin_pais is None
    finally:
        motor.dispose()


def test_seed_podar_borra_solo_los_ausentes(config_alembic) -> None:  # noqa: F811
    command.downgrade(config_alembic, "base")
    command.upgrade(config_alembic, "head")
    motor = create_engine(URL_PRUEBAS)
    try:
        with motor.begin() as conexion:
            cargar(conexion, DATOS)
            conexion.execute(
                text(
                    "INSERT INTO dinosaurios (nombre, nombre_cientifico) VALUES ('Viejo', 'Viejo')"
                )
            )
        # Sin --podar no se borra nada.
        with motor.begin() as conexion:
            assert cargar(conexion, DATOS)["podados"] == 0
        with motor.begin() as conexion:
            assert cargar(conexion, DATOS, podar=True)["podados"] == 1
        with motor.connect() as conexion:
            assert contar(conexion, Dinosaurio) == 8
            assert contar(conexion, RegistroFosil) == 7
    finally:
        motor.dispose()
