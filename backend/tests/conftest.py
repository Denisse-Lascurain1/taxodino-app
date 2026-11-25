"""Configuración común de pytest.

Las pruebas marcadas `db` necesitan un PostgreSQL con pgvector en TEST_DATABASE_URL
(en CI es un contenedor; ver ADR-0006). Si no está definida, se saltan.
Nunca apuntes TEST_DATABASE_URL a las ramas dev o main de Neon: las pruebas borran el esquema.
"""

import os

import pytest

URL_PRUEBAS = os.environ.get("TEST_DATABASE_URL", "")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if URL_PRUEBAS:
        return
    saltar = pytest.mark.skip(reason="TEST_DATABASE_URL no está definida")
    for item in items:
        if "db" in item.keywords:
            item.add_marker(saltar)
