"""Tipo y orientación de las imágenes de Commons (ADR-0019)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import limpieza as L  # noqa: E402


def test_ilustracion_por_reconstruccion_en_vida() -> None:
    categorias = ["Aardonyx", "Sauropodomorpha life restorations (transparent background)"]
    assert L.tipo_de_imagen(categorias, "Aardonyx TD.png") == L.TIPO_ILUSTRACION


def test_diagrama_gana_aunque_diga_fossil() -> None:
    # «fossil illustrations» de material conocido es un diagrama, no la foto de un fósil.
    categorias = ["Sauropoda known material diagrams", "Titanosauria fossil illustrations"]
    assert L.tipo_de_imagen(categorias, "Abdarainurus.jpg") == L.TIPO_DIAGRAMA


def test_esqueleto_reconstruido_es_diagrama_y_montado_es_fosil() -> None:
    assert L.tipo_de_imagen(["Theropoda skeletal reconstructions"]) == L.TIPO_DIAGRAMA
    assert L.tipo_de_imagen(["Afrovenator skeletal mounts"]) == L.TIPO_FOSIL
    assert L.tipo_de_imagen(["Tyrannosaurus fossils", "Field Museum"]) == L.TIPO_FOSIL


def test_modelo_antes_que_fosil_aunque_este_en_un_museo() -> None:
    categorias = ["Dinosaur models in Taiwan", "Huanghetitan fossils", "National Museum"]
    assert L.tipo_de_imagen(categorias) == L.TIPO_MODELO


def test_mapa() -> None:
    assert L.tipo_de_imagen(["Maps of fossil sites in Argentina"]) == L.TIPO_MAPA


def test_sin_pistas_no_se_inventa_el_tipo() -> None:
    assert L.tipo_de_imagen(["Self-published work", "CC-Zero"], "Almas.jpg") is None


def test_el_nombre_del_archivo_solo_es_respaldo() -> None:
    assert L.tipo_de_imagen([], "Ahvaytum Skeletal diagram.svg") == L.TIPO_DIAGRAMA
    # Si las categorías ya dicen el tipo, el nombre del archivo no lo cambia.
    assert L.tipo_de_imagen(["X life restorations"], "X skull.jpg") == L.TIPO_ILUSTRACION


def test_orientacion() -> None:
    assert L.orientacion(2800, 1000) == "horizontal"
    assert L.orientacion(361, 481) == "vertical"
    assert L.orientacion(500, 480) == "cuadrada"
    assert L.orientacion(None, 480) is None
