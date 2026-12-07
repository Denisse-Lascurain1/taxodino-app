"""Métricas de evaluación con K=10 (ADR-0022): Recall@K, NDCG@K y cobertura del catálogo.

- Recall@K: fracción de los dinosaurios escondidos que aparecen en los K recomendados.
- NDCG@K: ganancia lineal con la relevancia (favorito 2, me gusta 1), descontada por posición.
- Cobertura: fracción del catálogo que aparece en la lista de al menos un usuario.
"""

import math
from collections.abc import Mapping, Sequence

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
