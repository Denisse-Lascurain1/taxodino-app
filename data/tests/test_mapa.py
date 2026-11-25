"""Pruebas del generador del mapa (sin red)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generar_mapa as G  # noqa: E402


def test_equal_earth_centro_y_bordes() -> None:
    x, y = G.equal_earth(0, 0)
    assert x == pytest.approx(G.ANCHO / 2) and y == pytest.approx(G.ALTO / 2)
    assert G.equal_earth(-180, 0)[0] == pytest.approx(0, abs=1e-9)
    assert G.equal_earth(180, 0)[0] == pytest.approx(G.ANCHO)
    assert G.equal_earth(0, 90)[1] == pytest.approx(0, abs=1e-9)
    assert G.equal_earth(0, -90)[1] == pytest.approx(G.ALTO)


def test_equal_earth_es_simetrica() -> None:
    xa, ya = G.equal_earth(-100, 40)
    xb, yb = G.equal_earth(100, -40)
    assert xa + xb == pytest.approx(G.ANCHO) and ya + yb == pytest.approx(G.ALTO)


def test_proporcion_del_mapa() -> None:
    # Equal Earth mide unas 2.05 veces más de ancho que de alto.
    assert G.ANCHO / G.ALTO == pytest.approx(2.05, abs=0.01)


def test_simplificar_quita_puntos_alineados() -> None:
    puntos = [(0, 0), (1, 0.01), (2, 0), (3, 0.02), (4, 0)]
    assert G.simplificar(puntos, 0.5) == [(0, 0), (4, 0)]


def test_simplificar_conserva_esquinas() -> None:
    cuadrado = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
    assert G.simplificar(cuadrado, 0.5) == cuadrado


def test_anillo_a_trazo() -> None:
    anillo = [[-10, -10], [10, -10], [10, 10], [-10, 10], [-10, -10]]
    trazo = G.anillo_a_trazo(anillo)
    assert trazo.startswith("M") and trazo.endswith("Z") and trazo.count("L") == 3


def test_anillo_demasiado_pequeno_se_descarta() -> None:
    diminuto = [[0, 0], [0.001, 0], [0.001, 0.001], [0, 0.001], [0, 0]]
    assert G.anillo_a_trazo(diminuto) == ""


@pytest.mark.parametrize(
    ("propiedades", "esperado"),
    [
        ({"ISO_A2": "-99", "ISO_A2_EH": "FR"}, "FR"),
        ({"ISO_A2": "MX", "ISO_A2_EH": "MX"}, "MX"),
        ({"ISO_A2": "-99", "ISO_A2_EH": "-99"}, None),
        ({"ISO_A2": "AR"}, "AR"),
    ],
)
def test_iso_de(propiedades: dict, esperado: str | None) -> None:
    assert G.iso_de(propiedades) == esperado
