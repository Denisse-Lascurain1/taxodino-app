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
MOTIVO_ARTICULO_DE_OTRO_GENERO = (
    "Su título en Wikipedia redirige al artículo de otro género (Wikipedia lo trata como sinónimo)"
)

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
    MOTIVO_ARTICULO_DE_OTRO_GENERO,
]

# Claves que puede usar `ignorar_regla` en data/scripts/excepciones.json.
REGLAS_EXCEPCIONABLES = {
    "no_dinosaurio": MOTIVO_NO_DINOSAURIO,
    "icnotaxon": MOTIVO_ICNOTAXON,
    "taxon_de_forma": MOTIVO_FORMA,
    "dudoso": MOTIVO_DUDOSO,
    "sinonimo": MOTIVO_SINONIMO,
}

# Cómo se obtuvo el artículo de Wikipedia en español.
METODO_SITELINK_GENERO = "Sitelink eswiki del ítem del género en Wikidata"
METODO_SITELINK_ESPECIE = "Sitelink eswiki de la única especie con artículo"
METODO_TITULO = "Búsqueda por título (respaldo)"
METODO_EXCEPCION = "Excepción documentada"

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


def excepcion_permite(nombre: str, motivo: str | None, excepciones: dict) -> bool:
    """True si una excepción documentada anula `motivo` para este género."""
    if motivo is None:
        return False
    regla = excepciones.get(nombre, {}).get("ignorar_regla")
    return regla is not None and REGLAS_EXCEPCIONABLES.get(regla) == motivo


def elegir_item_wikidata(candidatos: list[dict], pbdb_id: int) -> dict | None:
    """Elige el ítem de Wikidata del género entre los que tienen ese P225 y descienden de Dinosauria.

    Cada candidato: {"qid", "pbdb": set de P842, "titulo": sitelink eswiki o None,
    "especies": {título: qid}}. Si alguno tiene P842 igual al id de PBDB, se usa ese; si no, solo
    cuentan los que no tienen P842 (uno con otro P842 es otro taxón). Si queda más de uno, es
    ambiguo y se devuelve None.
    """
    iguales = [c for c in candidatos if str(pbdb_id) in c["pbdb"]]
    grupo = iguales or [c for c in candidatos if not c["pbdb"]]
    return grupo[0] if len(grupo) == 1 else None


def articulo_de_item(item: dict) -> tuple[str, str | None, str] | None:
    """(título, QID del artículo si es de una especie, método) a partir de los sitelinks eswiki."""
    if item.get("titulo"):
        return item["titulo"], None, METODO_SITELINK_GENERO
    especies = item.get("especies") or {}
    if len(especies) == 1:
        titulo, qid = next(iter(especies.items()))
        return titulo, qid, METODO_SITELINK_ESPECIE
    return None


def resolver_choques(asignaciones: list[tuple[str, str, str]]) -> tuple[set[str], set[str]]:
    """Reparte los artículos cuando varios géneros llegan al mismo artículo final.

    `asignaciones`: (género, título de origen, título final tras redirecciones). Un artículo es del
    género cuyo título de origen NO es una redirección (origen == final); los géneros que llegan por
    redirección se excluyen. Si ninguno llega directo, gana el primero en orden alfabético.
    Devuelve (géneros que se quedan, géneros excluidos).
    """
    por_final: dict[str, list[tuple[str, str]]] = {}
    for genero, origen, final in asignaciones:
        por_final.setdefault(final, []).append((genero, origen))
    quedan, excluidos = set(), set()
    for final, grupo in por_final.items():
        directos = sorted(g for g, origen in grupo if origen == final)
        ganador = directos[0] if directos else sorted(g for g, _ in grupo)[0]
        quedan.add(ganador)
        excluidos |= {g for g, _ in grupo if g != ganador}
    return quedan, excluidos


METODO_TIPO_PBDB = "PBDB: especie tipo registrada (type_taxon)"
METODO_TIPO_WIKIDATA = "Wikidata: tipo nomenclatural (P427)"
METODO_TIPO_UNICA = "PBDB: única especie válida del género"


def especies_del_genero(genero: str, nombres: set[str] | list[str]) -> list[str]:
    """Especies válidas que pertenecen al género (descarta combinaciones de otros géneros)."""
    return sorted({n for n in nombres if n.startswith(genero + " ")})


def elegir_especie_tipo(
    genero: str, tipo_pbdb: str | None, tipos_wikidata: set[str], especies: list[str]
) -> tuple[str, str] | None:
    """(especie tipo, método) con este orden: PBDB, Wikidata P427 y, si el género tiene una sola
    especie válida, esa. Solo se aceptan especies del mismo género. Si nada aplica: None."""
    if tipo_pbdb and tipo_pbdb.startswith(genero + " "):
        return tipo_pbdb, METODO_TIPO_PBDB
    del_genero = sorted(t for t in tipos_wikidata if t.startswith(genero + " "))
    if len(del_genero) == 1:
        return del_genero[0], METODO_TIPO_WIKIDATA
    if len(especies) == 1:
        return especies[0], METODO_TIPO_UNICA
    return None


