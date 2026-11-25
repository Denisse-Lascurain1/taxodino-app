# Recomendador de Taxodino

Red neuronal de **dos torres** (usuario y dinosaurio) en PyTorch que estima qué tan probable es que a un
usuario le guste cada dinosaurio. Se implementa en la **v0.5.0** con la skill `taxodino-modelo`.

## Señales (feedback implícito)

| Interacción      | Peso |
|------------------|------|
| vista            | 1    |
| búsqueda         | 2    |
| me gusta         | 4    |
| favorito         | 5    |
| no me interesa   | -3 (ejemplo negativo explícito) |

## Piezas

- **Torre de usuario:** preferencias del cuestionario (dieta, periodo, tamaño, región) + historial.
- **Torre de dinosaurio:** periodo, dieta, tamaño, región, grupo.
- **Arranque en frío:** solo el cuestionario de gustos.
- **Servicio:** los embeddings de dinosaurios se guardan en pgvector y `/recomendaciones` busca los
  vecinos más cercanos, excluye lo ya marcado y aplica un re-ranking de diversidad (periodos y dietas).
- **Evaluación:** Precision@K y Recall@K (K=10) y diversidad, contra "más populares".
- **Reentrenamiento:** semanal. Un modelo nuevo solo se activa si mejora al anterior.

## Carpetas

- `data/`: exportaciones para entrenar (fuera de git si contienen datos de usuarios).
- `src/`: código del modelo y de los usuarios sintéticos.
- `models/`: modelos versionados (`modelo_vN.pt` fuera de git, `modelo_vN.json` con metadatos).
- `train.py`, `evaluate.py`: puntos de entrada.
