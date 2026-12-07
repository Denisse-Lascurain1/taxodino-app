# Resultados del modelo v1

!!! warning "Datos sintéticos"
    Estos números salen de **usuarios sintéticos** ([Datos sintéticos](datos-sinteticos.md)): miden
    cuánto recupera cada método las reglas del generador, no cómo le irá con personas. No hay usuarios
    reales todavía.

## Evaluación en prueba

El conjunto de prueba tiene 286 usuarios evaluables (otros 14 tienen menos de 2 positivos). A cada uno
se le escondió el 20 % de sus me gusta y favoritos. Se evaluó **una sola vez** con
`ml/evaluate.py`, con K=10 y las mismas exclusiones para todos: favoritos, me gusta y no me interesa.

| Método | Recall@10 | NDCG@10 | Cobertura del catálogo |
|---|---|---|---|
| Populares | 0.021 | 0.012 | 0.010 |
| «Según tus gustos» (ADR-0015) | **0.098** | **0.064** | **0.343** |
| Modelo v1 | 0.066 | 0.048 | 0.323 |
| Oráculo (gusto real) | 0.111 | 0.080 | 0.329 |

- **Populares**: más me gusta o favoritos entre los usuarios de entrenamiento.
- **«Según tus gustos»**: la misma regla de la app, reimplementada en `ml/src/lineas_base.py`. El
  desempate por `nombre` usa el orden de Python, que puede diferir del de PostgreSQL solo en empates.
- **Modelo v1**: el modelo de dos torres ([Recomendador](index.md#modelo-v1-v050)), con el límite de
  4 dinosaurios por grupo que aplicará la API.
- **Oráculo**: ordena por el gusto real, que ningún recomendador ve. Sirve de referencia de lo que se
  puede acertar con estos datos. No es un techo estricto: tiene el mismo límite de 4 por grupo y
  empates.

Detalle completo, incluidas otras métricas y segmentos que todavía no se comentan:
`ml/models/resultados_prueba_v1.json`.

## Decisión de activación

Criterio, fijado antes de mirar la prueba: el modelo se activa solo si supera a «Según tus gustos» en
Recall@10 **y** en NDCG@10 sin bajar la cobertura.

| Condición | Modelo v1 | «Según tus gustos» | ¿Cumple? |
|---|---|---|---|
| Recall@10 mayor | 0.066 | 0.098 | No |
| NDCG@10 mayor | 0.048 | 0.064 | No |
| Cobertura igual o mayor | 0.323 | 0.343 | No |

**El modelo v1 queda inactivo.** La app sigue usando «Según tus gustos». La diferencia en Recall@10
(−0.033) tiene un intervalo del 95 % entre −0.063 y −0.005, según un remuestreo pareado por usuario,
así que el modelo es peor y no solo empata.

## Notas

- **Semillas:** el modelo se eligió entre 5 semillas por su NDCG@10 de validación (0.074). Por eso la
  validación era optimista: en prueba bajó a 0.048. La variación entre semillas (0.056 a 0.074 en
  validación) era mayor que la de los hiperparámetros ([Modelo v1](index.md#modelo-v1-v050)).
- **Hipótesis pendiente, sin analizar:** el límite de 4 por grupo se aplica al modelo y no a «Según tus
  gustos», que en la app no lo tiene. Los usuarios sintéticos prefieren 1 o 2 grupos, así que el límite
  puede sacar de la lista dinosaurios relevantes. Esa hipótesis se revisa con validación en otra
  ocasión. Este conjunto de prueba ya no sirve para decidirlo.
- Quedan para otro día: las gráficas, los segmentos, la ablación en prueba y el ADR-0022.
