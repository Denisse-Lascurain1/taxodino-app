"""Carga el catálogo limpio (data/clean/*.csv) en la base de datos. Es idempotente.

Uso (desde backend/):
    python -m scripts.seed                 # carga en la base de DATABASE_URL_DIRECTA
    python -m scripts.seed --dir otra/ruta # otra carpeta con los mismos CSV
    python -m scripts.seed --podar         # además borra los dinosaurios que ya no están en el CSV

- Inserta o actualiza por clave natural: periodos y dietas (nombre), países (iso),
  dinosaurios (nombre_cientifico) y registros fósiles (paleodb_id).
- Imágenes y curiosidades de cada dinosaurio cargado se reemplazan por las del CSV.
- No toca `embedding` ni nada de usuarios. Solo borra dinosaurios ausentes del CSV con --podar.
- Todo ocurre en una sola transacción: si algo falla, no queda nada a medias.
- No consulta ninguna fuente externa: solo lee los CSV.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, create_engine, delete, select
from sqlalchemy.dialects.postgresql import insert

from app.core.config import obtener_configuracion
from app.models import Curiosidad, Dieta, Dinosaurio, Imagen, Pais, Periodo, RegistroFosil

DIR_POR_DEFECTO = Path(__file__).resolve().parents[2] / "data" / "clean"
TAMANO_LOTE = 1000


def leer_csv(carpeta: Path, nombre: str) -> list[dict[str, str]]:
    with (carpeta / nombre).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def separar_especies(valor: str | None) -> list[str]:
    """'Tyrannosaurus mcraeensis; Tyrannosaurus rex' → lista."""
    return [e.strip() for e in (valor or "").split(";") if e.strip()]


def texto_busqueda(especies: list[str]) -> str | None:
    """Nombres de especie para la búsqueda: completos y abreviados con la inicial del género.

    ['Tyrannosaurus rex'] → 'Tyrannosaurus rex, T. rex'. La abreviatura es la forma estándar de
    escribir un nombre de especie, no un dato nuevo.
    """
    formas: list[str] = []
    for especie in especies:
        genero, _, epiteto = especie.partition(" ")
        formas.append(especie)
        if epiteto:
            formas.append(f"{genero[0]}. {epiteto}")
    return ", ".join(formas) or None


def vacio_a_none(valor: str | None) -> str | None:
    return valor if valor not in (None, "") else None


def flotante(valor: str | None) -> float | None:
    v = vacio_a_none(valor)
    return float(v) if v is not None else None


def entero(valor: str | None) -> int | None:
    v = vacio_a_none(valor)
    return int(v) if v is not None else None


def en_lotes(filas: list[dict[str, Any]]) -> Iterator[list[dict[str, Any]]]:
    for i in range(0, len(filas), TAMANO_LOTE):
        yield filas[i : i + TAMANO_LOTE]


def upsert(conexion: Connection, modelo: Any, filas: list[dict[str, Any]], clave: str) -> None:
    """INSERT … ON CONFLICT (clave) DO UPDATE con las columnas recibidas."""
    if not filas:
        return
    for lote in en_lotes(filas):
        sentencia = insert(modelo).values(lote)
        columnas = {c: sentencia.excluded[c] for c in lote[0] if c != clave}
        if columnas:
            sentencia = sentencia.on_conflict_do_update(index_elements=[clave], set_=columnas)
        else:
            sentencia = sentencia.on_conflict_do_nothing(index_elements=[clave])
        conexion.execute(sentencia)


def mapa(conexion: Connection, columna_clave: Any, columna_id: Any) -> dict[Any, int]:
    return {clave: id_ for clave, id_ in conexion.execute(select(columna_clave, columna_id))}


def cargar(conexion: Connection, carpeta: Path, podar: bool = False) -> dict[str, int]:
    """Carga todos los CSV de `carpeta`. Devuelve cuántas filas se procesaron de cada tipo."""
    periodos = leer_csv(carpeta, "periodos.csv")
    upsert(
        conexion,
        Periodo,
        [
            {
                "nombre": p["nombre"],
                "inicio_ma": flotante(p["inicio_ma"]),
                "fin_ma": flotante(p["fin_ma"]),
            }
            for p in periodos
        ],
        "nombre",
    )
    dietas = leer_csv(carpeta, "dietas.csv")
    upsert(conexion, Dieta, [{"nombre": d["nombre"]} for d in dietas], "nombre")
    paises = leer_csv(carpeta, "paises.csv")
    upsert(
        conexion,
        Pais,
        [
            {
                "nombre": p["nombre"],
                "iso": p["iso"],
                "continente": vacio_a_none(p["continente"]),
                "lat": flotante(p["lat"]),
                "lng": flotante(p["lng"]),
            }
            for p in paises
        ],
        "iso",
    )

    id_periodo = mapa(conexion, Periodo.nombre, Periodo.id)
    id_dieta = mapa(conexion, Dieta.nombre, Dieta.id)
    id_pais = mapa(conexion, Pais.iso, Pais.id)

    dinosaurios = leer_csv(carpeta, "dinosaurios_limpio.csv")
    filas_dino = []
    for d in dinosaurios:
        periodo, dieta = vacio_a_none(d["periodo"]), vacio_a_none(d["dieta"])
        filas_dino.append(
            {
                "nombre": d["nombre"],
                "nombre_cientifico": d["nombre_cientifico"],
                "grupo": vacio_a_none(d["grupo"]),
                "periodo_id": id_periodo[periodo] if periodo else None,
                "dieta_id": id_dieta[dieta] if dieta else None,
                "longitud_m": flotante(d["longitud_m"]),
                "peso_kg": flotante(d["peso_kg"]),
                "altura_m": flotante(d["altura_m"]),
                "descripcion": vacio_a_none(d["descripcion"]),
                "fuente_descripcion": vacio_a_none(d["fuente_descripcion"]),
                "wikidata_id": vacio_a_none(d["wikidata_id"]),
                "pbdb_id": entero(d["pbdb_id"]),
                "especie_tipo": vacio_a_none(d.get("especie_tipo")),
                "especies": separar_especies(d.get("especies")),
                "texto_busqueda": texto_busqueda(separar_especies(d.get("especies"))),
                "descubridor": vacio_a_none(d["descubridor"]),
                "anio_descubrimiento": entero(d["anio_descubrimiento"]),
                "fuentes": json.loads(d["fuentes"]) if d["fuentes"] else {},
            }
        )
    upsert(conexion, Dinosaurio, filas_dino, "nombre_cientifico")
    id_dino = mapa(conexion, Dinosaurio.nombre_cientifico, Dinosaurio.id)
    ids_cargados = [id_dino[d["nombre_cientifico"]] for d in dinosaurios]

    # Imágenes y curiosidades: se reemplazan por completo para los dinosaurios cargados.
    conexion.execute(delete(Imagen).where(Imagen.dinosaurio_id.in_(ids_cargados)))
    conexion.execute(delete(Curiosidad).where(Curiosidad.dinosaurio_id.in_(ids_cargados)))
    imagenes = leer_csv(carpeta, "imagenes.csv")
    filas_img = [
        {
            "dinosaurio_id": id_dino[i["nombre_cientifico"]],
            "url": i["url"],
            "miniatura": vacio_a_none(i["miniatura"]),
            "miniatura_grande": vacio_a_none(i.get("miniatura_grande")),
            "ancho": entero(i.get("ancho")),
            "alto": entero(i.get("alto")),
            "tipo": vacio_a_none(i.get("tipo")),
            "autor": i["autor"],
            "licencia": i["licencia"],
            "url_fuente": i["url_fuente"],
            "es_principal": i["es_principal"] == "true",
        }
        for i in imagenes
    ]
    for lote in en_lotes(filas_img):
        conexion.execute(insert(Imagen).values(lote))
    curiosidades = leer_csv(carpeta, "curiosidades.csv")
    filas_cur = [
        {
            "dinosaurio_id": id_dino[c["nombre_cientifico"]],
            "texto": c["texto"],
            "fuente": c["fuente"],
        }
        for c in curiosidades
    ]
    for lote in en_lotes(filas_cur):
        conexion.execute(insert(Curiosidad).values(lote))

    registros = leer_csv(carpeta, "registros_fosiles.csv")
    upsert(
        conexion,
        RegistroFosil,
        [
            {
                "dinosaurio_id": id_dino[r["nombre_cientifico"]],
                "pais_id": id_pais.get(r["iso"]) if r["iso"] else None,
                "lat": flotante(r["lat"]),
                "lng": flotante(r["lng"]),
                "formacion": vacio_a_none(r["formacion"]),
                "edad_ma": flotante(r["edad_ma"]),
                "paleodb_id": int(r["paleodb_id"]),
            }
            for r in registros
        ],
        "paleodb_id",
    )
    podados = 0
    if podar:
        # Quita los dinosaurios que ya no están en el catálogo (sus datos dependientes se borran en
        # cascada, incluidos favoritos e interacciones: úsalo solo en dev o tras revisar).
        resultado = conexion.execute(delete(Dinosaurio).where(Dinosaurio.id.not_in(ids_cargados)))
        podados = resultado.rowcount
    return {
        "podados": podados,
        "periodos": len(periodos),
        "dietas": len(dietas),
        "paises": len(paises),
        "dinosaurios": len(dinosaurios),
        "imagenes": len(imagenes),
        "curiosidades": len(curiosidades),
        "registros_fosiles": len(registros),
    }


def main() -> None:
    analizador = argparse.ArgumentParser(
        description="Carga el catálogo limpio en la base de datos."
    )
    analizador.add_argument("--dir", type=Path, default=DIR_POR_DEFECTO, help="carpeta con los CSV")
    analizador.add_argument(
        "--podar",
        action="store_true",
        help="borra los dinosaurios que ya no están en el CSV (y sus datos en cascada)",
    )
    args = analizador.parse_args()

    url = obtener_configuracion().database_url_directa
    if not url:
        raise SystemExit("Falta DATABASE_URL_DIRECTA en el .env (ver .env.example).")
    motor = create_engine(url)
    with motor.begin() as conexion:
        conteos = cargar(conexion, args.dir, podar=args.podar)
    motor.dispose()
    for tabla, n in conteos.items():
        print(f"{tabla:18s} {n}")


if __name__ == "__main__":
    main()
