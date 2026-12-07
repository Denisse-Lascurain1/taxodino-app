"""De puntuaciones a una lista de 10: excluye lo ya marcado y limita a 4 por grupo (diversidad).

Es la misma regla que aplicará `/v1/recomendaciones` (etapa 4), para que las métricas midan lo que verá
la usuaria.
"""

from collections import Counter
from collections.abc import Sequence

import numpy as np

K = 10
MAX_POR_GRUPO = 4


def recomendar(
    puntuaciones: np.ndarray,
    excluidos: set[int],
    grupos: Sequence[str | None],
    k: int = K,
    max_por_grupo: int = MAX_POR_GRUPO,
) -> list[int]:
    """Índices en orden de puntuación (empates por índice, es decir por nombre científico)."""
    orden = np.lexsort((np.arange(len(puntuaciones)), -puntuaciones))
    por_grupo: Counter = Counter()
    lista: list[int] = []
    sobrantes: list[int] = []
    for i in orden:
        i = int(i)
        if i in excluidos:
            continue
        if por_grupo[grupos[i]] >= max_por_grupo:
            sobrantes.append(i)
            continue
        por_grupo[grupos[i]] += 1
        lista.append(i)
        if len(lista) == k:
            return lista
    # Si no alcanzan los grupos distintos, se completa con los mejores que quedaron fuera.
    return lista + sobrantes[: k - len(lista)]
