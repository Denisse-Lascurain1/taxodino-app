"""Construye el catálogo de Taxodino desde fuentes abiertas (ADR-0008).

Uso (desde la raíz):  backend/.venv/Scripts/python data/scripts/construir_catalogo.py

Etapas:
 1. PBDB: géneros bajo Dinosauria, clados de cada grupo y épocas geológicas.
 2. Reglas de limpieza (limpieza.py) y excepciones documentadas (excepciones.json).
 3. Artículo de Wikipedia ES: por el sitelink "eswiki" del ítem de Wikidata del taxón (P225, bajo
    Dinosauria, con P842 = id de PBDB si existe); la búsqueda por título es solo el respaldo.
 4. Wikidata: altura, longitud, masa e imagen P18.  Commons: autor y licencia de la imagen.
 5. Wikipedia ES (API de resumen): descripción.
 6. PBDB: ocurrencias (registros fósiles) y países (Wikidata).
 7. Curiosidades, archivos de salida, reporte y atribución en data/clean/.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import limpieza as L
from cliente_http import RAIZ, ClienteHTTP

PBDB = "https://paleobiodb.org/data1.2/"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
WIKIPEDIA_API = "https://es.wikipedia.org/w/api.php"
WIKIPEDIA_RESUMEN = "https://es.wikipedia.org/api/rest_v1/page/summary/"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
SALIDA = RAIZ / "data" / "clean"
EXCEPCIONES = Path(__file__).resolve().parent / "excepciones.json"

LIC_PBDB = "CC BY 4.0"
LIC_WIKIDATA = "CC0 1.0"
LIC_WIKIPEDIA = "CC BY-SA 4.0"

# Códigos de país de PBDB que no coinciden con ISO 3166-1.
CODIGOS_PBDB_A_ISO = {"UK": "GB", "AA": "AQ"}

COLUMNAS_DINO = [
    "nombre",
    "nombre_cientifico",
    "grupo",
    "periodo",
    "dieta",
    "altura_m",
    "longitud_m",
    "peso_kg",
    "descripcion",
    "fuente_descripcion",
    "wikidata_id",
    "pbdb_id",
    "descubridor",
    "anio_descubrimiento",
    "articulo_wikipedia",
    "metodo_articulo",
    "especie_tipo",
    "especies",  # especies válidas de PBDB separadas por "; "
    "fuentes",
]


def url_taxon_pbdb(oid: str) -> str:
    return f"https://paleobiodb.org/classic/basicTaxonInfo?taxon_no={oid.split(':')[1]}"


def fuente(nombre: str, url: str, licencia: str) -> dict[str, str]:
    return {"fuente": nombre, "url": url, "licencia": licencia}


def en_lotes(elementos: list, tamano: int):
    for i in range(0, len(elementos), tamano):
        yield elementos[i : i + tamano]


def valor_sparql(fila: dict, campo: str) -> str | None:
    return fila.get(campo, {}).get("value")


def qid_de(uri: str | None) -> str | None:
    return uri.rsplit("/", 1)[1] if uri else None


# --- 1. PBDB ------------------------------------------------------------------------------------
def cargar_pbdb(c: ClienteHTTP) -> tuple[list[dict], L.Clasificacion, list[L.Epoca]]:
    generos = c.obtener_json(
        "pbdb",
        PBDB + "taxa/list.json",
        {
            "base_name": "Dinosauria",
            "rank": "genus",
            "taxon_status": "all",
            "pres": "all",
            # etbasis: en qué taxón se registró cada dato ecológico (dieta confirmada o heredada).
            "show": "class,attr,app,ecospace,etbasis,flag",
            "limit": "all",
        },
    )["records"]
    clasif = L.Clasificacion()
    clados = {c for _, cs in L.CLADOS_POR_GRUPO for c in cs} | set(L.CLADOS_EXCLUIDOS)
    for clado in sorted(clados):
        r = c.obtener_json(
            "pbdb",
            PBDB + "taxa/list.json",
            {"base_name": clado, "rank": "genus", "taxon_status": "all", "pres": "all", "limit": "all"},
        )
        clasif.por_clado[clado] = {x["oid"] for x in (r or {}).get("records", [])}
    intervalos = c.obtener_json(
        "pbdb", PBDB + "intervals/list.json", {"scale_id": "1", "max_ma": "260", "min_ma": "60"}
    )["records"]
    return generos, clasif, L.epocas_desde_intervalos(intervalos)


# --- 3. Artículo de Wikipedia ES -----------------------------------------------------------------
def items_por_nombre(c: ClienteHTTP, nombres: list[str]) -> dict[str, list[dict]]:
    """género → ítems de Wikidata con ese P225 que descienden de Dinosauria, con sus sitelinks eswiki."""
    resultado: dict[str, dict[str, dict]] = defaultdict(dict)
    for lote in en_lotes(sorted(nombres), 40):
        valores = " ".join(json.dumps(n) for n in lote)
        consulta = f"""
