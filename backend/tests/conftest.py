"""Configuración común de pytest.

Las pruebas marcadas `db` necesitan un PostgreSQL con pgvector en TEST_DATABASE_URL
(variable de entorno o del .env de la raíz). En CI es un contenedor (ADR-0006); en local, la rama
`test` de Neon. Si no está definida, se saltan.

Esas pruebas BORRAN el esquema: si TEST_DATABASE_URL apunta al mismo endpoint de Neon que
DATABASE_URL o DATABASE_URL_DIRECTA, la sesión de pruebas se detiene sin tocar nada.
"""

import os
from collections.abc import Iterator
from pathlib import Path

# Configuración de pruebas ANTES de importar la app (la app valida JWT_SECRET al arrancar).
os.environ.setdefault("JWT_SECRET", "secreto-solo-para-pruebas-" + "x" * 32)
os.environ["BCRYPT_COSTO"] = "4"  # rápido; producción usa 12
os.environ["EMAIL_PROVEEDOR"] = "consola"
os.environ["PROXIES_CONFIABLES"] = "0"
os.environ["URL_PUBLICA_API"] = "http://pruebas"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import Connection, Engine, make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
DATOS_SEED = Path(__file__).resolve().parent / "datos_seed"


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


# --- Fixtures de la API (pruebas `db`) --------------------------------------------------------


@pytest.fixture(scope="session")
def motor_pruebas() -> Iterator[Engine]:
    """Motor de la base de pruebas, migrada a la última versión."""
    from alembic.config import Config

    from alembic import command
    from app.core.config import obtener_configuracion

    anterior = os.environ.get("DATABASE_URL_DIRECTA")
    os.environ["DATABASE_URL_DIRECTA"] = URL_PRUEBAS
    obtener_configuracion.cache_clear()
    raiz_backend = Path(__file__).resolve().parents[1]
    config = Config(str(raiz_backend / "alembic.ini"))
    config.set_main_option("script_location", str(raiz_backend / "alembic"))
    command.upgrade(config, "head")
    # pre_ping: Neon cierra las conexiones inactivas; se descartan antes de usarlas.
    motor = create_engine(URL_PRUEBAS, pool_pre_ping=True)
    yield motor
    motor.dispose()
    if anterior is None:
        os.environ.pop("DATABASE_URL_DIRECTA", None)
    else:
        os.environ["DATABASE_URL_DIRECTA"] = anterior
    obtener_configuracion.cache_clear()


@pytest.fixture(scope="module")
def conexion_base(motor_pruebas: Engine) -> Iterator[Connection]:
    """Una conexión por archivo de pruebas, con la base vacía y el catálogo de prueba
    (tests/datos_seed) cargado dentro de una transacción que NUNCA se confirma.

    Es por módulo (no por sesión) para que la conexión se cierre antes de las pruebas de
    migración, que borran tablas y quedarían esperando sus bloqueos.
    """
    from scripts.seed import cargar

    con = motor_pruebas.connect()
    transaccion = con.begin()
    for tabla in ("usuarios", "dinosaurios", "paises", "periodos", "dietas", "modelos"):
        con.execute(text(f"DELETE FROM {tabla}"))  # noqa: S608 (nombres fijos)
    cargar(con, DATOS_SEED)
    yield con
    transaccion.rollback()
    con.close()


@pytest.fixture
def conexion(conexion_base: Connection) -> Iterator[Connection]:
    """Cada prueba corre en un SAVEPOINT que se revierte al terminar: no se ven entre sí."""
    punto = conexion_base.begin_nested()
    yield conexion_base
    if punto.is_active:
        punto.rollback()


@pytest.fixture
def sesion(conexion: Connection) -> Iterator[Session]:
    # Los commit() de los servicios solo liberan un SAVEPOINT: todo se revierte al final.
    s = Session(bind=conexion, join_transaction_mode="create_savepoint", expire_on_commit=False)
    yield s
    s.close()


class Buzon:
    """Enviador de correo de prueba: guarda los correos en lugar de enviarlos."""

    def __init__(self) -> None:
        self.correos = []

    def enviar(self, correo) -> None:  # noqa: ANN001
        self.correos.append(correo)

    def ultimo(self, para: str | None = None):  # noqa: ANN201
        lista = [c for c in self.correos if para is None or c.para == para]
        return lista[-1] if lista else None


@pytest.fixture
def buzon() -> Buzon:
    return Buzon()


@pytest.fixture
def cliente(sesion: Session, buzon: Buzon) -> Iterator[TestClient]:
    from app.core.correo import obtener_enviador
    from app.core.db import obtener_sesion
    from app.core.limite import limitador
    from app.main import app

    def sesion_prueba() -> Iterator[Session]:
        yield sesion

    app.dependency_overrides[obtener_sesion] = sesion_prueba
    app.dependency_overrides[obtener_enviador] = lambda: buzon
    limitador.reiniciar()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
    limitador.reiniciar()


PASSWORD = "dinosaurio123"


def registrar(cliente: TestClient, username: str, email: str | None = None) -> dict:
    respuesta = cliente.post(
        "/v1/auth/registro",
        json={
            "nombre": username.capitalize(),
            "username": username,
            "email": email or f"{username}@ejemplo.com",
            "password": PASSWORD,
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def iniciar_sesion(cliente: TestClient, identificador: str, password: str = PASSWORD) -> dict:
    respuesta = cliente.post(
        "/v1/auth/login", json={"identificador": identificador, "password": password}
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def cabecera(tokens: dict) -> dict:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.fixture
def ana(cliente: TestClient) -> dict:
    """Usuaria registrada con sesión iniciada: {"usuario", "tokens", "headers"}."""
    usuario = registrar(cliente, "ana")
    tokens = iniciar_sesion(cliente, "ana")
    return {"usuario": usuario, "tokens": tokens, "headers": cabecera(tokens)}


@pytest.fixture
def ids(sesion: Session) -> dict[str, int]:
    """nombre del dinosaurio → id en la base de prueba."""
    from sqlalchemy import select

    from app.models import Dinosaurio

    return dict(sesion.execute(select(Dinosaurio.nombre, Dinosaurio.id)).all())
