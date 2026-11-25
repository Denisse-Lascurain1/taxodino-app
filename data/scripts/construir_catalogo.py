"""Construye el catálogo de Taxodino desde fuentes abiertas (ADR-0008).

Uso (desde la raíz):  backend/.venv/Scripts/python data/scripts/construir_catalogo.py

Etapas:
 1. PBDB: géneros bajo Dinosauria, clados de cada grupo y épocas geológicas.
 2. Reglas de limpieza (limpieza.py), anotando el motivo de cada exclusión.
 3. Wikipedia ES: solo géneros con artículo; Wikidata confirma que es el mismo taxón y que es dinosaurio.
 4. Wikidata: altura, longitud, masa e imagen P18.  Commons: autor y licencia de la imagen.
 5. Wikipedia ES (API de resumen): descripción.
 6. PBDB: ocurrencias (registros fósiles) y países (Wikidata).
 7. Curiosidades derivadas de datos reales y archivos de salida en data/clean/.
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

LIC_PBDB = "CC BY 4.0"
LIC_WIKIDATA = "CC0 1.0"
LIC_WIKIPEDIA = "CC BY-SA 4.0"

# Códigos de país de PBDB que no coinciden con ISO 3166-1.
CODIGOS_PBDB_A_ISO = {"UK": "GB", "AA": "AQ"}


def url_taxon_pbdb(oid: str) -> str:
    return f"https://paleobiodb.org/classic/basicTaxonInfo?taxon_no={oid.split(':')[1]}"


def fuente(nombre: str, url: str, licencia: str) -> dict[str, str]:
    return {"fuente": nombre, "url": url, "licencia": licencia}


def en_lotes(elementos: list, tamano: int):
    for i in range(0, len(elementos), tamano):
        yield elementos[i : i + tamano]


def valor_sparql(fila: dict, campo: str) -> str | None:
    return fila.get(campo, {}).get("value")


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
            "show": "class,attr,app,ecospace,flag",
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


# --- 3. Wikipedia ES + verificación en Wikidata --------------------------------------------------
def buscar_articulos(c: ClienteHTTP, nombres: list[str]) -> dict[str, tuple[str, str]]:
    """género → (título del artículo, QID). Solo artículos existentes que no son desambiguación."""
    encontrados: dict[str, tuple[str, str]] = {}
    for lote in en_lotes(nombres, 50):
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
        for genero, titulo in mapa.items():
            p = paginas.get(titulo)
            if not p or p.get("missing") or p.get("ns") != 0:
                continue
            props = p.get("pageprops", {})
            if "disambiguation" in props or "wikibase_item" not in props:
                continue
            encontrados[genero] = (p["title"], props["wikibase_item"])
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
            qid = valor_sparql(fila, "item").rsplit("/", 1)[1]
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
def consultar_commons(c: ClienteHTTP, archivos: list[str]) -> dict[str, dict]:
    """nombre de archivo → {url, miniatura, autor, licencia, url_fuente} (solo licencias libres)."""
    imagenes: dict[str, dict] = {}
    rechazadas: dict[str, str] = {}
    for lote in en_lotes(sorted(set(archivos)), 50):
        r = c.obtener_json(
            "commons",
            COMMONS_API,
            {
                "action": "query",
                "format": "json",
                "formatversion": "2",
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": "400",
                "titles": "|".join(f"File:{a}" for a in lote),
            },
        )["query"]
        mapa = {f"File:{a}": a for a in lote}
        for d in r.get("normalized", []):
            if d["from"] in mapa:
                mapa[d["to"]] = mapa.pop(d["from"])
        for p in r.get("pages", []):
            archivo = mapa.get(p["title"])
            info = (p.get("imageinfo") or [None])[0]
            if not archivo or not info:
                continue
            meta = info.get("extmetadata", {})
            licencia = L.texto_plano(meta.get("LicenseShortName", {}).get("value"))
            autor = L.texto_plano(meta.get("Artist", {}).get("value"))
            if not L.es_licencia_libre(licencia):
                rechazadas[archivo] = licencia or "sin licencia"
                continue
            if not autor:
                rechazadas[archivo] = "sin autor"
                continue
            imagenes[archivo] = {
                "url": info["url"],
                "miniatura": info.get("thumburl"),
                "autor": autor,
                "licencia": licencia,
                "url_fuente": info["descriptionurl"],
            }
    consultar_commons.rechazadas = rechazadas  # type: ignore[attr-defined]
    return imagenes


# --- 5. Wikipedia: resumen -----------------------------------------------------------------------
def resumen(c: ClienteHTTP, titulo: str) -> tuple[str | None, str | None]:
    r = c.obtener_json("wikipedia_rest", WIKIPEDIA_RESUMEN + quote(titulo.replace(" ", "_"), safe=""))
    if not r or r.get("type") != "standard" or not r.get("extract"):
        return None, None
    url = r.get("content_urls", {}).get("desktop", {}).get("page")
    return r["extract"].strip(), url


# --- 6. Ocurrencias y países ---------------------------------------------------------------------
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
        w = csv.DictWriter(f, fieldnames=columnas, lineterminator="\n")
        w.writeheader()
        for fila in filas:
            w.writerow({k: ("" if fila.get(k) is None else fila[k]) for k in columnas})


def numero(v: str | None, decimales: int = 2) -> float | None:
    if v is None:
        return None
    x = round(float(v), decimales)
    return x if x > 0 else None


def main() -> None:
    excluidos: dict[str, list[str]] = defaultdict(list)
    with ClienteHTTP() as c:
        print("1/7 PBDB: géneros, clados y épocas…", flush=True)
        generos, clasif, epocas = cargar_pbdb(c)
        total_inicial = len(generos)

        print("2/7 Reglas de limpieza…", flush=True)
        candidatos: list[dict] = []
        vistos: set[str] = set()
        for t in sorted(generos, key=lambda x: (x["nam"], x["oid"])):
            motivo = L.motivo_exclusion_pbdb(t, clasif)
            nombre = L.normalizar_nombre(t["nam"])
            if motivo is None and nombre in vistos:
                motivo = L.MOTIVO_DUPLICADO
            if motivo:
                excluidos[motivo].append(nombre)
                continue
            vistos.add(nombre)
            candidatos.append(t | {"nam": nombre})

        print(f"3/7 Wikipedia ES para {len(candidatos)} géneros…", flush=True)
        articulos = buscar_articulos(c, [t["nam"] for t in candidatos])
        wd = consultar_wikidata(c, [q for _, q in articulos.values()])
        catalogo: list[tuple[dict, str, str, dict]] = []
        qids_usados: set[str] = set()
        for t in candidatos:
            if t["nam"] not in articulos:
                excluidos[L.MOTIVO_SIN_WIKIPEDIA].append(t["nam"])
                continue
            titulo, qid = articulos[t["nam"]]
            d = wd.get(qid)
            corresponde = (
                d is not None
                and d["es_dinosaurio"]
                and any(L.nombre_corresponde(t["nam"], n) for n in d["taxones"])
                and qid not in qids_usados
            )
            if not corresponde:
                excluidos[L.MOTIVO_WIKIPEDIA_NO_CORRESPONDE].append(t["nam"])
                continue
            qids_usados.add(qid)
            catalogo.append((t, titulo, qid, d))

        print(f"4/7 Commons para {len(catalogo)} dinosaurios…", flush=True)
        archivos = {qid: unquote(d["imagen"].rsplit("/", 1)[1]) for _, _, qid, d in catalogo if d["imagen"]}
        imagenes_ok = consultar_commons(c, list(archivos.values()))

        print("5/7 Wikipedia ES: resúmenes (esto tarda por el límite de velocidad)…", flush=True)
        resumenes = {}
        for i, (t, titulo, _, _) in enumerate(catalogo, 1):
            resumenes[t["nam"]] = resumen(c, titulo)
            if i % 100 == 0:
                print(f"   {i}/{len(catalogo)}", flush=True)

        print("6/7 PBDB: ocurrencias; Wikidata: países…", flush=True)
        ocurrencias = cargar_ocurrencias(c)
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
    for t, titulo, qid, d in catalogo:
        nombre = t["nam"]
        url_pbdb = url_taxon_pbdb(t["oid"])
        url_wd = f"https://www.wikidata.org/wiki/{qid}"
        f_pbdb = fuente("Paleobiology Database", url_pbdb, LIC_PBDB)
        f_wd = fuente("Wikidata", url_wd, LIC_WIKIDATA)
        fuentes: dict[str, dict] = {"nombre_cientifico": f_pbdb, "pbdb_id": f_pbdb, "wikidata_id": f_wd}

        grupo = L.grupo_de(t["oid"], clasif)
        if grupo:
            fuentes["grupo"] = f_pbdb
        periodo = L.periodo_de(t.get("fea"), t.get("fla"), epocas)
        if periodo:
            fuentes["periodo"] = f_pbdb | {
                "criterio": "época que contiene la primera aparición",
                "primera_aparicion_ma": [t.get("fea"), t.get("fla")],
            }
        dieta = L.dieta_general(t.get("jdt"))
        if dieta:
            dietas_usadas.add(dieta)
            fuentes["dieta"] = f_pbdb | {"valor_original": t.get("jdt")}
        autor, anio = L.autor_y_anio(t.get("att"))
        if autor:
            fuentes["descubridor"] = fuentes["anio_descubrimiento"] = f_pbdb | {
                "valor_original": t.get("att"),
                "nota": "autor y año de la descripción del género",
            }
        medidas = {
            "altura_m": numero(d["altura"]),
            "longitud_m": numero(d["longitud"]),
            "peso_kg": numero(d["masa"], 1),
        }
        for campo, valor in medidas.items():
            if valor is not None:
                fuentes[campo] = f_wd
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
                "wikidata_id": qid,
                "pbdb_id": int(t["oid"].split(":")[1]),
                "descubridor": autor,
                "anio_descubrimiento": anio,
                "articulo_wikipedia": titulo,
                "fuentes": json.dumps(fuentes, ensure_ascii=False, sort_keys=True),
            }
        )

        archivo = archivos.get(qid)
        if archivo and archivo in imagenes_ok:
            filas_img.append({"nombre_cientifico": nombre, **imagenes_ok[archivo], "es_principal": "true"})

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

    escribir_csv("dinosaurios_limpio.csv", filas_dino, list(filas_dino[0].keys()))
    escribir_csv(
        "imagenes.csv",
        filas_img,
        ["nombre_cientifico", "url", "miniatura", "autor", "licencia", "url_fuente", "es_principal"],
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

    escribir_reporte(
        total_inicial,
        excluidos,
        filas_dino,
        filas_img,
        filas_occ,
        filas_cur,
        codigos_sin_pais,
        getattr(consultar_commons, "rechazadas", {}),
    )
    print(f"Listo: {len(filas_dino)} dinosaurios en data/clean/.")


def escribir_reporte(total_inicial, excluidos, dinos, imgs, occs, curs, codigos_sin_pais, rechazadas) -> None:
    n = len(dinos)
    excluidos = {m: excluidos[m] for m in L.ORDEN_MOTIVOS if m in excluidos}

    def pct(k: int) -> str:
        return f"{k} ({k * 100 / n:.0f} %)" if n else "0"

    def con(campo: str) -> int:
        return sum(1 for d in dinos if d.get(campo) not in (None, ""))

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
    lineas += [f"| **Catálogo final** | **{n}** |", "", "## Ejemplos de cada exclusión", ""]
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
        "Solo entran los géneros con artículo en Wikipedia en español. Se siguen las redirecciones (en "
        "géneros con una sola especie el artículo suele titularse con la especie) y se descartan las "
        "páginas de desambiguación. Wikidata confirma que el artículo corresponde a ese género (o a una "
        "especie suya, propiedad P225) y que el taxón desciende de Dinosauria (P171).",
        "",
        "## Completitud del catálogo final",
        "",
        "| Campo | Con dato | Fuente |",
        "|---|---|---|",
        f"| grupo | {pct(con('grupo'))} | PBDB (clado) |",
        f"| periodo | {pct(con('periodo'))} | PBDB (primera aparición) |",
        f"| dieta | {pct(con('dieta'))} | PBDB (`jdt`) |",
        f"| descripcion | {pct(con('descripcion'))} | Wikipedia ES (resumen) |",
        f"| descubridor y año | {pct(con('descubridor'))} | PBDB (autoría del nombre) |",
        f"| longitud_m | {pct(con('longitud_m'))} | Wikidata (P2043) |",
        f"| altura_m | {pct(con('altura_m'))} | Wikidata (P2048) |",
        f"| peso_kg | {pct(con('peso_kg'))} | Wikidata (P2067) |",
        f"| imagen libre | {pct(len(imgs))} | Wikidata P18 + Commons |",
        "",
        f"Registros fósiles: {len(occs)}. Curiosidades: {len(curs)}. "
        f"Imágenes descartadas por licencia no libre o sin autor: {len(rechazadas)}.",
        "",
        "Los campos sin dato quedan **vacíos**; nunca se rellenan. Sin imagen libre, la app muestra la "
        "silueta SVG propia del grupo (o una genérica si no hay grupo).",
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
        "mezcla de ambos → Omnívoro. El valor original se guarda en `fuentes`.",
        "- **Descubridor y año:** autoría y año de la descripción del género en PBDB (campo `att`).",
        "- **Medidas:** valores normalizados a metros y kilogramos de Wikidata; si hay varios, el mayor.",
        "- **Edad de un registro fósil:** punto medio del intervalo de edad de la ocurrencia en PBDB.",
        "- **Curiosidades:** solo frases construidas con datos de PBDB (autoría, países de los hallazgos y "
        "formación con más registros), cada una con su fuente.",
        "",
        "## Fuentes y licencias",
        "",
        "- Paleobiology Database — CC BY 4.0",
        "- Wikidata — CC0 1.0",
        "- Wikipedia en español — CC BY-SA 4.0",
        "- Wikimedia Commons — licencia de cada imagen (CC0, CC BY, CC BY-SA o dominio público)",
        "",
    ]
    if codigos_sin_pais:
        lineas += ["## Códigos de país sin resolver", ""]
        lineas += [f"- `{cc}`: {k} registros (quedan sin país)" for cc, k in codigos_sin_pais.most_common()]
        lineas.append("")
    (SALIDA / "reporte_limpieza.md").write_text("\n".join(lineas), encoding="utf-8")


if __name__ == "__main__":
    main()