SELECT ?nombre ?item ?pbdb ?titulo ?esp ?espTitulo WHERE {{
  VALUES ?nombre {{ {valores} }}
  ?item wdt:P225 ?nombre .
  FILTER EXISTS {{ ?item wdt:P171* wd:Q430 }}
  OPTIONAL {{ ?item wdt:P842 ?pbdb }}
  OPTIONAL {{ ?art schema:about ?item ; schema:isPartOf <https://es.wikipedia.org/> ; schema:name ?titulo }}
  OPTIONAL {{ ?esp wdt:P171 ?item ; wdt:P105 wd:Q7432 .
             ?art2 schema:about ?esp ; schema:isPartOf <https://es.wikipedia.org/> ;
                   schema:name ?espTitulo }}
}}"""
        r = c.obtener_json("wikidata", WIKIDATA_SPARQL, {"query": consulta, "format": "json"})
        for fila in r["results"]["bindings"]:
            nombre, qid = valor_sparql(fila, "nombre"), qid_de(valor_sparql(fila, "item"))
            item = resultado[nombre].setdefault(
                qid, {"qid": qid, "pbdb": set(), "titulo": None, "especies": {}}
            )
            if valor_sparql(fila, "pbdb"):
                item["pbdb"].add(valor_sparql(fila, "pbdb"))
            if valor_sparql(fila, "titulo"):
                item["titulo"] = valor_sparql(fila, "titulo")
            if valor_sparql(fila, "espTitulo"):
                item["especies"][valor_sparql(fila, "espTitulo")] = qid_de(valor_sparql(fila, "esp"))
    return {n: list(items.values()) for n, items in resultado.items()}


def buscar_por_titulo(c: ClienteHTTP, titulos: list[str]) -> dict[str, tuple[str, str]]:
    """título buscado → (título final del artículo, QID). Sigue redirecciones; sin desambiguaciones."""
    encontrados: dict[str, tuple[str, str]] = {}
    for lote in en_lotes(titulos, 50):
        r = c.obtener_json(
            "wikipedia",
            WIKIPEDIA_API,
            {
                "action": "query",
                "format": "json",
                "formatversion": "2",
                "redirects": "1",
                "prop": "pageprops",
                "ppprop": "wikibase_item|disambiguation",
                "titles": "|".join(lote),
            },
        )["query"]
        mapa = {n: n for n in lote}
        for paso in ("normalized", "redirects"):
            for d in r.get(paso, []):
                for origen, destino in list(mapa.items()):
                    if destino == d["from"]:
                        mapa[origen] = d["to"]
        paginas = {p["title"]: p for p in r.get("pages", [])}
        for buscado, titulo in mapa.items():
            p = paginas.get(titulo)
            if not p or p.get("missing") or p.get("ns") != 0:
                continue
            props = p.get("pageprops", {})
            if "disambiguation" in props or "wikibase_item" not in props:
                continue
            encontrados[buscado] = (p["title"], props["wikibase_item"])
    return encontrados


def consultar_wikidata(c: ClienteHTTP, qids: list[str]) -> dict[str, dict]:
    """QID → {taxones, es_dinosaurio, altura, longitud, masa, imagen}."""
    datos: dict[str, dict] = {}
    for lote in en_lotes(sorted(set(qids)), 40):
        valores = " ".join(f"wd:{q}" for q in lote)
        consulta = f"""
SELECT ?item ?taxon (MAX(?alt) AS ?altura) (MAX(?lon) AS ?longitud) (MAX(?mas) AS ?masa)
       (MIN(STR(?img)) AS ?imagen) (MAX(?dino) AS ?esDino) WHERE {{
  VALUES ?item {{ {valores} }}
  OPTIONAL {{ ?item wdt:P225 ?taxon }}
  OPTIONAL {{ ?item wdt:P171* wd:Q430 . BIND(1 AS ?dino) }}
  OPTIONAL {{ ?item p:P2048/psn:P2048/wikibase:quantityAmount ?alt }}
  OPTIONAL {{ ?item p:P2043/psn:P2043/wikibase:quantityAmount ?lon }}
  OPTIONAL {{ ?item p:P2067/psn:P2067/wikibase:quantityAmount ?mas }}
  OPTIONAL {{ ?item wdt:P18 ?img }}
}} GROUP BY ?item ?taxon"""
        r = c.obtener_json("wikidata", WIKIDATA_SPARQL, {"query": consulta, "format": "json"})
        for fila in r["results"]["bindings"]:
            qid = qid_de(valor_sparql(fila, "item"))
            d = datos.setdefault(
                qid,
                {
                    "taxones": set(),
                    "es_dinosaurio": False,
                    "altura": None,
                    "longitud": None,
                    "masa": None,
                    "imagen": None,
                },
            )
            if valor_sparql(fila, "taxon"):
                d["taxones"].add(valor_sparql(fila, "taxon"))
            d["es_dinosaurio"] |= valor_sparql(fila, "esDino") == "1"
            for campo in ("altura", "longitud", "masa", "imagen"):
                v = valor_sparql(fila, campo)
                if v is not None and d[campo] is None:
                    d[campo] = v
    return datos


# --- 4. Commons ----------------------------------------------------------------------------------
# Anchos de miniatura que se piden a Commons (ADR-0019). Commons solo sirve anchos estándar y redondea
# hacia arriba: 600 → 960 px (lista y tarjetas) y 1200 → 1280 px (ficha). Si el original es más
# chico, devuelve el original (no lo agranda).
ANCHO_LISTA = 600
ANCHO_FICHA = 1200


def info_commons(c: ClienteHTTP, lote: list[str], ancho: int) -> dict[str, dict]:
    """archivo → imageinfo (url, tamaño, tipo MIME, metadatos y miniatura del ancho pedido)."""
    r = c.obtener_json(
        "commons",
        COMMONS_API,
        {
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": str(ancho),
            "titles": "|".join(f"File:{a}" for a in lote),
        },
    )["query"]
    mapa = {f"File:{a}": a for a in lote}
    for d in r.get("normalized", []):
        if d["from"] in mapa:
            mapa[d["to"]] = mapa.pop(d["from"])
    resultado = {}
    for p in r.get("pages", []):
        archivo = mapa.get(p["title"])
        info = (p.get("imageinfo") or [None])[0]
        if archivo and info:
            resultado[archivo] = info
    return resultado


def consultar_commons(c: ClienteHTTP, archivos: list[str]) -> tuple[dict[str, dict], dict[str, str]]:
    """(archivo → datos de imagen libre, archivo → motivo de rechazo)."""
    imagenes: dict[str, dict] = {}
    rechazadas: dict[str, str] = {}
    for lote in en_lotes(sorted(set(archivos)), 50):
        lista = info_commons(c, lote, ANCHO_LISTA)
        ficha = info_commons(c, lote, ANCHO_FICHA)
        for archivo, info in lista.items():
            meta = info.get("extmetadata", {})
            licencia = L.texto_plano(meta.get("LicenseShortName", {}).get("value"))
            autor = L.texto_plano(meta.get("Artist", {}).get("value"))
            if not L.es_licencia_libre(licencia):
                rechazadas[archivo] = licencia or "sin licencia"
                continue
            if not autor:
                rechazadas[archivo] = "sin autor"
                continue
            categorias = [x for x in (meta.get("Categories", {}).get("value") or "").split("|") if x]
            imagenes[archivo] = {
                "url": info["url"],
                "miniatura": info.get("thumburl"),
                "miniatura_grande": (ficha.get(archivo) or {}).get("thumburl"),
                "ancho": info.get("width") or None,
                "alto": info.get("height") or None,
                "tipo": L.tipo_de_imagen(categorias, archivo),
                "autor": autor,
                "licencia": licencia,
                "url_fuente": info["descriptionurl"],
                "categorias": categorias,  # solo para el reporte; no se guarda en el CSV
                "mime": info.get("mime"),
            }
    return imagenes, rechazadas


# --- 5. Wikipedia: resumen -----------------------------------------------------------------------
def resumen(c: ClienteHTTP, titulo: str) -> tuple[str | None, str | None]:
    r = c.obtener_json("wikipedia_rest", WIKIPEDIA_RESUMEN + quote(titulo.replace(" ", "_"), safe=""))
    if not r or r.get("type") != "standard" or not r.get("extract"):
        return None, None
    url = r.get("content_urls", {}).get("desktop", {}).get("page")
    return r["extract"].strip(), url


# --- 6. Ocurrencias y países ---------------------------------------------------------------------
def cargar_especies(c: ClienteHTTP) -> dict[str, set[str]]:
    """género → nombres de sus especies válidas (aceptadas) en PBDB."""
    registros = c.obtener_json(
        "pbdb",
        PBDB + "taxa/list.json",
        {
            "base_name": "Dinosauria",
            "rank": "species",
            "taxon_status": "accepted",
            "show": "class",
            "limit": "all",
        },
    )["records"]
    por_genero: dict[str, set[str]] = defaultdict(set)
    for r in registros:
        por_genero[r.get("gnl") or r["nam"].split()[0]].add(r["nam"])
    return por_genero


def tipos_wikidata(c: ClienteHTTP, qids: list[str]) -> dict[str, set[str]]:
    """QID del género → nombres (P225) de su tipo nomenclatural (P427)."""
    tipos: dict[str, set[str]] = defaultdict(set)
    for lote in en_lotes(sorted(set(qids)), 100):
        valores = " ".join("wd:" + q for q in lote)
        consulta = (
            f"SELECT ?item ?nombre WHERE {{ VALUES ?item {{ {valores} }} "
            "?item wdt:P427 ?tipo . ?tipo wdt:P225 ?nombre . }"
        )
        r = c.obtener_json("wikidata", WIKIDATA_SPARQL, {"query": consulta, "format": "json"})
        for fila in r["results"]["bindings"]:
            tipos[qid_de(valor_sparql(fila, "item"))].add(valor_sparql(fila, "nombre"))
    return tipos


def cargar_ocurrencias(c: ClienteHTTP) -> list[dict]:
    return c.obtener_json(
        "pbdb",
        PBDB + "occs/list.json",
        {
            "base_name": "Dinosauria",
            "max_ma": "252",
            "min_ma": "66",
            "show": "coords,loc,strat,classext",
            "limit": "all",
        },
    )["records"]


def cargar_paises(c: ClienteHTTP) -> dict[str, dict]:
    consulta = """
SELECT ?pais ?iso ?nombre ?continente ?coord WHERE {
  ?pais wdt:P297 ?iso .
  FILTER NOT EXISTS { ?pais wdt:P576 ?disuelto }
  ?pais rdfs:label ?nombre FILTER(lang(?nombre) = 'es')
  OPTIONAL { ?pais wdt:P30 ?c . ?c rdfs:label ?continente FILTER(lang(?continente) = 'es') }
  OPTIONAL { ?pais wdt:P625 ?coord }
}"""
    r = c.obtener_json("wikidata", WIKIDATA_SPARQL, {"query": consulta, "format": "json"})
    por_iso: dict[str, list[dict]] = defaultdict(list)
    for fila in r["results"]["bindings"]:
        por_iso[valor_sparql(fila, "iso")].append(fila)
    paises = {}
    for iso, filas in por_iso.items():
        # Si hay varios elementos con el mismo código, el de QID más bajo; continente en orden alfabético.
        filas.sort(
            key=lambda f: (
                int(valor_sparql(f, "pais").rsplit("Q", 1)[1]),
                valor_sparql(f, "continente") or "~",
            )
        )
        f = filas[0]
        lat = lng = None
        coord = valor_sparql(f, "coord")
        if coord and coord.startswith("Point("):
            lng_txt, lat_txt = coord[6:-1].split()
            lat, lng = round(float(lat_txt), 4), round(float(lng_txt), 4)
        paises[iso] = {
            "nombre": valor_sparql(f, "nombre"),
            "iso": iso,
            "continente": valor_sparql(f, "continente"),
            "lat": lat,
            "lng": lng,
            "wikidata": valor_sparql(f, "pais"),
        }
    return paises


# --- Salidas -------------------------------------------------------------------------------------
def escribir_csv(nombre: str, filas: list[dict], columnas: list[str]) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with (SALIDA / nombre).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columnas, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for fila in filas:
            w.writerow({k: ("" if fila.get(k) is None else fila[k]) for k in columnas})


def leer_catalogo_anterior() -> dict[str, str]:
    """nombre → artículo de Wikipedia de la corrida anterior (para comparar)."""
    archivo = SALIDA / "dinosaurios_limpio.csv"
    if not archivo.exists():
        return {}
    with archivo.open(encoding="utf-8", newline="") as f:
        return {r["nombre_cientifico"]: r.get("articulo_wikipedia", "") for r in csv.DictReader(f)}


def numero(v: str | None, decimales: int = 2) -> float | None:
    if v is None:
        return None
    x = round(float(v), decimales)
    return x if x > 0 else None


def main() -> None:
    excepciones = {
        k: v for k, v in json.loads(EXCEPCIONES.read_text(encoding="utf-8")).items() if k[0] != "_"
    }
    anterior = leer_catalogo_anterior()
    excluidos: dict[str, list[str]] = defaultdict(list)
    excepciones_aplicadas: list[str] = []

    with ClienteHTTP() as c:
        print("1/7 PBDB: géneros, clados y épocas…", flush=True)
        generos, clasif, epocas = cargar_pbdb(c)
        total_inicial = len(generos)

        print("2/7 Reglas de limpieza…", flush=True)
        candidatos: list[dict] = []
        vistos: set[str] = set()
        for t in sorted(generos, key=lambda x: (x["nam"], x["oid"])):
            nombre = L.normalizar_nombre(t["nam"])
            motivo = L.motivo_exclusion_pbdb(t, clasif)
            if L.excepcion_permite(nombre, motivo, excepciones):
                excepciones_aplicadas.append(f"*{nombre}*: se conserva pese a «{motivo}»")
                motivo = None
            if motivo is None and nombre in vistos:
                motivo = L.MOTIVO_DUPLICADO
            if motivo:
                excluidos[motivo].append(nombre)
                continue
            vistos.add(nombre)
            candidatos.append(t | {"nam": nombre})

        print(f"3/7 Artículos de Wikipedia ES para {len(candidatos)} géneros…", flush=True)
        por_nombre = items_por_nombre(c, [t["nam"] for t in candidatos])
        # nombre → (título, QID del género o None, QID del artículo, método)
        elegidos: dict[str, tuple[str, str | None, str | None, str]] = {}
        qid_genero: dict[str, str] = {}
        respaldo: list[str] = []
        forzados: dict[str, str] = {}
        for t in candidatos:
            nombre = t["nam"]
            item = L.elegir_item_wikidata(por_nombre.get(nombre, []), int(t["oid"].split(":")[1]))
            if item:
                qid_genero[nombre] = item["qid"]
            if excepciones.get(nombre, {}).get("articulo_eswiki"):
                forzados[nombre] = excepciones[nombre]["articulo_eswiki"]
                continue
            art = L.articulo_de_item(item) if item else None
            if art:
                titulo, qid_especie, metodo = art
                elegidos[nombre] = (titulo, item["qid"], qid_especie or item["qid"], metodo)
            else:
                respaldo.append(nombre)

        # Algunos sitelinks apuntan a una redirección (p. ej. «Abydosaurus» → «Abydosaurus mcintoshi»):
        # se guarda siempre el título final del artículo.
        finales = buscar_por_titulo(c, sorted({titulo for titulo, *_ in elegidos.values()}))
        origen: dict[str, str] = {}  # género → título de origen (antes de seguir redirecciones)
        for nombre, (titulo, qid_g, qid_art, metodo) in list(elegidos.items()):
            origen[nombre] = titulo
            if titulo in finales:
                elegidos[nombre] = (finales[titulo][0], qid_g, qid_art, metodo)

        # Respaldo por título y excepciones: se verifica en Wikidata que el artículo sea del taxón.
        por_titulo = buscar_por_titulo(c, respaldo + list(forzados.values()))
        qids_a_verificar = [q for _, q in por_titulo.values()]
        verif = consultar_wikidata(c, qids_a_verificar)
        for nombre, titulo_buscado, metodo in [(n, n, L.METODO_TITULO) for n in respaldo] + [
            (n, tit, L.METODO_EXCEPCION) for n, tit in forzados.items()
        ]:
            if titulo_buscado not in por_titulo:
                excluidos[L.MOTIVO_SIN_WIKIPEDIA].append(nombre)
                continue
            titulo, qid_art = por_titulo[titulo_buscado]
            d = verif.get(qid_art)
            if not (d and d["es_dinosaurio"] and any(L.nombre_corresponde(nombre, x) for x in d["taxones"])):
                excluidos[L.MOTIVO_WIKIPEDIA_NO_CORRESPONDE].append(nombre)
                continue
            elegidos[nombre] = (titulo, qid_genero.get(nombre), qid_art, metodo)
            # Una excepción documentada cuenta como artículo propio, no como redirección.
            origen[nombre] = titulo if metodo == L.METODO_EXCEPCION else titulo_buscado
            if metodo == L.METODO_EXCEPCION:
                excepciones_aplicadas.append(f"*{nombre}*: artículo «{titulo}»")

        # Un mismo artículo no puede servir a dos géneros: se lo queda el que llega sin redirección.
        _, perdedores = L.resolver_choques([(n, origen[n], tit) for n, (tit, *_) in elegidos.items()])
        catalogo: list[tuple[dict, str, str, str | None, str]] = []
        for t in candidatos:
            if t["nam"] not in elegidos:
                continue
            titulo, qid_g, qid_art, metodo = elegidos[t["nam"]]
            if t["nam"] in perdedores:
                excluidos[L.MOTIVO_ARTICULO_DE_OTRO_GENERO].append(t["nam"])
                continue
            catalogo.append((t, titulo, qid_g or qid_art, qid_art if qid_art != qid_g else None, metodo))

        wd = consultar_wikidata(c, [q for _, _, qg, qa, _ in catalogo for q in (qg, qa) if q])

        print(f"4/7 Commons para {len(catalogo)} dinosaurios…", flush=True)

        def dato(qg: str, qa: str | None, campo: str) -> tuple[str | None, str | None]:
            """Valor del ítem del género; si no tiene, del ítem del artículo (especie). (valor, QID)."""
            for q in (qg, qa):
                if q and wd.get(q, {}).get(campo) is not None:
                    return wd[q][campo], q
            return None, None

        archivos = {}
        for t, _, qg, qa, _ in catalogo:
            img, _q = dato(qg, qa, "imagen")
            if img:
                archivos[t["nam"]] = unquote(img.rsplit("/", 1)[1])
        imagenes_ok, rechazadas = consultar_commons(c, list(archivos.values()))
        # Imágenes marcadas en excepciones.json como no aptas para la app (mapa, texto, fragmento
        # ilegible…): se usa la silueta. Solo aplica si el archivo sigue siendo el mismo.
        for nombre, regla in excepciones.items():
            if "imagen" not in regla:
                continue
            marcado = regla["imagen"].get("archivo", "").replace("_", " ")
            actual = archivos.get(nombre, "").replace("_", " ")
            if actual and marcado == actual:
                archivos.pop(nombre)
                excepciones_aplicadas.append(
                    f"*{nombre}*: imagen «{actual}» reemplazada por la silueta ({regla['imagen']['motivo']})"
                )
            else:
                excepciones_aplicadas.append(
                    f"*{nombre}*: la excepción de imagen ya no aplica (marcada «{marcado}», "
                    f"actual «{actual or 'sin imagen'}»); revísala"
                )

        print("5/7 Wikipedia ES: resúmenes (esto tarda por el límite de velocidad)…", flush=True)
        resumenes = {}
        for i, (t, titulo, *_) in enumerate(catalogo, 1):
            resumenes[t["nam"]] = resumen(c, titulo)
            if i % 100 == 0:
                print(f"   {i}/{len(catalogo)}", flush=True)

        print("6/7 PBDB: ocurrencias; Wikidata: países…", flush=True)
        ocurrencias = cargar_ocurrencias(c)
        especies_por_genero = cargar_especies(c)
        tipos_wd = tipos_wikidata(c, [qg for _, _, qg, _, _ in catalogo])
        paises = cargar_paises(c)
        print(f"   peticiones a la red: {c.peticiones_red}, desde caché: {c.aciertos_cache}", flush=True)

    print("7/7 Salidas…", flush=True)
    oid_a_nombre = {t["oid"]: t["nam"] for t, *_ in catalogo}
    occs_por_dino: dict[str, list[dict]] = defaultdict(list)
    codigos_sin_pais: Counter = Counter()
    for o in ocurrencias:
        nombre = oid_a_nombre.get(o.get("gnn", ""))
        if nombre:
            occs_por_dino[nombre].append(o)

    filas_dino, filas_img, filas_occ, filas_cur = [], [], [], []
    paises_usados: dict[str, dict] = {}
    dietas_usadas: set[str] = set()
    niveles_dieta: dict[str, str | None] = {}
    for t, titulo, qg, qa, metodo in catalogo:
        nombre = t["nam"]
        url_pbdb = url_taxon_pbdb(t["oid"])
        f_pbdb = fuente("Paleobiology Database", url_pbdb, LIC_PBDB)

        def f_wd(q: str) -> dict[str, str]:
            return fuente("Wikidata", f"https://www.wikidata.org/wiki/{q}", LIC_WIKIDATA)

        fuentes: dict[str, dict] = {"nombre_cientifico": f_pbdb, "pbdb_id": f_pbdb, "wikidata_id": f_wd(qg)}

        grupo = L.grupo_de(t["oid"], clasif)
        if grupo:
            fuentes["grupo"] = f_pbdb
        periodo = L.periodo_de(t.get("fea"), t.get("fla"), epocas)
        extremos = None if periodo else L.epocas_extremas(t.get("fea"), t.get("fla"), epocas)
        if periodo:
            fuentes["periodo"] = f_pbdb | {
                "criterio": "época que contiene la primera aparición",
                "primera_aparicion_ma": [t.get("fea"), t.get("fla")],
            }
        elif extremos:
            # La columna periodo queda vacía; la app muestra "Entre <época 1> y <época 2>".
            fuentes["periodo"] = f_pbdb | {
                "criterio": "la primera aparición cruza el límite entre dos épocas",
                "primera_aparicion_ma": [t.get("fea"), t.get("fla")],
                "entre": list(extremos),
            }
        dieta = L.dieta_general(t.get("jdt"))
        niveles_dieta[nombre] = L.nivel_dieta(t.get("jdt"), t.get("jdtb"), nombre) if dieta else None
        if dieta:
            dietas_usadas.add(dieta)
            fuentes["dieta"] = f_pbdb | {
                "valor_original": t.get("jdt"),
                "registrada_en": t.get("jdtb"),
                "nivel": niveles_dieta[nombre],
            }
        especies = L.especies_del_genero(nombre, especies_por_genero.get(nombre, set()))
        if especies:
            fuentes["especies"] = f_pbdb | {"criterio": "especies aceptadas del género"}
        tipo = L.elegir_especie_tipo(nombre, t.get("ttl"), tipos_wd.get(qg, set()), especies)
        if tipo:
            fuentes["especie_tipo"] = (f_wd(qg) if tipo[1] == L.METODO_TIPO_WIKIDATA else f_pbdb) | {
                "metodo": tipo[1]
            }
        autor, anio = L.autor_y_anio(t.get("att"))
        if autor:
            fuentes["descubridor"] = fuentes["anio_descubrimiento"] = f_pbdb | {
                "valor_original": t.get("att"),
                "nota": "autor y año de la descripción del género",
            }
        medidas = {}
        for campo, clave, decimales in (
            ("altura_m", "altura", 2),
            ("longitud_m", "longitud", 2),
            ("peso_kg", "masa", 1),
        ):
            valor, q = dato(qg, qa, clave)
            medidas[campo] = numero(valor, decimales)
            if medidas[campo] is not None:
                fuentes[campo] = f_wd(q)
        descripcion, url_articulo = resumenes.get(nombre) or (None, None)
        fuente_desc = f"Wikipedia en español ({LIC_WIKIPEDIA}): {url_articulo}" if descripcion else None

        filas_dino.append(
            {
                "nombre": nombre,
                "nombre_cientifico": nombre,
                "grupo": grupo,
                "periodo": periodo,
                "dieta": dieta,
                **medidas,
                "descripcion": descripcion,
                "fuente_descripcion": fuente_desc,
                "wikidata_id": qg,
                "pbdb_id": int(t["oid"].split(":")[1]),
                "descubridor": autor,
                "anio_descubrimiento": anio,
                "articulo_wikipedia": titulo,
                "especie_tipo": tipo[0] if tipo else None,
                "especies": "; ".join(especies) or None,
                "metodo_articulo": metodo,
                "fuentes": json.dumps(fuentes, ensure_ascii=False, sort_keys=True),
            }
        )

        archivo = archivos.get(nombre)
        if archivo and archivo in imagenes_ok:
            filas_img.append(
                {
                    "nombre_cientifico": nombre,
                    "archivo": archivo,
                    **imagenes_ok[archivo],
                    "es_principal": "true",
                }
            )

        nombres_paises, formaciones = [], Counter()
        for o in occs_por_dino.get(nombre, []):
            cc = CODIGOS_PBDB_A_ISO.get(o.get("cc2", ""), o.get("cc2", ""))
            pais = paises.get(cc)
            if pais:
                paises_usados[cc] = pais
                nombres_paises.append(pais["nombre"])
            elif cc:
                codigos_sin_pais[cc] += 1
            if o.get("sfm"):
                formaciones[o["sfm"]] += 1
            eag, lag = o.get("eag"), o.get("lag")
            filas_occ.append(
                {
                    "nombre_cientifico": nombre,
                    "iso": cc if pais else None,
                    "lat": round(float(o["lat"]), 4) if o.get("lat") not in (None, "") else None,
                    "lng": round(float(o["lng"]), 4) if o.get("lng") not in (None, "") else None,
                    "formacion": o.get("sfm"),
                    "edad_ma": round((float(eag) + float(lag)) / 2, 2)
                    if eag is not None and lag is not None
                    else None,
                    "paleodb_id": int(o["oid"].split(":")[1]),
                }
            )
        for texto, f in L.curiosidades_de(
            nombre,
            autor,
            anio,
            nombres_paises,
            dict(formaciones),
            f"Paleobiology Database ({LIC_PBDB}): {url_pbdb}",
            f"Paleobiology Database ({LIC_PBDB}), ocurrencias: {url_pbdb}",
        ):
            filas_cur.append({"nombre_cientifico": nombre, "texto": texto, "fuente": f})

    escribir_csv("dinosaurios_limpio.csv", filas_dino, COLUMNAS_DINO)
    escribir_csv(
        "imagenes.csv",
        filas_img,
        [
            "nombre_cientifico",
            "url",
            "miniatura",
            "miniatura_grande",
            "ancho",
            "alto",
            "tipo",
            "autor",
            "licencia",
            "url_fuente",
            "es_principal",
        ],
    )
    (SALIDA / "reporte_imagenes.md").write_text(
        "\n".join(reporte_imagenes(filas_img)), encoding="utf-8", newline="\n"
    )
    escribir_csv(
        "registros_fosiles.csv",
        filas_occ,
        ["nombre_cientifico", "iso", "lat", "lng", "formacion", "edad_ma", "paleodb_id"],
    )
    escribir_csv("curiosidades.csv", filas_cur, ["nombre_cientifico", "texto", "fuente"])
    escribir_csv("periodos.csv", [vars(e) for e in epocas], ["nombre", "inicio_ma", "fin_ma"])
    escribir_csv("dietas.csv", [{"nombre": n} for n in sorted(dietas_usadas)], ["nombre"])
    escribir_csv(
        "paises.csv",
        sorted(paises_usados.values(), key=lambda p: p["iso"]),
        ["nombre", "iso", "continente", "lat", "lng", "wikidata"],
    )

    comparacion = comparar(anterior, {d["nombre_cientifico"]: d["articulo_wikipedia"] for d in filas_dino})
    escribir_reporte(
        total_inicial,
        excluidos,
        filas_dino,
        filas_img,
        filas_occ,
        filas_cur,
        codigos_sin_pais,
        rechazadas,
        niveles_dieta,
        excepciones_aplicadas,
        comparacion,
    )
    escribir_atribucion(filas_dino, filas_img, filas_occ)
    print(f"Listo: {len(filas_dino)} dinosaurios en data/clean/.")
    for clave, nombres in comparacion.items():
        print(f"   {clave}: {len(nombres)}")


def comparar(anterior: dict[str, str], nuevo: dict[str, str]) -> dict[str, list[str]]:
    if not anterior:
        return {}
    return {
        "recuperados": sorted(set(nuevo) - set(anterior)),
        "perdidos": sorted(set(anterior) - set(nuevo)),
        "articulo_cambiado": sorted(n for n in set(nuevo) & set(anterior) if nuevo[n] != anterior[n]),
    }


def cobertura(dinos: list[dict], imgs: list[dict], niveles_dieta: dict[str, str | None]) -> list[str]:
    """Tabla de cobertura del catálogo y conteo de fichas completas."""
    n = len(dinos)
    con_imagen = {i["nombre_cientifico"] for i in imgs}

    def pct(k: int) -> str:
        return f"{k} ({k * 100 / n:.0f} %)" if n else "0"

    def tiene(d: dict, campo: str) -> bool:
        return d.get(campo) not in (None, "")

    def basica(d: dict) -> bool:
        return (
            tiene(d, "descripcion")
            and d["nombre_cientifico"] in con_imagen
            and all(tiene(d, c) for c in ("grupo", "periodo", "dieta"))
        )

    def con_medida(d: dict) -> bool:
        return any(tiene(d, c) for c in ("longitud_m", "peso_kg", "altura_m"))

    def entre(d: dict) -> bool:
        return "entre" in json.loads(d["fuentes"]).get("periodo", {})

    niveles = Counter(niveles_dieta.values())
    return [
        "| Campo | Con dato | Fuente |",
        "|---|---|---|",
        f"| Total de dinosaurios | {n} | |",
        f"| Descripción en español | {pct(sum(tiene(d, 'descripcion') for d in dinos))} "
        "| Wikipedia ES (resumen) |",
        f"| Imagen libre | {pct(len(con_imagen))} | Wikidata P18 + Commons |",
        f"| Clado (grupo) | {pct(sum(tiene(d, 'grupo') for d in dinos))} | PBDB |",
        f"| Periodo | {pct(sum(tiene(d, 'periodo') for d in dinos))} | PBDB (primera aparición) |",
        f"| — sin época única: se muestra «Entre … y …» | {pct(sum(entre(d) for d in dinos))} "
        "| PBDB (`fuentes.periodo.entre`) |",
        f"| — sin dato de periodo | {pct(sum(not tiene(d, 'periodo') and not entre(d) for d in dinos))} | |",
        f"| Dieta (total) | {pct(sum(tiene(d, 'dieta') for d in dinos))} | PBDB (`jdt`) |",
        f"| — dieta confirmada en el género | {pct(niveles['confirmada'])} | PBDB (`jdtb` = género) |",
        f"| — dieta inferida por clado | {pct(niveles['inferida por clado'])} "
        "| PBDB (`jdtb` = clado superior) |",
        f"| Descubridor y año | {pct(sum(tiene(d, 'descubridor') for d in dinos))} | PBDB (autoría) |",
        f"| Especies válidas (para buscar) | {pct(sum(tiene(d, 'especies') for d in dinos))} "
        "| PBDB (especies aceptadas) |",
        f"| Especie tipo | {pct(sum(tiene(d, 'especie_tipo') for d in dinos))} "
        "| PBDB, Wikidata P427 o única especie válida |",
        f"| Longitud | {pct(sum(tiene(d, 'longitud_m') for d in dinos))} | Wikidata (P2043) |",
        f"| Peso | {pct(sum(tiene(d, 'peso_kg') for d in dinos))} | Wikidata (P2067) |",
        f"| Altura | {pct(sum(tiene(d, 'altura_m') for d in dinos))} | Wikidata (P2048) |",
        f"| **Ficha básica completa** | **{pct(sum(basica(d) for d in dinos))}** | |",
        f"| **Ficha completa** | **{pct(sum(basica(d) and con_medida(d) for d in dinos))}** | |",
        "",
        "- **Ficha básica completa:** descripción en español, imagen libre, clado, periodo y dieta.",
        "- **Ficha completa:** lo anterior y al menos una medida (longitud, peso o altura).",
    ]


def escribir_reporte(
    total_inicial,
    excluidos,
    dinos,
    imgs,
    occs,
    curs,
    codigos_sin_pais,
    rechazadas,
    niveles_dieta,
    excepciones_aplicadas,
    comparacion,
) -> None:
    n = len(dinos)
    excluidos = {m: excluidos[m] for m in L.ORDEN_MOTIVOS if m in excluidos}
    metodos = Counter(d["metodo_articulo"] for d in dinos)

    lineas = [
        "# Reporte de limpieza del catálogo",
        "",
        f"Generado el {date.today().isoformat()} por `data/scripts/construir_catalogo.py` (ADR-0008).",
        "",
        "## Resumen",
        "",
        "| Paso | Géneros |",
        "|---|---|",
        f"| Géneros de PBDB bajo Dinosauria (todos los estados) | {total_inicial} |",
    ]
    for motivo, nombres in excluidos.items():
        lineas.append(f"| − {motivo} | {len(nombres)} |")
    lineas += [f"| **Catálogo final** | **{n}** |", "", "## Cobertura", ""]
    lineas += cobertura(dinos, imgs, niveles_dieta)
    lineas += [
        "",
        f"Registros fósiles: {len(occs)}. Curiosidades: {len(curs)}. "
        f"Imágenes descartadas por licencia no libre o sin autor: {len(rechazadas)}.",
        "",
        "Los campos sin dato quedan **vacíos**; nunca se rellenan. Sin imagen libre, la app muestra la "
        "silueta SVG propia del grupo (o una genérica si no hay grupo).",
        "",
        "## Cómo se obtuvo el artículo de Wikipedia",
        "",
        "| Método | Dinosaurios |",
        "|---|---|",
    ]
    lineas += [f"| {m} | {k} |" for m, k in metodos.most_common()]
    if comparacion:
        lineas += ["", "### Cambios respecto a la corrida anterior (solo búsqueda por título)", ""]
        etiquetas = {
            "recuperados": "Recuperados (antes excluidos)",
            "perdidos": "Ya no entran",
            "articulo_cambiado": "Cambian de artículo",
        }
        for clave, nombres in comparacion.items():
            ejemplos = ", ".join(f"*{x}*" for x in nombres[:15])
            lineas.append(
                f"- **{etiquetas[clave]}:** {len(nombres)}"
                + (f" — {ejemplos}{'…' if len(nombres) > 15 else ''}" if nombres else "")
            )
    lineas += ["", "## Excepciones documentadas aplicadas", ""]
    lineas += [f"- {e}" for e in excepciones_aplicadas] or ["- Ninguna."]
    lineas += [
        "",
        "Las excepciones, con su motivo y evidencia, están en `data/scripts/excepciones.json`.",
        "",
        "## Ejemplos de cada exclusión",
        "",
    ]
    for motivo, nombres in excluidos.items():
        ejemplos = ", ".join(f"*{x}*" for x in nombres[:8])
        lineas.append(f"- **{motivo}** ({len(nombres)}): {ejemplos}{'…' if len(nombres) > 8 else ''}")
    lineas += [
        "",
        "### Grupos que no son dinosaurios",
        "",
        "Pterosaurios, ictiosaurios, mosasaurios, placodontos, tortugas, arcosaurios basales, gorgonopsios, "
        "diadectomorfos, ammonites y dinosauriformes no aparecen: la lista parte del clado Dinosauria de "
        "PBDB, que no los incluye. Los silesáuridos sí están dentro de Dinosauria en PBDB y se eliminan "
        "explícitamente.",
        "",
        "### Aves",
        "",
        "Las aves son dinosaurios. Se conservan las **aves primitivas** (con primera aparición en el "
        "Mesozoico, antes de 66 Ma, p. ej. *Archaeopteryx* y *Confuciusornis*) y se excluyen las aves "
        "que solo se conocen del Cenozoico.",
        "",
        "### Criterio de Wikipedia en español (ADR-0008)",
        "",
        "Solo entran los géneros con artículo en Wikipedia en español. El artículo se obtiene del sitelink "
        "`eswiki` del ítem de Wikidata del género: el ítem con ese nombre de taxón (P225) que desciende de "
        "Dinosauria (P171) y, si lo tiene, con el mismo identificador de PBDB (P842). Si el género no tiene "
        "artículo propio pero una sola de sus especies sí, se usa el de la especie. Solo si nada de eso "
        "funciona se busca por título (siguiendo redirecciones y descartando desambiguaciones), y Wikidata "
        "confirma que el artículo encontrado es del mismo taxón y de un dinosaurio.",
        "",
        "## Grupos",
        "",
        "| Grupo | Dinosaurios |",
        "|---|---|",
    ]
    for grupo, k in Counter(d["grupo"] or "(sin grupo)" for d in dinos).most_common():
        lineas.append(f"| {grupo} | {k} |")
    lineas += [
        "",
        "## Criterios de derivación",
        "",
        "- **Periodo:** la época del ICS (según la escala de PBDB) que contiene por completo el intervalo "
        "de primera aparición del género. Si ese intervalo cruza un límite entre épocas, el periodo queda "
        'vacío. Los nombres se unifican como "Inferior", "Medio" y "Superior" ("Jurásico Temprano" → '
        '"Jurásico Inferior").',
        "- **Dieta:** se traduce el campo `jdt` de PBDB: solo animales (carnivore, piscivore, insectivore) → "
        "Carnívoro; solo plantas (herbivore, granivore, frugivore, folivore) → Herbívoro; omnivore o una "
        "mezcla de ambos → Omnívoro. Es **confirmada** si PBDB la registró en el propio género e **inferida "
        "por clado** si la hereda de un grupo superior (campo `jdtb`). El valor original, el taxón donde se "
        "registró y el nivel se guardan en `fuentes`.",
        "- **Descubridor y año:** autoría y año de la descripción del género en PBDB (campo `att`).",
        "- **Medidas e imagen:** del ítem de Wikidata del género; si no las tiene y el artículo es de una "
        "especie, del ítem de esa especie. Valores normalizados a metros y kilogramos; "
        "si hay varios, el mayor.",
        "- **Edad de un registro fósil:** punto medio del intervalo de edad de la ocurrencia en PBDB.",
        "- **Curiosidades:** solo frases construidas con datos de PBDB (autoría, países de los hallazgos y "
        "formación con más registros), cada una con su fuente.",
        "",
        "## Fuentes y licencias",
        "",
        "Ver `ATRIBUCION.md` en esta misma carpeta.",
        "",
    ]
    if codigos_sin_pais:
        lineas += ["## Códigos de país sin resolver", ""]
        lineas += [f"- `{cc}`: {k} registros (quedan sin país)" for cc, k in codigos_sin_pais.most_common()]
        lineas.append("")
    (SALIDA / "reporte_limpieza.md").write_text("\n".join(lineas), encoding="utf-8", newline="\n")


def escribir_atribucion(dinos: list[dict], imgs: list[dict], occs: list[dict]) -> None:
    licencias = Counter(i["licencia"] for i in imgs)
    lineas = [
        "# Atribución de los datos",
        "",
        "Los datos de `data/clean/` vienen de fuentes abiertas. El **código** de Taxodino es MIT, pero estos "
        "datos conservan **su propia licencia**, y quien los reutilice debe dar el mismo crédito.",
        "",
        "La app móvil tendrá una pantalla de **Créditos y fuentes** que muestra esta atribución, y en cada "
        "ficha el autor y la licencia de la imagen, y el enlace al artículo de Wikipedia de la descripción.",
        "",
        "| Fuente | Qué se usa | Licencia | Cómo se atribuye |",
        "|---|---|---|---|",
        "| [Paleobiology Database](https://paleobiodb.org) (PBDB) | Lista de géneros, clasificación, "
        f"periodo, dieta, autoría del nombre y {len(occs)} registros fósiles | "
        "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) | Enlace a la ficha del taxón "
        "en `dinosaurios.fuentes` y en cada curiosidad |",
        "| [Wikidata](https://www.wikidata.org) | Identificadores, medidas, imagen principal y países | "
        "[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.es) | No exige atribución; se "
        "guarda el ítem de origen en `dinosaurios.fuentes` |",
        "| [Wikipedia en español](https://es.wikipedia.org) | "
        f"{sum(1 for d in dinos if d.get('descripcion'))} descripciones (resumen del artículo) | "
        "[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es) | Enlace al artículo en "
        "`fuente_descripcion`. Las descripciones son obra derivada y se comparten con la misma licencia |",
        "| [Wikimedia Commons](https://commons.wikimedia.org) | "
        f"{len(imgs)} imágenes | La de cada archivo (abajo) | Autor, licencia y página del archivo en "
        "`imagenes.csv` |",
        "| [Natural Earth](https://www.naturalearthdata.com) | Contornos de los países del mapa de la app "
        "(Admin 0 Countries 1:110m, `mobile/assets/mapa/paises.json`) | Dominio público | Se cita en el "
        "mapa y en Créditos; las fronteras siguen los criterios de Natural Earth |",
        "",
        "## Licencias de las imágenes",
        "",
        "| Licencia | Imágenes |",
        "|---|---|",
    ]
    lineas += [f"| {lic} | {k} |" for lic, k in licencias.most_common()]
    lineas += [
        "",
        "Solo se aceptan imágenes con licencia libre (CC0, CC BY, CC BY-SA o dominio público) y con autor "
        "identificado. Si un dinosaurio no tiene imagen libre, se muestra una silueta original de "
        "Taxodino (MIT); nunca imágenes de relleno de terceros.",
        "",
        "## Formato de atribución en la app",
        "",
        "- Imagen: «*Tipo* · Imagen: *Autor*, *Licencia*, vía Wikimedia Commons» con enlace a la página "
        "del archivo. El tipo («Fósil», «Ilustración», «Diagrama» o «Modelo») solo aparece si las "
        "categorías de Commons lo indican.",
        "- Descripción: «Texto: Wikipedia en español, CC BY-SA 4.0» con enlace al artículo.",
        "- Datos científicos: «Datos: Paleobiology Database (CC BY 4.0) y Wikidata (CC0)».",
        "",
    ]
    (SALIDA / "ATRIBUCION.md").write_text("\n".join(lineas), encoding="utf-8", newline="\n")


MUY_PEQUENA_PX = 600  # lado mayor: se ve pixelada a todo el ancho de la tarjeta
SIN_MINIATURA_LISTA_PX = 960  # ancho: Commons no puede dar la miniatura de lista y sirve el original
ETIQUETAS_TIPO = {
    L.TIPO_FOSIL: "Fósil (fotos de fósiles, esqueletos montados, huesos)",
    L.TIPO_ILUSTRACION: "Ilustración (reconstrucción en vida, paleoarte)",
    L.TIPO_DIAGRAMA: "Diagrama (esqueleto reconstruido, material conocido, comparación de tamaño)",
    L.TIPO_MODELO: "Modelo (escultura o réplica en un museo o parque)",
    L.TIPO_MAPA: "Mapa (candidata a excepción)",
    None: "Sin tipo (las categorías no lo dicen)",
}


def reporte_imagenes(imgs: list[dict]) -> list[str]:
    """Reporte de forma, tamaño y tipo de las imágenes (data/clean/reporte_imagenes.md)."""
    n = len(imgs)

    def pct(k: int) -> str:
        return f"{k} ({k * 100 / n:.0f} %)" if n else "0"

    def ejemplos(filas: list[dict], k: int = 10) -> str:
        nombres = ", ".join(f"*{f['nombre_cientifico']}*" for f in filas[:k])
        return nombres + ("…" if len(filas) > k else "")

    por_orientacion: dict[str | None, list[dict]] = defaultdict(list)
    por_tipo: dict[str | None, list[dict]] = defaultdict(list)
    for f in imgs:
        por_orientacion[L.orientacion(f.get("ancho"), f.get("alto"))].append(f)
        por_tipo[f.get("tipo")].append(f)
    # Los SVG son vectoriales: Commons los dibuja al ancho pedido y nunca se ven pixelados.
    rasterizadas = [f for f in imgs if f.get("mime") != "image/svg+xml"]
    muy_pequenas = [f for f in rasterizadas if max(f.get("ancho") or 0, f.get("alto") or 0) < MUY_PEQUENA_PX]
    sin_lista = [f for f in rasterizadas if (f.get("ancho") or 0) < SIN_MINIATURA_LISTA_PX]
    formatos = Counter((f.get("mime") or "desconocido").replace("image/", "") for f in imgs)
    categorias_sin_tipo = Counter(c for f in por_tipo[None] for c in f.get("categorias", []))

    lineas = [
        "# Reporte de imágenes",
        "",
        f"Generado el {date.today().isoformat()} por `data/scripts/construir_catalogo.py` (ADR-0019). "
        f"Imágenes libres de Commons en el catálogo: **{n}**.",
        "",
        "## Forma",
        "",
        "| Orientación | Imágenes | Cómo se muestran |",
        "|---|---|---|",
        f"| Horizontal (ancho ≥ 1,2 × alto) | {pct(len(por_orientacion['horizontal']))} | "
        "Ocupan todo el ancho |",
        f"| Cuadrada | {pct(len(por_orientacion['cuadrada']))} | En la ficha, más altas, sin deformarse |",
        f"| Vertical (alto ≥ 1,2 × ancho) | {pct(len(por_orientacion['vertical']))} | "
        "En la ficha, más altas (con tope), sin deformarse |",
        f"| Sin medidas | {pct(len(por_orientacion[None]))} | Recuadro fijo |",
        "",
        "Siempre se muestran completas (sin recortar), centradas sobre un fondo blanco.",
        "",
        "## Tamaño",
        "",
        f"- **Muy pequeñas** (lado mayor < {MUY_PEQUENA_PX} px, sin contar SVG): {pct(len(muy_pequenas))}"
        + (f" — {ejemplos(muy_pequenas)}" if muy_pequenas else ""),
        f"- Más angostas que la miniatura de lista ({SIN_MINIATURA_LISTA_PX} px; se usa el original): "
        f"{pct(len(sin_lista))}",
        "- Formatos: " + ", ".join(f"{fmt} {k}" for fmt, k in formatos.most_common()),
        "",
        "## Tipo según las categorías de Commons",
        "",
        "| Tipo | Imágenes | Ejemplos |",
        "|---|---|---|",
    ]
    for tipo in (*L.TIPOS_IMAGEN, None):
        lineas.append(
            f"| {ETIQUETAS_TIPO[tipo]} | {pct(len(por_tipo[tipo]))} | {ejemplos(por_tipo[tipo], 6)} |"
        )
    lineas += [
        "",
        "En el crédito de la app: «Fósil», «Ilustración», «Diagrama» o «Modelo» antes de «Imagen: autor, "
        "licencia». Sin tipo (o si es un mapa), solo el crédito.",
        "",
        "### Categorías más comunes entre las imágenes sin tipo",
        "",
    ]
    lineas += [f"- {cat} ({k})" for cat, k in categorias_sin_tipo.most_common(25)] or ["- Ninguna."]
    lineas += [
        "",
        "## Para revisar",
        "",
        "Candidatas a no usarse en la app (mapas y muy pequeñas). Revísalas en la «Galería de imágenes» "
        "(solo en desarrollo) y, si alguna no sirve, márcala en `data/scripts/excepciones.json`:",
        "",
    ]
    revisar = por_tipo[L.TIPO_MAPA] + [f for f in muy_pequenas if f.get("tipo") != L.TIPO_MAPA]
    lineas += [
        f"- *{f['nombre_cientifico']}*: [{f.get('archivo')}]({f['url_fuente']}) "
        f"({f.get('ancho')}×{f.get('alto')} px, {f.get('tipo') or 'sin tipo'})"
        for f in revisar
    ] or ["- Ninguna."]
    lineas += [
        "",
        "```json",
        '"Nombredelgenero": {',
        '  "imagen": {',
        '    "archivo": "Nombre del archivo en Commons.jpg",',
        '    "motivo": "Es un mapa de la localidad, no muestra al dinosaurio."',
        "  }",
        "}",
        "```",
        "",
    ]
    return lineas


if __name__ == "__main__":
    main()
