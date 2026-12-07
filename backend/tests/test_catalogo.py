"""Pruebas del catálogo, la búsqueda difusa, los catálogos y los créditos (públicos)."""

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.db

TOTAL = 9  # dinosaurios en tests/datos_seed


# --- Listado ----------------------------------------------------------------------------------


def test_lista_todos_aunque_la_ficha_este_incompleta(cliente: TestClient) -> None:
    r = cliente.get("/v1/dinosaurios", params={"por_pagina": 50})
    assert r.status_code == 200
    datos = r.json()
    assert datos["total"] == TOTAL and len(datos["elementos"]) == TOTAL
    fichas = {d["nombre"]: d["ficha_completa"] for d in datos["elementos"]}
    # Solo T. rex tiene descripción, imagen, grupo, periodo, dieta y medida;
    # los demás se listan igual.
    assert fichas["Tyrannosaurus"] is True
    assert fichas["Archaeopteryx"] is False
    assert r.headers["Cache-Control"].startswith("public")


def test_paginacion(cliente: TestClient) -> None:
    r = cliente.get("/v1/dinosaurios", params={"pagina": 2, "por_pagina": 3}).json()
    assert r["total"] == TOTAL and r["pagina"] == 2 and len(r["elementos"]) == 3
    assert [d["nombre"] for d in r["elementos"]] == [
        "Raptorex",
        "Stegosaurus",
        "Tienshanosaurus",
    ]


@pytest.mark.parametrize(
    ("filtro", "esperados"),
    [
        ({"grupo": "teropodo"}, {"Tyrannosaurus", "Velociraptor", "Raptorex"}),
        ({"periodo": "Jurásico Superior"}, {"Archaeopteryx", "Stegosaurus", "Nanosaurus"}),
        ({"dieta": "Herbívoro"}, {"Triceratops", "Stegosaurus", "Ouranosaurus", "Nanosaurus"}),
        ({"pais": "us"}, {"Tyrannosaurus", "Triceratops", "Stegosaurus"}),
        ({"continente": "Asia"}, {"Velociraptor", "Tienshanosaurus"}),
        ({"grupo": "teropodo", "pais": "MN"}, {"Velociraptor"}),
    ],
)
def test_filtros(cliente: TestClient, filtro: dict, esperados: set) -> None:
    r = cliente.get("/v1/dinosaurios", params=filtro).json()
    assert {d["nombre"] for d in r["elementos"]} == esperados
    assert r["total"] == len(esperados)


def test_orden_por_antiguedad(cliente: TestClient) -> None:
    nombres = [
        d["nombre"]
        for d in cliente.get(
            "/v1/dinosaurios", params={"orden": "antiguedad", "por_pagina": 50}
        ).json()["elementos"]
    ]
    assert (
        nombres.index("Stegosaurus") < nombres.index("Ouranosaurus") < nombres.index("Triceratops")
    )
    assert nombres[-1] == "Tienshanosaurus"  # sin periodo único: al final


@pytest.mark.parametrize(
    "params",
    [{"grupo": "pterosaurio"}, {"por_pagina": 51}, {"pagina": 0}, {"pais": "USA"}, {"orden": "x"}],
)
def test_listado_parametros_invalidos(cliente: TestClient, params: dict) -> None:
    assert cliente.get("/v1/dinosaurios", params=params).status_code == 422


# --- Ficha ------------------------------------------------------------------------------------


