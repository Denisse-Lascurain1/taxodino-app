"""Pruebas de /v1/perfil: perfil, contraseña, gustos y borrado de cuenta."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.seguridad import ahora
from app.models import (
    Favorito,
    Interaccion,
    Modelo,
    PreferenciaUsuario,
    Recomendacion,
    RefreshToken,
    TokenCorreo,
    Usuario,
)
from tests.conftest import PASSWORD, cabecera, iniciar_sesion, registrar

pytestmark = pytest.mark.db


# --- Perfil -----------------------------------------------------------------------------------


def test_ver_perfil(cliente: TestClient, ana: dict) -> None:
    r = cliente.get("/v1/perfil", headers=ana["headers"])
    assert r.status_code == 200
    datos = r.json()
    assert datos["username"] == "ana" and datos["email_verificado"] is False
    assert "password_hash" not in datos


def test_editar_perfil(cliente: TestClient, ana: dict) -> None:
    r = cliente.patch(
        "/v1/perfil", headers=ana["headers"], json={"nombre": "Ana R.", "username": "Ana_R"}
    )
    assert r.status_code == 200
    assert r.json()["nombre"] == "Ana R." and r.json()["username"] == "ana_r"


def test_editar_perfil_username_ocupado(cliente: TestClient, ana: dict) -> None:
    registrar(cliente, "beto")
    r = cliente.patch("/v1/perfil", headers=ana["headers"], json={"username": "beto"})
    assert r.status_code == 409


@pytest.mark.parametrize("cuerpo", [{}, {"username": "con espacio"}, {"email": "x@y.com"}])
def test_editar_perfil_invalido(cliente: TestClient, ana: dict, cuerpo: dict) -> None:
    assert cliente.patch("/v1/perfil", headers=ana["headers"], json=cuerpo).status_code == 422


def test_perfil_sin_sesion(cliente: TestClient) -> None:
    assert cliente.get("/v1/perfil").status_code == 401
    assert cliente.patch("/v1/perfil", json={"nombre": "X"}).status_code == 401


# --- Contraseña -------------------------------------------------------------------------------


def test_cambiar_contrasena(cliente: TestClient, ana: dict) -> None:
    r = cliente.post(
        "/v1/perfil/contrasena",
        headers=ana["headers"],
        json={"actual": PASSWORD, "nueva": "otra-clave-9"},
    )
    assert r.status_code == 200 and "access_token" in r.json()
    iniciar_sesion(cliente, "ana", "otra-clave-9")
    # La sesión anterior queda cerrada.
    viejo = cliente.post("/v1/auth/renovar", json={"refresh_token": ana["tokens"]["refresh_token"]})
    assert viejo.status_code == 401


def test_cambiar_contrasena_actual_incorrecta(cliente: TestClient, ana: dict) -> None:
    r = cliente.post(
        "/v1/perfil/contrasena",
        headers=ana["headers"],
        json={"actual": "mala-clave", "nueva": "otra-clave-9"},
    )
    assert r.status_code == 403 and r.json() == {"detalle": "Contraseña incorrecta."}


def test_cambiar_contrasena_nueva_invalida(cliente: TestClient, ana: dict) -> None:
    r = cliente.post(
        "/v1/perfil/contrasena", headers=ana["headers"], json={"actual": PASSWORD, "nueva": "corta"}
    )
    assert r.status_code == 422


# --- Gustos (ADR-0009) ------------------------------------------------------------------------


def test_gustos_vacios_al_inicio(cliente: TestClient, ana: dict) -> None:
    r = cliente.get("/v1/perfil/gustos", headers=ana["headers"])
    assert r.json() == {"dieta": [], "periodo": [], "grupo": [], "region": []}


def test_guardar_gustos(cliente: TestClient, ana: dict) -> None:
    gustos = {
        "dieta": ["Carnívoro"],
        "periodo": ["Cretácico Superior", "Cretácico Superior"],  # repetido: se guarda una vez
        "grupo": ["teropodo", "ceratopsio"],
        "region": ["Asia", "US"],
    }
    r = cliente.put("/v1/perfil/gustos", headers=ana["headers"], json=gustos)
    assert r.status_code == 200
    assert r.json() == {
        "dieta": ["Carnívoro"],
        "periodo": ["Cretácico Superior"],
        "grupo": ["ceratopsio", "teropodo"],
        "region": ["Asia", "US"],
    }
    # PUT reemplaza: lo que no se envía se borra.
    r = cliente.put("/v1/perfil/gustos", headers=ana["headers"], json={"grupo": ["ave"]})
    assert r.json() == {"dieta": [], "periodo": [], "grupo": ["ave"], "region": []}


@pytest.mark.parametrize(
    "gustos",
    [
        {"grupo": ["pterosaurio"]},
        {"dieta": ["Insectívoro"]},
        {"periodo": ["Pérmico"]},
        {"region": ["Atlántida"]},
        {"tamano": ["grande"]},  # ya no es una pregunta del cuestionario
        {"grupo": ["teropodo", "ave", "ceratopsio", "ornitopodo", "estegosaurio", "anquilosaurio"]},
    ],
)
def test_gustos_invalidos(cliente: TestClient, ana: dict, gustos: dict) -> None:
    r = cliente.put("/v1/perfil/gustos", headers=ana["headers"], json=gustos)
    assert r.status_code == 422
    assert r.json()["detalle"] == "Datos inválidos."


def test_gustos_sin_sesion(cliente: TestClient) -> None:
    assert cliente.get("/v1/perfil/gustos").status_code == 401
    assert cliente.put("/v1/perfil/gustos", json={}).status_code == 401


# --- Borrado de cuenta ------------------------------------------------------------------------

TABLAS_DEL_USUARIO = [
    PreferenciaUsuario,
    Favorito,
    Interaccion,
    Recomendacion,
    RefreshToken,
    TokenCorreo,
]


def filas_del_usuario(sesion: Session, usuario_id: int) -> dict[str, int]:
    conteos = {
        m.__tablename__: sesion.scalar(
            select(func.count()).select_from(m).where(m.usuario_id == usuario_id)
        )
        for m in TABLAS_DEL_USUARIO
    }
    conteos["usuarios"] = sesion.scalar(
        select(func.count()).select_from(Usuario).where(Usuario.id == usuario_id)
    )
    return conteos


def preparar_datos_completos(cliente: TestClient, sesion: Session, ana: dict, ids: dict) -> int:
    """Llena todas las tablas que dependen del usuario."""
    h = ana["headers"]
    cliente.put("/v1/perfil/gustos", headers=h, json={"grupo": ["teropodo"]})
    cliente.put(f"/v1/favoritos/{ids['Tyrannosaurus']}", headers=h)
    cliente.put(f"/v1/dinosaurios/{ids['Velociraptor']}/me-gusta", headers=h)
    cliente.post(
        "/v1/interacciones", headers=h, json={"dinosaurio_id": ids["Triceratops"], "tipo": "vista"}
    )
    cliente.post("/v1/auth/recuperar", json={"email": "ana@ejemplo.com"})
    usuario_id = ana["usuario"]["id"]
    sesion.add(Modelo(version="prueba", fecha_entrenamiento=ahora()))
    sesion.flush()
    sesion.add(
        Recomendacion(
            usuario_id=usuario_id,
            dinosaurio_id=ids["Stegosaurus"],
            modelo_version="prueba",
            score=0.9,
            explicacion="Prueba",
        )
    )
    sesion.commit()
    return usuario_id


def test_borrar_cuenta_no_deja_nada_del_usuario(
    cliente: TestClient, sesion: Session, ana: dict, ids: dict
) -> None:
    usuario_id = preparar_datos_completos(cliente, sesion, ana, ids)
    antes = filas_del_usuario(sesion, usuario_id)
    assert all(n > 0 for n in antes.values()), antes  # la prueba cubre todas las tablas

    r = cliente.request("DELETE", "/v1/perfil", headers=ana["headers"], json={"password": PASSWORD})
    assert r.status_code == 204

    sesion.expire_all()
    assert filas_del_usuario(sesion, usuario_id) == {k: 0 for k in antes}
    # Los tokens dejan de servir aunque no hayan vencido.
    assert cliente.get("/v1/perfil", headers=ana["headers"]).status_code == 401
    r = cliente.post("/v1/auth/renovar", json={"refresh_token": ana["tokens"]["refresh_token"]})
    assert r.status_code == 401
    # El catálogo no se toca.
    assert cliente.get(f"/v1/dinosaurios/{ids['Tyrannosaurus']}").status_code == 200


def test_borrar_cuenta_con_contrasena_incorrecta_no_borra_nada(
    cliente: TestClient, sesion: Session, ana: dict, ids: dict
) -> None:
    usuario_id = preparar_datos_completos(cliente, sesion, ana, ids)
    antes = filas_del_usuario(sesion, usuario_id)
    r = cliente.request(
        "DELETE", "/v1/perfil", headers=ana["headers"], json={"password": "mala-clave"}
    )
    assert r.status_code == 403
    sesion.expire_all()
    assert filas_del_usuario(sesion, usuario_id) == antes


def test_borrar_cuenta_no_afecta_a_otros(
    cliente: TestClient, sesion: Session, ana: dict, ids: dict
) -> None:
    registrar(cliente, "beto")
    beto = cabecera(iniciar_sesion(cliente, "beto"))
    cliente.put(f"/v1/favoritos/{ids['Triceratops']}", headers=beto)
    cliente.request("DELETE", "/v1/perfil", headers=ana["headers"], json={"password": PASSWORD})
    assert cliente.get("/v1/favoritos", headers=beto).json()["total"] == 1


def test_borrar_cuenta_sin_sesion_o_sin_contrasena(cliente: TestClient, ana: dict) -> None:
    assert cliente.request("DELETE", "/v1/perfil", json={"password": PASSWORD}).status_code == 401
    assert (
        cliente.request("DELETE", "/v1/perfil", headers=ana["headers"], json={}).status_code == 422
    )


def test_borrar_cuenta_respeta_el_limite_de_intentos(cliente: TestClient, ana: dict) -> None:
    for _ in range(5):
        r = cliente.request(
            "DELETE", "/v1/perfil", headers=ana["headers"], json={"password": "mala-clave"}
        )
        assert r.status_code == 403
    r = cliente.request("DELETE", "/v1/perfil", headers=ana["headers"], json={"password": PASSWORD})
    assert r.status_code == 429


def test_preferencias_rechazan_tipos_viejos_en_la_base(sesion: Session, ana: dict) -> None:
    """La base también lo impide (CHECK de la migración 0002), no solo la API."""
    with pytest.raises(Exception, match="ck_preferencias_usuario_tipo_preferencia"):
        with sesion.begin_nested():
            sesion.execute(
                text("INSERT INTO preferencias_usuario VALUES (:u, 'tamano', 'grande')"),
                {"u": ana["usuario"]["id"]},
            )
