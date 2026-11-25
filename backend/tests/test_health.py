"""Pruebas de la ruta /health."""

from fastapi.testclient import TestClient

from app import __version__
from app.main import app

cliente = TestClient(app)


def test_health_responde_ok() -> None:
    respuesta = cliente.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok", "version": __version__}


def test_health_no_requiere_autenticacion() -> None:
    # Sin encabezado Authorization también responde: es pública.
    respuesta = cliente.get("/health")
    assert "authorization" not in {k.lower() for k in respuesta.request.headers}
    assert respuesta.status_code == 200


def test_metodo_no_permitido() -> None:
    respuesta = cliente.post("/health")
    assert respuesta.status_code == 405