def test_ficha_completa_con_atribucion(cliente: TestClient, ids: dict) -> None:
    r = cliente.get(f"/v1/dinosaurios/{ids['Tyrannosaurus']}")
    assert r.status_code == 200
    d = r.json()
    assert d["grupo_nombre"] == "Terópodo" and d["periodo_texto"] == "Cretácico Superior"
    assert d["dieta_texto"] == "Carnívoro (inferida por su grupo)"
    assert d["imagen"]["autor"] == "Autora de prueba" and d["imagen"]["licencia"] == "CC BY-SA 4.0"
    assert d["miniatura"].endswith("x-960.jpg")
    # Medidas y tipo (ADR-0019): la app elige el alto y pone el tipo en el crédito.
    assert d["imagen_ancho"] == 2800 and d["imagen_alto"] == 1000 and d["imagen_tipo"] == "fosil"
    assert d["imagen"]["miniatura_grande"].endswith("x-1280.jpg")
    assert (d["imagen"]["ancho"], d["imagen"]["alto"], d["imagen"]["tipo"]) == (2800, 1000, "fosil")
    assert d["medidas"] == {"longitud_m": 12.0, "peso_kg": 8000.0, "altura_m": 3.6}
    assert d["curiosidades"][0]["fuente"] == "Paleobiology Database"
    assert d["paises"] == [{"iso": "US", "nombre": "Estados Unidos", "registros": 1}]
    assert d["url_wikidata"].endswith("Q14332") and "taxon_no=38613" in d["url_pbdb"]
    assert d["mi_estado"] is None


def test_ficha_con_datos_faltantes(cliente: TestClient, ids: dict) -> None:
    d = cliente.get(f"/v1/dinosaurios/{ids['Tienshanosaurus']}").json()
    assert d["periodo_texto"] == "Entre Jurásico Superior y Cretácico Inferior"
    assert d["dieta_texto"] is None
    # Sin dieta: la ficha explica por qué en lugar de ocultar el campo (sauropodomorfo temprano).
    assert "herbívoros u omnívoros" in d["dieta_nota"]
    assert d["imagen"] is None and d["miniatura"] is None
    assert d["imagen_ancho"] is None and d["imagen_tipo"] is None
    assert d["silueta"] == "sauropodomorfo"
    assert d["medidas"] == {"longitud_m": None, "peso_kg": None, "altura_m": None}


def test_dieta_confirmada_sin_etiqueta(cliente: TestClient, ids: dict) -> None:
    assert (
        cliente.get(f"/v1/dinosaurios/{ids['Velociraptor']}").json()["dieta_texto"] == "Carnívoro"
    )


def test_ficha_inexistente_o_id_invalido(cliente: TestClient) -> None:
    r = cliente.get("/v1/dinosaurios/999999")
    assert r.status_code == 404 and r.json() == {"detalle": "Dinosaurio no encontrado."}
    assert cliente.get("/v1/dinosaurios/0").status_code == 422


def test_ficha_con_sesion_incluye_mi_estado(cliente: TestClient, ana: dict, ids: dict) -> None:
    r = cliente.get(f"/v1/dinosaurios/{ids['Triceratops']}", headers=ana["headers"])
    assert r.json()["mi_estado"] == {"favorito": False, "me_gusta": False, "no_me_interesa": False}
    assert r.headers["Cache-Control"] == "private, no-store"


def test_ficha_con_token_invalido_es_401(cliente: TestClient, ids: dict) -> None:
    r = cliente.get(
        f"/v1/dinosaurios/{ids['Triceratops']}", headers={"Authorization": "Bearer roto"}
    )
    assert r.status_code == 401


# --- Búsqueda difusa (ADR-0013) ---------------------------------------------------------------


