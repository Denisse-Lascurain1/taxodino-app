# Recomendador

Modelo de **dos torres** en PyTorch (ver [ADR-0004](../adr/0004-recomendador-de-dos-torres.md)).
Se implementa en la v0.5.0.

## Señales y pesos

| Interacción    | Peso |
|----------------|------|
| vista          | 1    |
| búsqueda       | 2    |
| me gusta       | 4    |
| favorito       | 5    |
| no me interesa | -3 (negativo explícito) |

## Funcionamiento previsto

1. **Arranque en frío:** el cuestionario de gustos (dieta, periodo, tamaño, región) alimenta la torre de
   usuario cuando todavía no hay historial.
2. **Embeddings:** la torre de dinosaurio genera un `embedding` por dinosaurio que se guarda en pgvector.
3. **`/recomendaciones`:** busca los vecinos más cercanos al vector del usuario, excluye los que ya marcó
   como me gusta, favorito o no me interesa, aplica un re-ranking de diversidad (periodos y dietas, no
   solo famosos) y devuelve los 10 primeros con su puntuación y una explicación breve.
4. **Actualización:** la lista se recalcula con cada "me gusta" o "no me interesa"; el modelo se reentrena
   cada semana y solo se activa si mejora al anterior.

## Evaluación

Precision@K y Recall@K (K=10) y diversidad de la lista, contra la línea base de "más populares".
Las métricas de usuarios sintéticos y reales se reportan por separado. Los resultados de cada versión del
modelo se publican en `docs/ml/resultados-vN.md`.
