"""Reglas de limpieza del catálogo (funciones puras, sin red). Ver ADR-0008 y la skill taxodino-datos.

Nada de lo que hay aquí inventa valores: o se deriva directamente de un dato de la fuente,
o se devuelve None.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

# --- Motivos de exclusión, en el orden en que se aplican las reglas ---------------------------
MOTIVO_NO_DINOSAURIO = "No es dinosaurio (silesáurido dentro de Dinosauria en PBDB)"
MOTIVO_ICNOTAXON = "Icnogénero (huellas u otras trazas)"
MOTIVO_FORMA = "Taxón de forma (p. ej. oogénero: huevos)"
MOTIVO_DUDOSO = "De dudosa validez (nomen dubium, nudum o vanum)"
MOTIVO_SINONIMO = "Sinónimo o nombre reemplazado (cuenta el género válido)"
MOTIVO_AVE_NO_MESOZOICA = "Ave sin registro mesozoico (no es un ave primitiva)"
MOTIVO_DUPLICADO = "Duplicado por nombre científico"
MOTIVO_SIN_WIKIPEDIA = "Sin artículo en Wikipedia en español (ADR-0008)"
MOTIVO_WIKIPEDIA_NO_CORRESPONDE = "El artículo de Wikipedia no corresponde a este dinosaurio"

ORDEN_MOTIVOS = [
    MOTIVO_NO_DINOSAURIO,
    MOTIVO_ICNOTAXON,
    MOTIVO_FORMA,
    MOTIVO_DUDOSO,
    MOTIVO_SINONIMO,
    MOTIVO_AVE_NO_MESOZOICA,
    MOTIVO_DUPLICADO,
    MOTIVO_SIN_WIKIPEDIA,
    MOTIVO_WIKIPEDIA_NO_CORRESPONDE,
]

ESTADOS_DUDOSOS = {"nomen dubium", "nomen nudum", "nomen vanum"}
ESTADOS_SINONIMO = {"subjective synonym of", "objective synonym of", "replaced by"}

# Fin del Mesozoico (límite Cretácico-Paleógeno), en millones de años.
FIN_MESOZOICO_MA = 66.0

# Grupo → clados de PBDB, en orden de prioridad (el primero que contiene al género gana).
CLADOS_POR_GRUPO: list[tuple[str, tuple[str, ...]]] = [
    ("ave", ("Avialae", "Aves")),
    ("teropodo", ("Theropoda",)),
    ("sauropodomorfo", ("Sauropodomorpha",)),
    ("ceratopsio", ("Ceratopsia",)),
    ("paquicefalosaurio", ("Pachycephalosauria",)),
    ("estegosaurio", ("Stegosauria",)),
    ("anquilosaurio", ("Ankylosauria",)),
    ("ornitopodo", ("Ornithopoda",)),
    ("ornitisquio_basal", ("Ornithischia",)),
]
CLADOS_EXCLUIDOS = ("Silesauridae",)

# Traducción de los periodos de PBDB (escala ICS). "Early" → "Inferior", "Late" → "Superior".
TRADUCCION_PERIODO = {"Triassic": "Triásico", "Jurassic": "Jurásico", "Cretaceous": "Cretácico"}
TRADUCCION_EPOCA = {"Early": "Inferior", "Middle": "Medio", "Late": "Superior"}

# Dieta de PBDB (campo `jdt`) → dieta general. La lista original se conserva en `fuentes`.
DIETA_ANIMAL = {"carnivore", "piscivore", "insectivore"}
DIETA_VEGETAL = {"herbivore", "granivore", "frugivore", "folivore", "browser", "grazer"}


@dataclass
class Epoca:
    nombre: str  # en español, p. ej. "Jurásico Superior"
    inicio_ma: float
    fin_ma: float


@dataclass
class Clasificacion:
    """Conjuntos de identificadores PBDB (`oid`) por clado."""

    por_clado: dict[str, set[str]] = field(default_factory=dict)

    def contiene(self, clado: str, oid: str) -> bool:
        return oid in self.por_clado.get(clado, set())


def normalizar_nombre(nombre: str) -> str:
    """Quita espacios sobrantes y pone mayúscula inicial: ' tyrannosaurus ' → 'Tyrannosaurus'."""
    limpio = " ".join(nombre.split())
    return limpio[:1].upper() + limpio[1:]


def grupo_de(oid: str, clasif: Clasificacion) -> str | None:
    """Grupo del género según su clado en PBDB, o None si no cae en ninguno."""
    for grupo, clados in CLADOS_POR_GRUPO:
        if any(clasif.contiene(c, oid) for c in clados):
            return grupo
    return None


def motivo_exclusion_pbdb(taxon: dict, clasif: Clasificacion) -> str | None:
    """Aplica las reglas que solo necesitan los datos de PBDB. None = se conserva."""
    oid = taxon["oid"]
    if any(clasif.contiene(c, oid) for c in CLADOS_EXCLUIDOS):
        return MOTIVO_NO_DINOSAURIO
    banderas = taxon.get("flg") or ""
    if "I" in banderas:
        return MOTIVO_ICNOTAXON
    if "F" in banderas:
        return MOTIVO_FORMA
    estado = taxon.get("tdf")
    if estado in ESTADOS_DUDOSOS:
        return MOTIVO_DUDOSO
    if estado in ESTADOS_SINONIMO:
        return MOTIVO_SINONIMO
    if grupo_de(oid, clasif) == "ave":
        primera_aparicion = taxon.get("fea")
        if primera_aparicion is None or float(primera_aparicion) <= FIN_MESOZOICO_MA:
            return MOTIVO_AVE_NO_MESOZOICA
    return None


def epocas_desde_intervalos(intervalos: list[dict]) -> list[Epoca]:
    """Convierte las épocas mesozoicas de PBDB ("Late Jurassic") a español ("Jurásico Superior")."""
    epocas = []
    for iv in intervalos:
        if iv.get("itp") != "epoch":
            continue
        partes = iv["nam"].split()
        if len(partes) == 2 and partes[0] in TRADUCCION_EPOCA and partes[1] in TRADUCCION_PERIODO:
            nombre = f"{TRADUCCION_PERIODO[partes[1]]} {TRADUCCION_EPOCA[partes[0]]}"
            epocas.append(Epoca(nombre, float(iv["eag"]), float(iv["lag"])))
    return sorted(epocas, key=lambda e: -e.inicio_ma)


def periodo_de(fea: float | None, fla: float | None, epocas: list[Epoca]) -> str | None:
    """Época que contiene por completo el intervalo de primera aparición [fla, fea].

    Si el intervalo cruza el límite entre dos épocas, no se elige ninguna (None).
    """
    if fea is None or fla is None:
        return None
    for e in epocas:
        if e.fin_ma <= float(fla) and float(fea) <= e.inicio_ma:
            return e.nombre
    return None


def dieta_general(jdt: str | None) -> str | None:
    """'carnivore' → 'Carnívoro'; 'herbivore' → 'Herbívoro'; mezcla de ambos u 'omnivore' → 'Omnívoro'."""
    if not jdt:
        return None
    terminos = {t.strip() for t in jdt.split(",") if t.strip()}
    if "omnivore" in terminos:
        return "Omnívoro"
    animal = bool(terminos & DIETA_ANIMAL)
    vegetal = bool(terminos & DIETA_VEGETAL)
    if animal and vegetal:
        return "Omnívoro"
    if animal:
        return "Carnívoro"
    if vegetal:
        return "Herbívoro"
    return None


def autor_y_anio(att: str | None) -> tuple[str | None, int | None]:
    """'Osborn 1905' → ('Osborn', 1905); '(Marsh 1877)' → ('Marsh', 1877). Sin año → (None, None)."""
    if not att:
        return None, None
    texto = att.strip().strip("()").strip()
    m = re.match(r"^(?P<autor>.+?)\s+(?P<anio>1[6-9]\d\d|20\d\d)$", texto)
    if not m:
        return None, None
    return m.group("autor").strip(), int(m.group("anio"))


def nombre_corresponde(genero: str, nombre_taxon_wikidata: str | None) -> bool:
    """El taxón de Wikidata (P225) es el género o una especie de ese género."""
    if not nombre_taxon_wikidata:
        return False
    return nombre_taxon_wikidata == genero or nombre_taxon_wikidata.startswith(genero + " ")


def es_licencia_libre(licencia_corta: str | None) -> bool:
    """Solo CC0, CC BY, CC BY-SA y dominio público (nada NC ni ND)."""
    if not licencia_corta:
        return False
    lic = licencia_corta.strip().lower()
    if "nc" in lic.replace("-", " ").split() or "nd" in lic.replace("-", " ").split():
        return False
    return (
        lic.startswith("cc0")
        or lic.startswith("cc by")
        or lic.startswith("cc-by")
        or lic.startswith("public domain")
        or lic.startswith("pd")
    )


def texto_plano(valor: str | None) -> str | None:
    """Quita etiquetas HTML y entidades (Commons devuelve el autor en HTML)."""
    if not valor:
        return None
    sin_etiquetas = re.sub(r"<[^>]+>", " ", valor)
    limpio = " ".join(html.unescape(sin_etiquetas).split())
    return limpio or None


def lista_en_espanol(elementos: list[str]) -> str:
    """['A'] → 'A'; ['A', 'B'] → 'A y B'; ['A', 'B', 'C'] → 'A, B y C'."""
    if len(elementos) <= 1:
        return "".join(elementos)
    return ", ".join(elementos[:-1]) + " y " + elementos[-1]


def curiosidades_de(
    nombre: str,
    autor: str | None,
    anio: int | None,
    paises: list[str],
    formaciones: dict[str, int],
    fuente_taxon: str,
    fuente_ocurrencias: str,
) -> list[tuple[str, str]]:
    """Curiosidades derivadas SOLO de datos reales de PBDB. Devuelve (texto, fuente)."""
    resultado: list[tuple[str, str]] = []
    if autor and anio:
        resultado.append((f"{nombre} fue nombrado por {autor} en {anio}.", fuente_taxon))
    if paises:
        unicos = sorted(set(paises))
        if len(unicos) == 1:
            texto = f"Sus fósiles se han encontrado en {unicos[0]}."
        else:
            texto = (
                f"Se han encontrado fósiles de {nombre} en {len(unicos)} países: {lista_en_espanol(unicos)}."
            )
        resultado.append((texto, fuente_ocurrencias))
    if formaciones:
        formacion, n = max(formaciones.items(), key=lambda kv: (kv[1], kv[0]))
        if n >= 2:
            resultado.append(
                (
                    f"La formación geológica con más hallazgos registrados es {formacion} "
                    f"({n} registros en la Paleobiology Database).",
                    fuente_ocurrencias,
                )
            )
    return resultado
