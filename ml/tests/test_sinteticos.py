"""Catálogo, usuarios sintéticos y división (ADR-0021 y ADR-0022)."""

import csv
from collections import Counter

import pytest

from src.catalogo import CARPETA_CATALOGO, DIETAS, cargar_catalogo
from src.division import PROPORCION_ESCONDIDA, dividir, positivos
from src.sinteticos import MAX_VALORES_POR_PREGUNTA, generar


@pytest.fixture(scope="module")
def catalogo():
    return cargar_catalogo()


@pytest.fixture(scope="module")
def usuarios(catalogo):
    return generar(catalogo, n_usuarios=200, semilla=42)


# --- Catálogo --------------------------------------------------------------------------------


def test_catalogo_tiene_todos_los_dinosaurios_del_csv_que_carga_seed(catalogo):
    with (CARPETA_CATALOGO / "dinosaurios_limpio.csv").open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    assert len(catalogo) == len(filas)
    assert len({d.nombre_cientifico for d in catalogo.dinosaurios}) == len(filas)
    assert [d.indice for d in catalogo.dinosaurios] == list(range(len(filas)))


def test_catalogo_no_inventa_dietas_ni_epocas(catalogo):
    with (CARPETA_CATALOGO / "dinosaurios_limpio.csv").open(encoding="utf-8", newline="") as f:
        sin_dieta = sum(1 for d in csv.DictReader(f) if not d["dieta"].strip())
    assert sum(d.dieta is None for d in catalogo.dinosaurios) == sin_dieta
    assert all(d.dieta in (*DIETAS, None) for d in catalogo.dinosaurios)
    for d in catalogo.dinosaurios:
        assert set(d.epocas) <= set(catalogo.epocas)
        assert len(d.epocas) <= 2
        if d.periodo:
            assert d.epocas == (d.periodo,)


def test_epocas_en_orden_geologico(catalogo):
    assert catalogo.epocas[0].startswith("Triásico")
    assert catalogo.epocas[-1] == "Cretácico Superior"


# --- Usuarios sintéticos ---------------------------------------------------------------------


def test_misma_semilla_mismos_usuarios(catalogo, usuarios):
    otra_vez = generar(catalogo, n_usuarios=200, semilla=42)
    assert [u.interacciones for u in otra_vez] == [u.interacciones for u in usuarios]
    assert [u.cuestionario for u in otra_vez] == [u.cuestionario for u in usuarios]
    distinta = generar(catalogo, n_usuarios=200, semilla=7)
    assert [u.interacciones for u in distinta] != [u.interacciones for u in usuarios]


def test_marcados_como_sinteticos_y_sin_datos_personales(usuarios):
    assert all(u.es_sintetico for u in usuarios)
    assert all(u.id.startswith("sint_") for u in usuarios)
    campos = set(vars(usuarios[0]))
    assert not campos & {"email", "correo", "nombre", "username", "password"}


def test_gusto_real_solo_con_combinaciones_que_existen(catalogo, usuarios):
    for u in usuarios:
        real = u.gusto_real
        suyos = [d for d in catalogo.dinosaurios if d.grupo in real["grupo"]]
        assert suyos, u.id
        for epoca in real["periodo"]:
            assert any(epoca in d.epocas for d in suyos), (u.id, epoca)
        for dieta in real["dieta"]:
            assert any(d.dieta == dieta for d in suyos), (u.id, dieta)
        for continente in real["region"]:
            assert any(continente in d.continentes and set(d.epocas) & set(real["periodo"]) for d in suyos)


def test_cuestionario_con_valores_validos_y_sin_dieta_desconocida(catalogo, usuarios):
    validos = {
        "grupo": set(catalogo.grupos),
        "periodo": set(catalogo.epocas),
        "region": set(catalogo.continentes),
        "dieta": set(DIETAS),
    }
    for u in usuarios:
        assert set(u.cuestionario) == set(validos)
        for pregunta, valores in u.cuestionario.items():
            assert set(valores) <= validos[pregunta], (u.id, pregunta, valores)
            assert len(valores) <= MAX_VALORES_POR_PREGUNTA
    # Algunos no responden el cuestionario y otros solo una parte.
    respondidas = Counter(sum(bool(v) for v in u.cuestionario.values()) for u in usuarios)
    assert respondidas[0] > 0
    assert len(respondidas) > 2


def test_interacciones_respetan_las_reglas_de_la_app(catalogo, usuarios):
    nombres = set(catalogo.por_nombre())
    for u in usuarios:
        estados: dict[str, set[str]] = {}
        for nombre, tipo in u.interacciones:
            assert nombre in nombres
            estados.setdefault(nombre, set()).add(tipo)
        for nombre, tipos in estados.items():
            # Todo lo marcado se vio antes; no me interesa nunca convive con me gusta o favorito.
            assert "vista" in tipos, (u.id, nombre)
            assert not ("no_me_interesa" in tipos and tipos & {"me_gusta", "favorito"})
            if "favorito" in tipos:
                assert "me_gusta" in tipos


def test_no_me_interesa_solo_fuera_de_sus_grupos(catalogo, usuarios):
    por_nombre = catalogo.por_nombre()
    for u in usuarios:
        for nombre, tipo in u.interacciones:
            if tipo == "no_me_interesa":
                assert por_nombre[nombre].grupo not in u.gusto_real["grupo"]


# --- División --------------------------------------------------------------------------------


def test_division_por_usuario_sin_mezclar_conjuntos(usuarios):
    division = dividir(usuarios, semilla=42)
    entrenamiento = {u.id for u in division.entrenamiento}
    validacion = {c.usuario.id for c in division.validacion}
    prueba = {c.usuario.id for c in division.prueba}
    assert not entrenamiento & validacion
    assert not entrenamiento & prueba
    assert not validacion & prueba
    total = len(entrenamiento) + len(validacion) + len(prueba) + sum(division.no_evaluables.values())
    assert total == len(usuarios)
    assert len(entrenamiento) == 140


def test_lo_escondido_no_aparece_en_la_historia(usuarios):
    division = dividir(usuarios, semilla=42)
    for caso in division.validacion + division.prueba:
        vistos = {nombre for nombre, _ in caso.historia}
        assert caso.relevantes
        assert not set(caso.relevantes) & vistos
        marcados = positivos(caso.usuario.interacciones)
        assert len(caso.relevantes) == max(1, round(PROPORCION_ESCONDIDA * len(marcados)))
        assert all(marcados[n] == r for n, r in caso.relevantes.items())


def test_division_reproducible(usuarios):
    a, b = dividir(usuarios, semilla=42), dividir(usuarios, semilla=42)
    assert [c.relevantes for c in a.prueba] == [c.relevantes for c in b.prueba]