def nivel_dieta(jdt: str | None, base: str | None, genero: str) -> str | None:
    """'confirmada' si PBDB registró la dieta en el propio género; 'inferida por clado' si la hereda."""
    if not jdt:
        return None
    return "confirmada" if base == genero else "inferida por clado"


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


def epocas_extremas(fea: float | None, fla: float | None, epocas: list[Epoca]) -> tuple[str, str] | None:
    """Si la primera aparición [fla, fea] cruza épocas: (época del extremo antiguo, del reciente).

    Devuelve None si falta un dato o si ambos extremos caen en la misma época (entonces `periodo_de`
    ya da una sola época). Los límites se asignan como en el ICS: el inicio de una época pertenece a ella.
    """
    if fea is None or fla is None:
        return None

    def epoca_de(edad: float, incluye_inicio: bool) -> str | None:
        for e in epocas:
            dentro_inicio = edad <= e.inicio_ma if incluye_inicio else edad < e.inicio_ma
            dentro_fin = edad > e.fin_ma if incluye_inicio else edad >= e.fin_ma
            if dentro_inicio and dentro_fin:
                return e.nombre
        return None

    antigua = epoca_de(float(fea), incluye_inicio=True)
    reciente = epoca_de(float(fla), incluye_inicio=False)
    if antigua and reciente and antigua != reciente:
        return antigua, reciente
    return None


# --- Tipo de imagen (ADR-0019) -------------------------------------------------------------------
# Se deduce SOLO de las categorías de Commons y del nombre del archivo; si nada coincide, None (la app
# no muestra tipo). El orden importa: «skeletal diagram» es diagrama aunque diga «skeletal», y
# «fossil illustrations» de material conocido es diagrama aunque diga «fossil».
TIPO_MAPA = "mapa"
TIPO_MODELO = "modelo"
TIPO_DIAGRAMA = "diagrama"
TIPO_ILUSTRACION = "ilustracion"
TIPO_FOSIL = "fosil"
TIPOS_IMAGEN = (TIPO_FOSIL, TIPO_ILUSTRACION, TIPO_DIAGRAMA, TIPO_MODELO, TIPO_MAPA)
REGLAS_TIPO_IMAGEN: list[tuple[str, re.Pattern[str]]] = [
    (TIPO_MAPA, re.compile(r"\bmaps?\b|\blocality maps?\b|distribution|paleogeograph", re.I)),
    # Esculturas y modelos (parques, museos): antes que «fósil», porque suelen estar en un museo.
    (TIPO_MODELO, re.compile(r"\bmodels?\b|sculptures?|statues?|jurapark|dino-?park", re.I)),
    (
        TIPO_DIAGRAMA,
        re.compile(
            r"diagram|known material|skeletal (reconstruction|restoration)s?|size comparison"
            r"|scale (chart|comparison)|cladogram|silhouette|fossil illustrations|scientific illustrations"
            r"|(plates?|figures?) (from|of|in)\b",
            re.I,
        ),
    ),
    (
        TIPO_ILUSTRACION,
        re.compile(
            r"life restorations?|paleo-?art|palaeo-?art|paleo-?illustration|palaeo-?illustration"
            r"|\brestorations?\b|reconstructions? of|illustrations? by|paintings?|drawings?"
            r"|digital art|artwork|nobu tamura",
            re.I,
        ),
    ),
    (
        TIPO_FOSIL,
        re.compile(
            r"fossils?|skeletons?|skulls?|specimens?|holotypes?|bones?|vertebra|teeth|tooth|claws?"
            r"|femur|mandible|jaw|eggs?|casts? of|mounted|mounts?\b|museum",
            re.I,
        ),
    ),
]


def tipo_de_imagen(categorias: list[str], archivo: str = "") -> str | None:
    """Tipo de imagen según sus categorías de Commons (y, si no basta, el nombre del archivo)."""
    for textos in (categorias, [archivo]):
        for tipo, patron in REGLAS_TIPO_IMAGEN:
            if any(patron.search(t) for t in textos if t):
                return tipo
    return None


def orientacion(ancho: int | None, alto: int | None) -> str | None:
    """'horizontal' (≥ 1,2:1), 'vertical' (≤ 1:1,2) o 'cuadrada' (entre ambas)."""
    if not ancho or not alto:
        return None
    proporcion = ancho / alto
    if proporcion >= 1.2:
        return "horizontal"
    if proporcion <= 1 / 1.2:
        return "vertical"
    return "cuadrada"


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
