"""Pruebas de «Según tus gustos» (ADR-0015).

Datos de prueba (tests/datos_seed): terópodos = Tyrannosaurus, Velociraptor y Raptorex; Cretácico
Superior = Tyrannosaurus, Velociraptor y Triceratops; en Asia = Velociraptor (Mongolia) y
Tienshanosaurus (China); Tyrannosaurus y Triceratops tienen la ficha completa.
"""

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.db
URL = "/v1/recomendaciones/segun-gustos"


def nombres(respuesta) -> list[str]:  # noqa: ANN001
    return [e["nombre"] for e in respuesta.json()["elementos"]]


def guardar_gustos(cliente: TestClient, headers: dict, **gustos: list[str]) -> None:
    assert cliente.put("/v1/perfil/gustos", headers=headers, json=gustos).status_code == 200


def test_ordena_por_coincidencias_y_desempata_por_ficha_y_nombre(
    cliente: TestClient, ana: dict
) -> None:
    guardar_gustos(cliente, ana["headers"], grupo=["teropodo"], periodo=["Cretácico Superior"])
    r = cliente.get(URL, headers=ana["headers"])
    assert r.status_code == 200 and r.json()["basado_en"] == "gustos"
    # T. rex y Velociraptor coinciden en las 2 preguntas; Triceratops y Raptorex en 1.
    # A igual puntuación va antes la ficha completa (T. rex, Triceratops) y luego el nombre.
    assert nombres(r) == ["Tyrannosaurus", "Velociraptor", "Triceratops", "Raptorex"]
    puntuaciones = [e["puntuacion"] for e in r.json()["elementos"]]
    assert puntuaciones == [1.0, 1.0, 0.5, 0.5]
    assert r.headers["Cache-Control"] == "private, no-store"


def test_explicaciones(cliente: TestClient, ana: dict) -> None:
    guardar_gustos(cliente, ana["headers"], grupo=["teropodo"], periodo=["Cretácico Superior"])
    elementos = {
        e["nombre"]: e for e in cliente.get(URL, headers=ana["headers"]).json()["elementos"]
    }
    assert elementos["Tyrannosaurus"]["explicacion"] == (
        "Porque te gustan los terópodos del Cretácico Superior."
    )
    assert elementos["Triceratops"]["explicacion"] == (
        "Porque te gustan los dinosaurios del Cretácico Superior."
    )
    guardar_gustos(cliente, ana["headers"], grupo=["teropodo"], dieta=["Carnívoro"])
    trex = cliente.get(URL, headers=ana["headers"]).json()["elementos"][0]
    assert trex["explicacion"] == "Porque te gustan los terópodos carnívoros."


def test_region_por_continente_o_pais(cliente: TestClient, ana: dict) -> None:
    guardar_gustos(cliente, ana["headers"], region=["Asia"])
    r = cliente.get(URL, headers=ana["headers"])
    assert nombres(r) == ["Tienshanosaurus", "Velociraptor"]
    assert r.json()["elementos"][1]["explicacion"] == "Porque te gustan los dinosaurios de Asia."
    guardar_gustos(cliente, ana["headers"], region=["US"])
    r = cliente.get(URL, headers=ana["headers"])
    assert set(nombres(r)) == {"Tyrannosaurus", "Triceratops", "Stegosaurus"}
    assert "de Estados Unidos" in r.json()["elementos"][0]["explicacion"]


def test_excluye_favoritos_me_gusta_y_no_me_interesa(
    cliente: TestClient, ana: dict, ids: dict
) -> None:
    h = ana["headers"]
    guardar_gustos(cliente, h, grupo=["teropodo"], periodo=["Cretácico Superior"])
    cliente.put(f"/v1/favoritos/{ids['Tyrannosaurus']}", headers=h)
    cliente.put(f"/v1/dinosaurios/{ids['Velociraptor']}/me-gusta", headers=h)
    cliente.put(f"/v1/dinosaurios/{ids['Raptorex']}/no-me-interesa", headers=h)
    assert nombres(cliente.get(URL, headers=h)) == ["Triceratops"]


def test_sin_cuestionario_usa_fichas_completas(cliente: TestClient, ana: dict, ids: dict) -> None:
    r = cliente.get(URL, headers=ana["headers"])
    assert r.json()["basado_en"] == "fichas_completas"
    # Las dos con ficha completa; el orden cambia cada día.
    assert set(nombres(r)) == {"Tyrannosaurus", "Triceratops"}
    assert all(e["ficha_completa"] for e in r.json()["elementos"])
    # También aquí se excluye lo ya marcado.
    cliente.put(f"/v1/favoritos/{ids['Tyrannosaurus']}", headers=ana["headers"])
    assert nombres(cliente.get(URL, headers=ana["headers"])) == ["Triceratops"]


def test_es_reproducible(cliente: TestClient, ana: dict) -> None:
    guardar_gustos(cliente, ana["headers"], grupo=["teropodo", "ceratopsio"], dieta=["Herbívoro"])
    primera = cliente.get(URL, headers=ana["headers"]).json()
    assert cliente.get(URL, headers=ana["headers"]).json() == primera


def test_limite(cliente: TestClient, ana: dict) -> None:
    guardar_gustos(cliente, ana["headers"], grupo=["teropodo"])
    assert (
        len(cliente.get(URL, headers=ana["headers"], params={"limite": 1}).json()["elementos"]) == 1
    )
    for limite in (0, 21):
        assert (
            cliente.get(URL, headers=ana["headers"], params={"limite": limite}).status_code == 422
        )


def test_con_sesion_requiere_token(cliente: TestClient) -> None:
    assert cliente.get(URL).status_code == 401


# --- Invitados ---------------------------------------------------------------------------------


def test_invitado_con_gustos_del_telefono(cliente: TestClient) -> None:
    r = cliente.post(URL, json={"grupo": ["teropodo"], "periodo": ["Cretácico Superior"]})
    assert r.status_code == 200 and r.json()["basado_en"] == "gustos"
    assert nombres(r) == ["Tyrannosaurus", "Velociraptor", "Triceratops", "Raptorex"]


def test_invitado_sin_gustos(cliente: TestClient) -> None:
    r = cliente.post(URL, json={})
    assert r.json()["basado_en"] == "fichas_completas"
    assert set(nombres(r)) == {"Tyrannosaurus", "Triceratops"}


@pytest.mark.parametrize(
    "cuerpo", [{"grupo": ["pterosaurio"]}, {"tamano": ["grande"]}, {"region": ["Atlántida"]}]
)
def test_invitado_gustos_invalidos(cliente: TestClient, cuerpo: dict) -> None:
    r = cliente.post(URL, json=cuerpo)
    assert r.status_code == 422 and r.json()["detalle"] == "Datos inválidos."


def test_invitado_no_guarda_nada(cliente: TestClient, ana: dict) -> None:
    cliente.post(URL, json={"grupo": ["ave"]})
    assert cliente.get("/v1/perfil/gustos", headers=ana["headers"]).json()["grupo"] == []
