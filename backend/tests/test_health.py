"""Pruebas de la ruta de salud."""

from fastapi.testclient import TestClient

from app import __version__
from app.main import app

cliente = TestClient(app)


def test_health_bajo_v1() -> None:
    respuesta = cliente.get("/v1/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok", "version": __version__}


def test_health_en_la_raiz_para_render() -> None:
    # Render usa /health como chequeo de salud (ADR-0014); no aparece en el OpenAPI.
    assert cliente.get("/health").status_code == 200
    assert "/health" not in app.openapi()["paths"]


def test_health_no_requiere_autenticacion() -> None:
    respuesta = cliente.get("/v1/health")
    assert "authorization" not in {k.lower() for k in respuesta.request.headers}
    assert respuesta.status_code == 200


def test_metodo_no_permitido_en_espanol() -> None:
    respuesta = cliente.post("/v1/health")
    assert respuesta.status_code == 405
    assert respuesta.json() == {"detalle": "Método no permitido."}


def test_ruta_inexistente_en_espanol() -> None:
    respuesta = cliente.get("/v1/no-existe")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detalle": "No encontrado."}


def test_todas_las_rutas_bajo_v1() -> None:
    assert all(ruta.startswith("/v1/") for ruta in app.openapi()["paths"])
