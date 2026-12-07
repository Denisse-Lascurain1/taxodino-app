"""Torre de usuario del recomendador en Python puro, sin PyTorch (se servirá en la etapa 4).

Reproduce `TorreUsuario` de `ml/src/modelo.py` con los pesos que exporta `ml/train.py` en
`modelo_vN.json` (en esta carpeta). Los embeddings de los dinosaurios vienen de pgvector; aquí solo
se combinan. `ml/tests/test_modelo.py` comprueba que da lo mismo que PyTorch (diferencia < 1e-5).

Entrada, en este orden: cuestionario multi-hot (grupo, dieta, periodo, región, y si respondió algo),
media ponderada de los embeddings de sus positivos, media de sus «no me interesa», y si tiene cada
uno.
Los valores del cuestionario que no están en el vocabulario del modelo se ignoran.
"""

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

CARPETA = Path(__file__).resolve().parent

Vector = Sequence[float]


def cargar_modelo(ruta: Path) -> dict[str, Any]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def vector_cuestionario(
    modelo: Mapping[str, Any], cuestionario: Mapping[str, Iterable[str]]
) -> list[float]:
    vector: list[float] = []
    respondio = False
    for pregunta in modelo["preguntas"]:
        elegidos = set(cuestionario.get(pregunta) or ())
        parte = [1.0 if opcion in elegidos else 0.0 for opcion in modelo["vocabulario"][pregunta]]
        respondio = respondio or any(parte)
        vector.extend(parte)
    vector.append(1.0 if respondio else 0.0)
    return vector


def _media(vectores: Sequence[tuple[Vector, float]], dimension: int) -> list[float]:
    total = sum(peso for _, peso in vectores)
    if total <= 0:
        return [0.0] * dimension
    return [sum(v[k] * peso for v, peso in vectores) / total for k in range(dimension)]


def vector_usuario(
    modelo: Mapping[str, Any],
    cuestionario: Mapping[str, Iterable[str]],
    positivos: Sequence[tuple[Vector, float]],
    negativos: Sequence[Vector],
) -> list[float]:
    """Vector normalizado del usuario.

    `positivos`: (embedding del dinosaurio, mayor peso de sus señales) por cada dinosaurio visto,
    buscado, con me gusta o favorito (sin los que tienen «no me interesa»). `negativos`: embeddings
    de los dinosaurios con «no me interesa»."""
    dimension = modelo["dimension"]
    con_positivos = sum(peso for _, peso in positivos) > 0
    x = (
        vector_cuestionario(modelo, cuestionario)
        + _media(positivos, dimension)
        + _media([(v, 1.0) for v in negativos], dimension)
        + [1.0 if con_positivos else 0.0, 1.0 if negativos else 0.0]
    )
    capas = modelo["capas"]
    for numero, capa in enumerate(capas):
        x = [
            sum(w * xi for w, xi in zip(fila, x, strict=True)) + b
            for fila, b in zip(capa["pesos"], capa["sesgo"], strict=True)
        ]
        if numero < len(capas) - 1:
            x = [max(0.0, v) for v in x]
    norma = math.sqrt(sum(v * v for v in x))
    return [v / max(norma, 1e-12) for v in x]
