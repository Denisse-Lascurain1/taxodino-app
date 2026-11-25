"""Pruebas de las reglas de limpieza del catálogo (sin red)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import limpieza as L  # noqa: E402

CLASIF = L.Clasificacion(
    por_clado={
        "Avialae": {"txn:arch", "txn:conf", "txn:passer"},
        "Aves": {"txn:passer"},
        "Theropoda": {"txn:trex", "txn:arch", "txn:conf", "txn:passer"},
        "Sauropodomorpha": {"txn:salta"},
        "Ornithischia": {"txn:igu", "txn:trice", "txn:lesotho"},
        "Ornithopoda": {"txn:igu"},
        "Ceratopsia": {"txn:trice"},
        "Silesauridae": {"txn:sile"},
    }
)

EPOCAS = L.epocas_desde_intervalos(
    [
        {"nam": "Late Cretaceous", "itp": "epoch", "eag": 100.5, "lag": 66},
        {"nam": "Early Cretaceous", "itp": "epoch", "eag": 143.1, "lag": 100.5},
        {"nam": "Late Jurassic", "itp": "epoch", "eag": 161.5, "lag": 143.1},
        {"nam": "Early Jurassic", "itp": "epoch", "eag": 201.4, "lag": 174.7},
        {"nam": "Jurassic", "itp": "period", "eag": 201.4, "lag": 143.1},
        {"nam": "Lopingian", "itp": "epoch", "eag": 259.9, "lag": 251.9},
    ]
)


def taxon(oid: str, **extra) -> dict:
    return {"oid": oid, "nam": oid.split(":")[1]} | extra


# --- Reglas de exclusión ---------------------------------------------------------------------


def test_conserva_ave_primitiva_mesozoica() -> None:
    archaeopteryx = taxon("txn:arch", fea=149.2, fla=145.06)
    assert L.motivo_exclusion_pbdb(archaeopteryx, CLASIF) is None
    assert L.grupo_de("txn:arch", CLASIF) == "ave"


def test_excluye_ave_moderna() -> None:
    gorrion = taxon("txn:passer", fea=3.6, fla=0.0117)
    assert L.motivo_exclusion_pbdb(gorrion, CLASIF) == L.MOTIVO_AVE_NO_MESOZOICA


def test_excluye_ave_sin_edad() -> None:
    assert L.motivo_exclusion_pbdb(taxon("txn:passer"), CLASIF) == L.MOTIVO_AVE_NO_MESOZOICA


def test_pterosaurio_no_tiene_grupo_de_dinosaurio() -> None:
    # Los pterosaurios no están en Dinosauria; si llegara uno, no cae en ningún grupo.
    assert L.grupo_de("txn:pteranodon", CLASIF) is None


def test_excluye_silesaurido() -> None:
    assert L.motivo_exclusion_pbdb(taxon("txn:sile"), CLASIF) == L.MOTIVO_NO_DINOSAURIO


def test_excluye_icnogenero_y_taxon_de_forma() -> None:
    assert L.motivo_exclusion_pbdb(taxon("txn:x", flg="I"), CLASIF) == L.MOTIVO_ICNOTAXON
    assert L.motivo_exclusion_pbdb(taxon("txn:x", flg="IF"), CLASIF) == L.MOTIVO_ICNOTAXON
    assert L.motivo_exclusion_pbdb(taxon("txn:x", flg="F"), CLASIF) == L.MOTIVO_FORMA


def test_excluye_dudosos_y_sinonimos() -> None:
    for estado in ("nomen dubium", "nomen nudum", "nomen vanum"):
        assert L.motivo_exclusion_pbdb(taxon("txn:x", tdf=estado), CLASIF) == L.MOTIVO_DUDOSO
    sinonimo = taxon("txn:x", tdf="subjective synonym of")
    assert L.motivo_exclusion_pbdb(sinonimo, CLASIF) == L.MOTIVO_SINONIMO


def test_conserva_dinosaurio_valido() -> None:
    assert L.motivo_exclusion_pbdb(taxon("txn:trex", fea=83.6, fla=72.2), CLASIF) is None


# --- Grupo ---------------------------------------------------------------------------------------


def test_grupos() -> None:
    assert L.grupo_de("txn:trex", CLASIF) == "teropodo"
    assert L.grupo_de("txn:salta", CLASIF) == "sauropodomorfo"
    assert L.grupo_de("txn:igu", CLASIF) == "ornitopodo"
    assert L.grupo_de("txn:trice", CLASIF) == "ceratopsio"
    assert L.grupo_de("txn:lesotho", CLASIF) == "ornitisquio_basal"


# --- Periodo -------------------------------------------------------------------------------------


def test_epocas_se_traducen_y_unifican() -> None:
    nombres = [e.nombre for e in EPOCAS]
    assert "Jurásico Inferior" in nombres  # "Early Jurassic" → Inferior (no "Temprano")
    assert "Cretácico Superior" in nombres
    assert "Lopingian" not in " ".join(nombres)
    assert all("Temprano" not in n and "Tardío" not in n for n in nombres)


def test_periodo_por_primera_aparicion() -> None:
    assert L.periodo_de(149.2, 145.06, EPOCAS) == "Jurásico Superior"
    assert L.periodo_de(83.6, 72.2, EPOCAS) == "Cretácico Superior"


def test_epocas_extremas_cuando_cruza_limite() -> None:
    assert L.epocas_extremas(105.0, 95.0, EPOCAS) == ("Cretácico Inferior", "Cretácico Superior")
    # El extremo reciente justo en un límite pertenece a la época más antigua de ese límite.
    assert L.epocas_extremas(150.0, 143.1, EPOCAS) is None
    assert L.epocas_extremas(150.0, 140.0, EPOCAS) == ("Jurásico Superior", "Cretácico Inferior")
    # Misma época o datos faltantes: no hay "entre".
    assert L.epocas_extremas(149.2, 145.06, EPOCAS) is None
    assert L.epocas_extremas(None, 90.0, EPOCAS) is None
    # Fuera de las épocas conocidas (hueco entre Jurásico Inferior y Superior en la prueba): None.
    assert L.epocas_extremas(170.0, 165.0, EPOCAS) is None


def test_periodo_vacio_si_cruza_limite_o_falta_dato() -> None:
    assert L.periodo_de(105.0, 95.0, EPOCAS) is None
    assert L.periodo_de(None, None, EPOCAS) is None


# --- Dieta, autoría y nombres --------------------------------------------------------------------


def test_dieta_general() -> None:
    assert L.dieta_general("carnivore") == "Carnívoro"
    assert L.dieta_general("piscivore, insectivore") == "Carnívoro"
    assert L.dieta_general("herbivore") == "Herbívoro"
    assert L.dieta_general("frugivore, granivore") == "Herbívoro"
    assert L.dieta_general("carnivore, omnivore") == "Omnívoro"
    assert L.dieta_general("insectivore, frugivore") == "Omnívoro"
    assert L.dieta_general(None) is None
    assert L.dieta_general("desconocido") is None


def test_autor_y_anio() -> None:
    assert L.autor_y_anio("Osborn 1905") == ("Osborn", 1905)
    assert L.autor_y_anio("(Marsh 1877)") == ("Marsh", 1877)
    assert L.autor_y_anio("Xu et al. 2001") == ("Xu et al.", 2001)
    assert L.autor_y_anio("sin año") == (None, None)
    assert L.autor_y_anio(None) == (None, None)


def test_normalizar_nombre() -> None:
    assert L.normalizar_nombre("  tyrannosaurus ") == "Tyrannosaurus"


def test_nombre_corresponde() -> None:
    assert L.nombre_corresponde("Saltasaurus", "Saltasaurus loricatus")
    assert L.nombre_corresponde("Iguanodon", "Iguanodon")
    assert not L.nombre_corresponde("Troodon", "Troodontidae")
    assert not L.nombre_corresponde("Troodon", None)


# --- Imágenes ------------------------------------------------------------------------------------


def test_licencias_libres() -> None:
    for libre in ("CC0", "CC BY 4.0", "CC BY-SA 3.0", "Public domain", "PD-old"):
        assert L.es_licencia_libre(libre), libre
    for no_libre in ("CC BY-NC 4.0", "CC BY-NC-SA 2.0", "CC BY-ND 4.0", "Fair use", "", None):
        assert not L.es_licencia_libre(no_libre), no_libre


def test_texto_plano() -> None:
    assert L.texto_plano('<a href="x">Ana&nbsp;Pérez</a>') == "Ana Pérez"
    assert L.texto_plano("<span></span>") is None


# --- Excepciones y Wikidata ----------------------------------------------------------------------

EXCEPCIONES = {"Changchunsaurus": {"ignorar_regla": "taxon_de_forma"}, "Balaur": {"articulo_eswiki": "X"}}


def test_excepcion_solo_anula_su_regla() -> None:
    assert L.excepcion_permite("Changchunsaurus", L.MOTIVO_FORMA, EXCEPCIONES)
    assert not L.excepcion_permite("Changchunsaurus", L.MOTIVO_ICNOTAXON, EXCEPCIONES)
    assert not L.excepcion_permite("Changchunsaurus", None, EXCEPCIONES)
    assert not L.excepcion_permite("Balaur", L.MOTIVO_FORMA, EXCEPCIONES)
    assert not L.excepcion_permite("Otro", L.MOTIVO_FORMA, EXCEPCIONES)


def cand(qid: str, pbdb: set[str] | None = None, titulo: str | None = None, especies=None) -> dict:
    return {"qid": qid, "pbdb": pbdb or set(), "titulo": titulo, "especies": especies or {}}


def test_elegir_item_prefiere_p842_igual() -> None:
    elegido = L.elegir_item_wikidata([cand("Q1", {"5"}), cand("Q2", {"9"}), cand("Q3")], 5)
    assert elegido["qid"] == "Q1"


def test_elegir_item_descarta_otro_p842_y_ambiguos() -> None:
    assert L.elegir_item_wikidata([cand("Q2", {"9"})], 5) is None
    assert L.elegir_item_wikidata([cand("Q3")], 5)["qid"] == "Q3"
    assert L.elegir_item_wikidata([cand("Q3"), cand("Q4")], 5) is None
    assert L.elegir_item_wikidata([], 5) is None


def test_articulo_por_sitelink() -> None:
    assert L.articulo_de_item(cand("Q1", titulo="Tyrannosaurus", especies={"T. rex": "Q9"})) == (
        "Tyrannosaurus",
        None,
        L.METODO_SITELINK_GENERO,
    )
    assert L.articulo_de_item(cand("Q2", especies={"Balaur bondoc": "Q7"})) == (
        "Balaur bondoc",
        "Q7",
        L.METODO_SITELINK_ESPECIE,
    )
    # Varias especies con artículo y ninguno del género: no se elige (se usa el respaldo).
    assert L.articulo_de_item(cand("Q3", especies={"A b": "Q1", "A c": "Q2"})) is None


def test_choque_gana_el_articulo_propio_no_la_redireccion() -> None:
    # «Hoplosaurus» redirige a «Struthiosaurus»: el artículo es de Struthiosaurus aunque H < S.
    quedan, excluidos = L.resolver_choques(
        [
            ("Hoplosaurus", "Hoplosaurus", "Struthiosaurus"),
            ("Struthiosaurus", "Struthiosaurus", "Struthiosaurus"),
            ("Centrosaurus", "Centrosaurus apertus", "Centrosaurus apertus"),
            ("Eucentrosaurus", "Eucentrosaurus", "Centrosaurus apertus"),
            ("Tyrannosaurus", "Tyrannosaurus", "Tyrannosaurus"),
        ]
    )
    assert quedan == {"Struthiosaurus", "Centrosaurus", "Tyrannosaurus"}
    assert excluidos == {"Hoplosaurus", "Eucentrosaurus"}


def test_choque_sin_articulo_directo_gana_orden_alfabetico() -> None:
    quedan, excluidos = L.resolver_choques([("B", "B", "Z"), ("A", "A", "Z")])
    assert quedan == {"A"} and excluidos == {"B"}


def test_especies_del_genero() -> None:
    nombres = {"Stegosaurus stenops", "Diracodon laticeps", "Stegosaurus ungulatus", "Stegosaurusx y"}
    assert L.especies_del_genero("Stegosaurus", nombres) == [
        "Stegosaurus stenops",
        "Stegosaurus ungulatus",
    ]


def test_especie_tipo_orden_de_fuentes() -> None:
    especies = ["Tyrannosaurus mcraeensis", "Tyrannosaurus rex"]
    assert L.elegir_especie_tipo("Tyrannosaurus", "Tyrannosaurus rex", set(), especies) == (
        "Tyrannosaurus rex",
        L.METODO_TIPO_PBDB,
    )
    assert L.elegir_especie_tipo("Tyrannosaurus", None, {"Tyrannosaurus rex"}, especies) == (
        "Tyrannosaurus rex",
        L.METODO_TIPO_WIKIDATA,
    )
    assert L.elegir_especie_tipo("Balaur", None, set(), ["Balaur bondoc"]) == (
        "Balaur bondoc",
        L.METODO_TIPO_UNICA,
    )


def test_especie_tipo_no_se_inventa() -> None:
    # Varias especies y ninguna fuente que diga cuál es la tipo: vacío.
    especies = ["Tyrannosaurus mcraeensis", "Tyrannosaurus rex"]
    assert L.elegir_especie_tipo("Tyrannosaurus", None, set(), especies) is None
    # Un tipo de otro género (error de la fuente) se descarta.
    assert L.elegir_especie_tipo("Lycorhinus", "Abrictosaurus consors", set(), []) is None
    # Wikidata ambiguo (dos tipos) tampoco cuenta.
    assert L.elegir_especie_tipo("X", None, {"X a", "X b"}, ["X a", "X b"]) is None


def test_nivel_dieta() -> None:
    assert L.nivel_dieta("piscivore", "Archaeopteryx", "Archaeopteryx") == "confirmada"
    assert L.nivel_dieta("carnivore", "Coelurosauria", "Tyrannosaurus") == "inferida por clado"
    assert L.nivel_dieta(None, None, "X") is None


# --- Curiosidades --------------------------------------------------------------------------------


def test_curiosidades_solo_con_datos_reales() -> None:
    curiosidades = L.curiosidades_de(
        "Iguanodon",
        "Mantell",
        1825,
        ["Bélgica", "Alemania", "Bélgica"],
        {"Wessex": 3, "Otra": 1},
        "fuente-taxon",
        "fuente-occs",
    )
    textos = [t for t, _ in curiosidades]
    assert "Iguanodon fue nombrado por Mantell en 1825." in textos
    assert "Se han encontrado fósiles de Iguanodon en 2 países: Alemania y Bélgica." in textos
    assert any("Wessex" in t and "3 registros" in t for t in textos)
    assert all(f in ("fuente-taxon", "fuente-occs") for _, f in curiosidades)


def test_sin_datos_no_hay_curiosidades() -> None:
    assert L.curiosidades_de("X", None, None, [], {}, "a", "b") == []


def test_formacion_con_un_solo_registro_no_genera_curiosidad() -> None:
    assert L.curiosidades_de("X", None, None, [], {"F": 1}, "a", "b") == []
