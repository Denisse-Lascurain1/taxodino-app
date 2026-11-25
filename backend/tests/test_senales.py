"""Pruebas de favoritos, me gusta, no me interesa e interacciones."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Favorito, Interaccion
from tests.conftest import cabecera, iniciar_sesion, registrar

pytestmark = pytest.mark.db


def estado(cliente: TestClient, headers: dict, dino_id: int) -> dict:
    return cliente.get(f"/v1/dinosaurios/{dino_id}", headers=headers).json()["mi_estado"]


def contar(sesion: Session, modelo, **filtros) -> int:  # noqa: ANN001
    consulta = select(func.count()).select_from(modelo)
    for campo, valor in filtros.items():
        consulta = consulta.where(getattr(modelo, campo) == valor)
    return sesion.scalar(consulta)


# --- Favoritos --------------------------------------------------------------------------------


def test_favorito_idempotente(cliente: TestClient, sesion: Session, ana: dict, ids: dict) -> None:
    trex = ids["Tyrannosaurus"]
    for _ in range(2):
        assert cliente.put(f"/v1/favoritos/{trex}", headers=ana["headers"]).status_code == 204
    usuario_id = ana["usuario"]["id"]
    assert contar(sesion, Favorito, usuario_id=usuario_id) == 1
    assert contar(sesion, Interaccion, usuario_id=usuario_id, tipo="favorito") == 1

    lista = cliente.get("/v1/favoritos", headers=ana["headers"]).json()
    assert lista["total"] == 1 and lista["elementos"][0]["nombre"] == "Tyrannosaurus"

    for _ in range(2):
        assert cliente.delete(f"/v1/favoritos/{trex}", headers=ana["headers"]).status_code == 204
    assert contar(sesion, Favorito, usuario_id=usuario_id) == 0
    assert contar(sesion, Interaccion, usuario_id=usuario_id, tipo="favorito") == 0


def test_favoritos_paginados(cliente: TestClient, ana: dict, ids: dict) -> None:
    for nombre in ("Tyrannosaurus", "Triceratops", "Stegosaurus"):
        cliente.put(f"/v1/favoritos/{ids[nombre]}", headers=ana["headers"])
    r = cliente.get("/v1/favoritos", headers=ana["headers"], params={"por_pagina": 2}).json()
    assert r["total"] == 3 and len(r["elementos"]) == 2


def test_favorito_errores(cliente: TestClient, ana: dict, ids: dict) -> None:
    assert cliente.put("/v1/favoritos/999999", headers=ana["headers"]).status_code == 404
    assert cliente.put("/v1/favoritos/0", headers=ana["headers"]).status_code == 422
    assert cliente.put(f"/v1/favoritos/{ids['Triceratops']}").status_code == 401
    assert cliente.get("/v1/favoritos").status_code == 401


# --- Me gusta y no me interesa ----------------------------------------------------------------


def test_me_gusta_y_no_me_interesa_se_excluyen(cliente: TestClient, ana: dict, ids: dict) -> None:
    h, dino = ana["headers"], ids["Velociraptor"]
    cliente.put(f"/v1/dinosaurios/{dino}/me-gusta", headers=h)
    cliente.put(f"/v1/favoritos/{dino}", headers=h)
    assert estado(cliente, h, dino) == {"favorito": True, "me_gusta": True, "no_me_interesa": False}

    # «No me interesa» quita me gusta y favorito.
    assert cliente.put(f"/v1/dinosaurios/{dino}/no-me-interesa", headers=h).status_code == 204
    assert estado(cliente, h, dino) == {
        "favorito": False,
        "me_gusta": False,
        "no_me_interesa": True,
    }

    # «Me gusta» quita no me interesa.
    cliente.put(f"/v1/dinosaurios/{dino}/me-gusta", headers=h)
    assert estado(cliente, h, dino) == {
        "favorito": False,
        "me_gusta": True,
        "no_me_interesa": False,
    }

    assert cliente.delete(f"/v1/dinosaurios/{dino}/me-gusta", headers=h).status_code == 204
    assert estado(cliente, h, dino) == {
        "favorito": False,
        "me_gusta": False,
        "no_me_interesa": False,
    }


def test_me_gusta_idempotente(cliente: TestClient, sesion: Session, ana: dict, ids: dict) -> None:
    for _ in range(3):
        cliente.put(f"/v1/dinosaurios/{ids['Nanosaurus']}/me-gusta", headers=ana["headers"])
    assert contar(sesion, Interaccion, usuario_id=ana["usuario"]["id"], tipo="me_gusta") == 1
    r = cliente.delete(
        f"/v1/dinosaurios/{ids['Nanosaurus']}/no-me-interesa", headers=ana["headers"]
    )
    assert r.status_code == 204  # quitar algo no marcado no es un error


@pytest.mark.parametrize("ruta", ["me-gusta", "no-me-interesa"])
def test_senales_errores(cliente: TestClient, ana: dict, ids: dict, ruta: str) -> None:
    assert cliente.put(f"/v1/dinosaurios/999999/{ruta}", headers=ana["headers"]).status_code == 404
    assert cliente.put(f"/v1/dinosaurios/{ids['Triceratops']}/{ruta}").status_code == 401
    assert cliente.delete(f"/v1/dinosaurios/{ids['Triceratops']}/{ruta}").status_code == 401


# --- Interacciones (eventos) ------------------------------------------------------------------


def test_vistas_y_busquedas_se_acumulan(
    cliente: TestClient, sesion: Session, ana: dict, ids: dict
) -> None:
    h, dino = ana["headers"], ids["Stegosaurus"]
    for tipo in ("vista", "vista", "busqueda"):
        r = cliente.post(
            "/v1/interacciones",
            headers=h,
            json={"dinosaurio_id": dino, "tipo": tipo, "duracion_seg": 12},
        )
        assert r.status_code == 201
    usuario_id = ana["usuario"]["id"]
    assert contar(sesion, Interaccion, usuario_id=usuario_id, tipo="vista") == 2
    assert contar(sesion, Interaccion, usuario_id=usuario_id, tipo="busqueda") == 1


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"tipo": "me_gusta"},  # los estados tienen su propia ruta
        {"tipo": "vista", "duracion_seg": -1},
        {"tipo": "vista", "duracion_seg": 3601},
        {"tipo": "vista", "usuario_id": 1},  # el usuario sale del token, nunca del cuerpo
    ],
)
def test_interaccion_invalida(cliente: TestClient, ana: dict, ids: dict, cuerpo: dict) -> None:
    datos = {"dinosaurio_id": ids["Stegosaurus"]} | cuerpo
    assert cliente.post("/v1/interacciones", headers=ana["headers"], json=datos).status_code == 422


def test_interaccion_dinosaurio_inexistente_o_sin_sesion(
    cliente: TestClient, ana: dict, ids: dict
) -> None:
    r = cliente.post(
        "/v1/interacciones", headers=ana["headers"], json={"dinosaurio_id": 999999, "tipo": "vista"}
    )
    assert r.status_code == 404
    r = cliente.post(
        "/v1/interacciones", json={"dinosaurio_id": ids["Stegosaurus"], "tipo": "vista"}
    )
    assert r.status_code == 401


def test_limite_de_interacciones(cliente: TestClient, ana: dict, ids: dict) -> None:
    from app.core import limite

    # Se simulan 120 eventos ya registrados para no hacer 120 peticiones a la base.
    clave = f"interacciones:{ana['usuario']['id']}"
    for _ in range(limite.INTERACCIONES_POR_USUARIO.maximo):
        limite.limitador.registrar(clave, limite.INTERACCIONES_POR_USUARIO)
    r = cliente.post(
        "/v1/interacciones",
        headers=ana["headers"],
        json={"dinosaurio_id": ids["Stegosaurus"], "tipo": "vista"},
    )
    assert r.status_code == 429


# --- Aislamiento entre usuarios ---------------------------------------------------------------


def test_cada_usuario_solo_ve_lo_suyo(cliente: TestClient, ana: dict, ids: dict) -> None:
    registrar(cliente, "beto")
    beto = cabecera(iniciar_sesion(cliente, "beto"))
    trex = ids["Tyrannosaurus"]
    cliente.put(f"/v1/favoritos/{trex}", headers=ana["headers"])
    cliente.put(f"/v1/dinosaurios/{trex}/me-gusta", headers=ana["headers"])

    assert cliente.get("/v1/favoritos", headers=beto).json()["total"] == 0
    assert estado(cliente, beto, trex) == {
        "favorito": False,
        "me_gusta": False,
        "no_me_interesa": False,
    }

    # Lo que hace Beto no cambia lo de Ana.
    cliente.put(f"/v1/dinosaurios/{trex}/no-me-interesa", headers=beto)
    cliente.delete(f"/v1/favoritos/{trex}", headers=beto)
    assert estado(cliente, ana["headers"], trex) == {
        "favorito": True,
        "me_gusta": True,
        "no_me_interesa": False,
    }
    assert cliente.get("/v1/perfil/gustos", headers=beto).json()["grupo"] == []
