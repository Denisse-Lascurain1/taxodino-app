"""Pruebas de cómo se muestran los datos incompletos o inferidos (ADR-0010)."""

from app.services.presentacion import (
    NOTA_SIN_DIETA,
    NOTA_SIN_DIETA_SAUROPODOMORFO,
    ficha_completa,
    nota_dieta,
    texto_dieta,
    texto_periodo,
)


def test_nota_sin_dieta() -> None:
    assert nota_dieta("Herbívoro", "sauropodomorfo") is None
    assert nota_dieta(None, "sauropodomorfo") == NOTA_SIN_DIETA_SAUROPODOMORFO
    assert nota_dieta(None, None) == NOTA_SIN_DIETA  # p. ej. Herrerasaurus, sin grupo


def test_periodo_unico() -> None:
    assert texto_periodo("Jurásico Superior", {}) == "Jurásico Superior"


def test_periodo_entre_dos_epocas() -> None:
    fuentes = {"periodo": {"entre": ["Cretácico Inferior", "Cretácico Superior"]}}
    assert texto_periodo(None, fuentes) == "Entre Cretácico Inferior y Cretácico Superior"


def test_periodo_sin_dato_queda_vacio() -> None:
    assert texto_periodo(None, {}) is None
    assert texto_periodo(None, None) is None
    assert texto_periodo(None, {"periodo": {"entre": ["Solo una"]}}) is None


def test_dieta_confirmada_e_inferida() -> None:
    assert texto_dieta("Carnívoro", {"dieta": {"nivel": "confirmada"}}) == "Carnívoro"
    inferida = {"dieta": {"nivel": "inferida por clado"}}
    assert texto_dieta("Herbívoro", inferida) == "Herbívoro (inferida por su grupo)"
    assert texto_dieta(None, inferida) is None


def test_dieta_carnivora_con_detalle_de_pbdb() -> None:
    def fuentes(valor: str, nivel: str = "confirmada") -> dict:
        return {"dieta": {"nivel": nivel, "valor_original": valor}}

    assert texto_dieta("Carnívoro", fuentes("carnivore, insectivore")) == "Carnívoro (insectívoro)"
    assert (
        texto_dieta("Carnívoro", fuentes("piscivore, insectivore"))
        == "Carnívoro (piscívoro e insectívoro)"
    )
    assert texto_dieta("Carnívoro", fuentes("carnivore")) == "Carnívoro"
    assert (
        texto_dieta("Carnívoro", fuentes("insectivore", "inferida por clado"))
        == "Carnívoro (insectívoro; inferida por su grupo)"
    )
    # Un omnívoro que también come insectos sigue siendo solo «Omnívoro».
    assert texto_dieta("Omnívoro", fuentes("omnivore, insectivore")) == "Omnívoro"


BASE = {
    "descripcion": "Texto",
    "tiene_imagen": True,
    "grupo": "teropodo",
    "periodo": "Cretácico Superior",
    "dieta": "Carnívoro",
    "longitud_m": 12.0,
    "peso_kg": None,
    "altura_m": None,
}


def test_ficha_completa() -> None:
    assert ficha_completa(**BASE)


def test_ficha_incompleta_sin_medidas_o_sin_imagen() -> None:
    assert not ficha_completa(**(BASE | {"longitud_m": None}))
    assert not ficha_completa(**(BASE | {"tiene_imagen": False}))
    assert not ficha_completa(**(BASE | {"periodo": None}))
