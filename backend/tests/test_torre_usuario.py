"""Torre de usuario sin PyTorch (app/recomendador). No necesita base de datos.

La equivalencia exacta con PyTorch se prueba en ml/tests/test_modelo.py; aquí, que el modelo
exportado carga y da vectores válidos con lo que tendrá la API.
"""

import math

import pytest

from app.recomendador.torre_usuario import CARPETA, cargar_modelo, vector_usuario

RUTA = CARPETA / "modelo_v1.json"


@pytest.fixture(scope="module")
def modelo():
    return cargar_modelo(RUTA)


def _norma(v: list[float]) -> float:
    return math.sqrt(sum(x * x for x in v))


def test_arranque_en_frio_solo_con_cuestionario(modelo):
    v = vector_usuario(modelo, {"grupo": ["teropodo"], "dieta": ["Carnívoro"]}, [], [])
    assert len(v) == modelo["dimension"] == 64
    assert _norma(v) == pytest.approx(1.0)


def test_sin_cuestionario_ni_historia_da_un_vector_valido(modelo):
    assert _norma(vector_usuario(modelo, {}, [], [])) == pytest.approx(1.0)


def test_valores_fuera_del_vocabulario_se_ignoran(modelo):
    base = vector_usuario(modelo, {"grupo": ["teropodo"]}, [], [])
    con_extra = vector_usuario(modelo, {"grupo": ["teropodo", "inventado"], "otra": ["x"]}, [], [])
    assert con_extra == base


def test_historia_cambia_el_vector(modelo):
    e = [1.0 / 8.0] * 64
    sin_historia = vector_usuario(modelo, {"grupo": ["teropodo"]}, [], [])
    con_historia = vector_usuario(modelo, {"grupo": ["teropodo"]}, [(e, 4.0)], [])
    assert con_historia != sin_historia
    assert _norma(con_historia) == pytest.approx(1.0)
