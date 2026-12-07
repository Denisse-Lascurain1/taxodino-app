"""Catálogo de dinosaurios para el recomendador, leído de data/clean/ (los mismos CSV que carga
`backend/scripts/seed.py`, así que son los mismos 1349 dinosaurios que hay en la base).

No se conecta a ninguna base. La clave estable es `nombre_cientifico` (la misma que usa `seed` para el
upsert), porque los `id` de la base pueden cambiar entre `dev` y `main`.

Nada se inventa: lo que falta queda vacío (dieta desconocida, sin grupo, sin época). Las épocas de
un dinosaurio son su periodo o, si su primera aparición cruza el límite de dos épocas, las dos de
`fuentes.periodo.entre` (docs/ml/index.md).
"""

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_CATALOGO = RAIZ / "data" / "clean"

DIETAS = ("Carnívoro", "Herbívoro", "Omnívoro")


@dataclass(frozen=True)
class Dinosaurio:
    indice: int  # posición en el catálogo ordenado por nombre científico (0…N-1)
    nombre_cientifico: str
    nombre: str
    grupo: str | None
    periodo: str | None  # época única (lo que compara «Según tus gustos»)
    epocas: tuple[str, ...]  # periodo o las dos épocas de `entre`
    dieta: str | None  # None = desconocida
    nivel_dieta: str | None  # "confirmada" o "inferida por clado"
    continentes: tuple[str, ...]  # de los registros fósiles
    paises: tuple[str, ...]  # códigos ISO de los registros fósiles
    tiene_medidas: bool  # longitud, peso o altura en Wikidata
    ficha_completa: bool  # misma definición que backend/app/services/presentacion.py


@dataclass(frozen=True)
class Catalogo:
    dinosaurios: tuple[Dinosaurio, ...]
    epocas: tuple[str, ...]  # en orden geológico
    grupos: tuple[str, ...]
    continentes: tuple[str, ...]

    def __len__(self) -> int:
        return len(self.dinosaurios)

    def por_nombre(self) -> dict[str, Dinosaurio]:
        return {d.nombre_cientifico: d for d in self.dinosaurios}


def _leer(carpeta: Path, nombre: str) -> list[dict[str, str]]:
    with (carpeta / nombre).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _vacio(valor: str | None) -> str | None:
    return valor.strip() or None if valor else None


def cargar_catalogo(carpeta: Path = CARPETA_CATALOGO) -> Catalogo:
    epocas = tuple(
        p["nombre"] for p in sorted(_leer(carpeta, "periodos.csv"), key=lambda p: -float(p["inicio_ma"]))
    )
    continente_de = {p["iso"]: _vacio(p["continente"]) for p in _leer(carpeta, "paises.csv")}

    paises: dict[str, set[str]] = defaultdict(set)
    for r in _leer(carpeta, "registros_fosiles.csv"):
        if r["iso"]:
            paises[r["nombre_cientifico"]].add(r["iso"])

    con_imagen = {
        i["nombre_cientifico"] for i in _leer(carpeta, "imagenes.csv") if i["es_principal"] == "true"
    }

    filas = sorted(_leer(carpeta, "dinosaurios_limpio.csv"), key=lambda d: d["nombre_cientifico"])
    dinosaurios = []
    for indice, d in enumerate(filas):
        fuentes = json.loads(d["fuentes"]) if d["fuentes"] else {}
        periodo, dieta, grupo = _vacio(d["periodo"]), _vacio(d["dieta"]), _vacio(d["grupo"])
        entre = (fuentes.get("periodo") or {}).get("entre") or []
        epocas_dino = (periodo,) if periodo else tuple(e for e in entre if e in epocas)
        isos = tuple(sorted(paises.get(d["nombre_cientifico"], set())))
        continentes = tuple(sorted({c for iso in isos if (c := continente_de.get(iso))}))
        tiene_medidas = any(_vacio(d[c]) for c in ("longitud_m", "peso_kg", "altura_m"))
        dinosaurios.append(
            Dinosaurio(
                indice=indice,
                nombre_cientifico=d["nombre_cientifico"],
                nombre=d["nombre"],
                grupo=grupo,
                periodo=periodo,
                epocas=epocas_dino,
                dieta=dieta,
                nivel_dieta=(fuentes.get("dieta") or {}).get("nivel") if dieta else None,
                continentes=continentes,
                paises=isos,
                tiene_medidas=tiene_medidas,
                ficha_completa=bool(
                    _vacio(d["descripcion"])
                    and d["nombre_cientifico"] in con_imagen
                    and grupo
                    and periodo
                    and dieta
                    and tiene_medidas
                ),
            )
        )
    return Catalogo(
        dinosaurios=tuple(dinosaurios),
        epocas=epocas,
        grupos=tuple(sorted({d.grupo for d in dinosaurios if d.grupo})),
        continentes=tuple(sorted({c for d in dinosaurios for c in d.continentes})),
    )