def test_buscar_no_se_interpreta_como_id(cliente: TestClient) -> None:
    """/dinosaurios/buscar se declara antes que /dinosaurios/{id}: «buscar» no es un id."""
    r = cliente.get("/v1/dinosaurios/buscar", params={"q": "rex"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


@pytest.mark.parametrize(
    ("consulta", "esperado"),
    [
        ("tiranosaurus", "Tyrannosaurus"),
        ("Tyrannosaurus", "Tyrannosaurus"),
        ("velosiraptor", "Velociraptor"),
        ("triceratop", "Triceratops"),
        ("estegosaurus", "Stegosaurus"),
        ("ARQUEOPTERIX", "Archaeopteryx"),
    ],
)
def test_buscar_tolera_errores(cliente: TestClient, consulta: str, esperado: str) -> None:
    resultados = cliente.get("/v1/dinosaurios/buscar", params={"q": consulta}).json()
    assert resultados, consulta
    assert resultados[0]["nombre"] == esperado
    assert resultados[0]["puntuacion"] >= 0.3


@pytest.mark.parametrize(
    "consulta", ["rex", "t rex", "T. rex", "tyrannosaurus rex", "tiranosaurio rex"]
)
def test_buscar_por_especie(cliente: TestClient, consulta: str) -> None:
    """«rex» encuentra a Tyrannosaurus por su especie, por delante de Raptorex (ADR-0013)."""
    resultados = cliente.get("/v1/dinosaurios/buscar", params={"q": consulta}).json()
    assert resultados[0]["nombre"] == "Tyrannosaurus", [r["nombre"] for r in resultados]


def test_buscar_por_especie_de_otro_genero(cliente: TestClient) -> None:
    resultados = cliente.get("/v1/dinosaurios/buscar", params={"q": "mongoliensis"}).json()
    assert resultados[0]["nombre"] == "Velociraptor"


def test_ficha_incluye_especies(cliente: TestClient, ids: dict) -> None:
    trex = cliente.get(f"/v1/dinosaurios/{ids['Tyrannosaurus']}").json()
    assert trex["especies"] == ["Tyrannosaurus mcraeensis", "Tyrannosaurus rex"]
    assert trex["especie_tipo"] is None  # ninguna fuente la marca: no se deduce
    trice = cliente.get(f"/v1/dinosaurios/{ids['Triceratops']}").json()
    assert trice["especie_tipo"] == "Triceratops horridus"


def test_buscar_sin_coincidencias(cliente: TestClient) -> None:
    assert cliente.get("/v1/dinosaurios/buscar", params={"q": "zzzzqq"}).json() == []


@pytest.mark.parametrize("params", [{}, {"q": "a"}, {"q": "x" * 51}])
def test_buscar_consulta_invalida(cliente: TestClient, params: dict) -> None:
    assert cliente.get("/v1/dinosaurios/buscar", params=params).status_code == 422


# --- Catálogos y créditos ---------------------------------------------------------------------


def test_catalogo_de_grupos(cliente: TestClient) -> None:
    grupos = {g["valor"]: g for g in cliente.get("/v1/catalogos/grupos").json()}
    assert len(grupos) == 9
    assert grupos["teropodo"] == {
        "valor": "teropodo",
        "nombre": "Terópodo",
        "silueta": "teropodo",
        "dinosaurios": 3,
    }
    assert grupos["paquicefalosaurio"]["dinosaurios"] == 0


def test_catalogo_de_periodos_en_orden(cliente: TestClient) -> None:
    periodos = cliente.get("/v1/catalogos/periodos").json()
    assert [p["nombre"] for p in periodos] == [
        "Jurásico Superior",
        "Cretácico Inferior",
        "Cretácico Superior",
    ]
    assert periodos[0]["dinosaurios"] == 3


def test_catalogo_de_dietas_y_paises(cliente: TestClient) -> None:
    dietas = {d["nombre"]: d["dinosaurios"] for d in cliente.get("/v1/catalogos/dietas").json()}
    assert dietas == {"Carnívoro": 2, "Herbívoro": 4}
    paises = {p["iso"]: p for p in cliente.get("/v1/catalogos/paises").json()}
    assert paises["US"]["dinosaurios"] == 3 and paises["US"]["registros"] == 3
    assert paises["MN"]["continente"] == "Asia"


def test_creditos(cliente: TestClient) -> None:
    c = cliente.get("/v1/creditos").json()
    assert {f["nombre"] for f in c["fuentes"]} >= {"Paleobiology Database", "Wikipedia en español"}
    assert {"licencia": "CC0", "imagenes": 1} in c["licencias_imagenes"]
    assert c["descripciones"] == TOTAL
