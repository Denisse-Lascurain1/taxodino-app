"""Líneas base y techo de la evaluación (ADR-0022).

- **Según tus gustos**: la misma regla que `recomendar_por_gustos` de
  `backend/app/services/recomendaciones.py` (ADR-0015): puntuación = coincidencias / preguntas
  respondidas (grupo, dieta, periodo —solo el campo `periodo`, no `entre`— y región por continente o
  país); solo dinosaurios con al menos una coincidencia; orden por coincidencias, luego ficha completa y
  luego `nombre`. Sin cuestionario: fichas completas en un orden fijo por md5 (la app usa md5 del id y la
  fecha, que cambia cada día; aquí se fija para que sea reproducible). Sin límite por grupo, como en la app.
- **Populares**: más me gusta o favorito entre los usuarios de entrenamiento.
- **Oráculo**: conoce el gusto real (que el modelo no ve) y ordena por la afinidad esperada del generador,
  sin ruido. No es un recomendador posible: es el techo de lo que se puede acertar con estos datos.

Todas excluyen lo mismo que la app: favoritos, me gusta y no me interesa.
"""

import hashlib
from collections.abc import Mapping, Sequence

import numpy as np

from src.catalogo import Catalogo
from src.recomendar import K, recomendar
from src.sinteticos import PESO_DIETA, PESO_EPOCA, PESO_GRUPO, PESO_REGION, UsuarioSintetico

PREGUNTAS = ("grupo", "dieta", "periodo", "region")
SAL_SIN_CUESTIONARIO = "taxodino-v1"


def _orden_fijo(nombre_cientifico: str) -> str:
    return hashlib.md5((nombre_cientifico + SAL_SIN_CUESTIONARIO).encode(), usedforsecurity=False).hexdigest()


def segun_tus_gustos(
    cuestionario: Mapping[str, Sequence[str]], excluir: set[int], catalogo: Catalogo, k: int = K
) -> list[int]:
    respondidas = [p for p in PREGUNTAS if cuestionario.get(p)]
    if not respondidas:
        fichas = [d for d in catalogo.dinosaurios if d.ficha_completa and d.indice not in excluir]
        return [d.indice for d in sorted(fichas, key=lambda d: _orden_fijo(d.nombre_cientifico))[:k]]
    elegidos = {p: set(cuestionario[p]) for p in respondidas}
    filas = []
    for d in catalogo.dinosaurios:
        if d.indice in excluir:
            continue
        coincide = {
            "grupo": d.grupo in elegidos.get("grupo", ()),
            "dieta": d.dieta in elegidos.get("dieta", ()),
            "periodo": d.periodo in elegidos.get("periodo", ()),
            "region": bool((set(d.continentes) | set(d.paises)) & elegidos.get("region", set())),
        }
        total = sum(coincide[p] for p in respondidas)
        if total:
            filas.append((-total, not d.ficha_completa, d.nombre, d.indice))
    return [f[3] for f in sorted(filas)[:k]]


def popularidad(entrenamiento: Sequence[UsuarioSintetico], indice: Mapping[str, int], n: int) -> np.ndarray:
    conteo = np.zeros(n)
    for u in entrenamiento:
        for i in {indice[nombre] for nombre, tipo in u.interacciones if tipo in ("me_gusta", "favorito")}:
            conteo[i] += 1
    return conteo


def populares(conteo: np.ndarray, excluir: set[int], k: int = K) -> list[int]:
    return recomendar(conteo, excluir, [None] * len(conteo), k, max_por_grupo=k)


def afinidad_esperada(usuario: UsuarioSintetico, catalogo: Catalogo) -> np.ndarray:
    """La afinidad del generador (src/sinteticos.py) sin su ruido."""
    real = usuario.gusto_real
    grupos, epocas = set(real["grupo"]), set(real["periodo"])
    region, dieta = set(real["region"]), set(real["dieta"])
    return np.array(
        [
            PESO_GRUPO * (d.grupo in grupos)
            + PESO_EPOCA * bool(set(d.epocas) & epocas)
            + PESO_REGION * bool(set(d.continentes) & region)
            + PESO_DIETA * (d.dieta in dieta)
            + usuario.afinidad_conocidos * d.tiene_medidas
            for d in catalogo.dinosaurios
        ]
    )


def oraculo(usuario: UsuarioSintetico, excluir: set[int], catalogo: Catalogo, k: int = K) -> list[int]:
    """Con el mismo límite de 4 por grupo que el modelo."""
    grupos = [d.grupo for d in catalogo.dinosaurios]
    return recomendar(afinidad_esperada(usuario, catalogo), excluir, grupos, k)
