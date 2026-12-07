"""Métricas de evaluación con K=10 (ADR-0022): Recall@K, NDCG@K y cobertura del catálogo.

- Recall@K: fracción de los dinosaurios escondidos que aparecen en los K recomendados.
- NDCG@K: ganancia lineal con la relevancia (favorito 2, me gusta 1), descontada por posición.
- Cobertura: fracción del catálogo que aparece en la lista de al menos un usuario.
"""

import math
from collections.abc import Mapping, Sequence

from src.catalogo import Catalogo

K = 10


def recall(recomendados: Sequence[int], relevantes: Mapping[int, int], k: int = K) -> float:
    if not relevantes:
        return 0.0
    return sum(1 for i in recomendados[:k] if i in relevantes) / len(relevantes)


def precision(recomendados: Sequence[int], relevantes: Mapping[int, int], k: int = K) -> float:
    return sum(1 for i in recomendados[:k] if i in relevantes) / k


def ndcg(recomendados: Sequence[int], relevantes: Mapping[int, int], k: int = K) -> float:
    dcg = sum(relevantes.get(i, 0) / math.log2(p + 2) for p, i in enumerate(recomendados[:k]))
    ideal = sorted(relevantes.values(), reverse=True)[:k]
    idcg = sum(r / math.log2(p + 2) for p, r in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def cobertura(listas: Sequence[Sequence[int]], n_catalogo: int) -> float:
    return len({i for lista in listas for i in lista}) / n_catalogo


def diversidad(listas: Sequence[Sequence[int]], catalogo: Catalogo, k: int = K) -> dict[str, float]:
    """Promedio por lista de grupos, épocas y dietas distintas («desconocida» cuenta como una), y qué
    fracción de lo recomendado no tiene dieta o no tiene medidas (catálogo: 5 % y 77 %)."""
    d = catalogo.dinosaurios
    recortadas = [lista[:k] for lista in listas if lista]
    todos = [i for lista in recortadas for i in lista]
    n = max(len(recortadas), 1)
    return {
        "grupos_distintos": sum(len({d[i].grupo for i in lista}) for lista in recortadas) / n,
        "epocas_distintas": sum(len({e for i in lista for e in d[i].epocas}) for lista in recortadas) / n,
        "dietas_distintas": sum(len({d[i].dieta for i in lista}) for lista in recortadas) / n,
        "fraccion_sin_dieta": sum(d[i].dieta is None for i in todos) / max(len(todos), 1),
        "fraccion_sin_medidas": sum(not d[i].tiene_medidas for i in todos) / max(len(todos), 1),
        "largo_medio": len(todos) / max(len(listas), 1),
    }


def resumir(
    listas: Sequence[Sequence[int]], relevantes: Sequence[Mapping[int, int]], n_catalogo: int, k: int = K
) -> dict[str, float]:
    n = len(listas)
    return {
        f"recall@{k}": sum(recall(lista, r, k) for lista, r in zip(listas, relevantes, strict=True)) / n,
        f"ndcg@{k}": sum(ndcg(lista, r, k) for lista, r in zip(listas, relevantes, strict=True)) / n,
        f"precision@{k}": sum(precision(lista, r, k) for lista, r in zip(listas, relevantes, strict=True))
        / n,
        "cobertura": cobertura([lista[:k] for lista in listas], n_catalogo),
    }
