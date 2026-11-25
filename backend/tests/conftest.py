"""Configuración común de pytest.

Las pruebas marcadas `db` necesitan un PostgreSQL con pgvector en TEST_DATABASE_URL
(variable de entorno o del .env de la raíz). En CI es un contenedor (ADR-0006); en local, la rama
`test` de Neon. Si no está definida, se saltan.

Esas pruebas BORRAN el esquema: si TEST_DATABASE_URL apunta al mismo endpoint de Neon que
DATABASE_URL o DATABASE_URL_DIRECTA, la sesión de pruebas se detiene sin tocar nada.
"""

import os
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

RAIZ = Path(__file__).resolve().parents[2]


def _leer_env(nombre: str) -> str:
    """Valor de la variable en el entorno o, si no está, en el .env de la raíz."""
    if os.environ.get(nombre):
        return os.environ[nombre]
    archivo = RAIZ / ".env"
    if archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith(f"{nombre}="):
                return linea.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _endpoint(url: str) -> tuple[str, str]:
    """(endpoint sin '-pooler', base de datos) para comparar URLs sin depender del pooler."""
    u = make_url(url)
    return (u.host or "").split(".")[0].replace("-pooler", ""), u.database or ""


URL_PRUEBAS = _leer_env("TEST_DATABASE_URL")


def pytest_configure(config: pytest.Config) -> None:
    if not URL_PRUEBAS:
        return
    for protegida in ("DATABASE_URL", "DATABASE_URL_DIRECTA"):
        valor = _leer_env(protegida)
        if valor and _endpoint(valor) == _endpoint(URL_PRUEBAS):
            pytest.exit(
                f"TEST_DATABASE_URL apunta a la misma base que {protegida}: "
                "las pruebas `db` borran el esquema. Usa una rama de Neon solo para pruebas.",
                returncode=2,
            )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if URL_PRUEBAS:
        return
    saltar = pytest.mark.skip(reason="TEST_DATABASE_URL no está definida")
    for item in items:
        if "db" in item.keywords:
            item.add_marker(saltar)
