# ADR-0004: Recomendador de dos torres

- **Estado:** Aceptado (los atributos del cuestionario se actualizan en ADR-0009: "grupo" reemplaza a "tamaño")
- **Fecha:** 2026-11-24

## Contexto

La app debe recomendar a cada usuario 10 dinosaurios que probablemente le gusten, con una explicación
breve, diversidad (no solo famosos ni todos del mismo grupo) y funcionar desde el primer uso, cuando aún
no hay historial. Las señales son implícitas (vistas, búsquedas, me gusta, favoritos) más un negativo
explícito (no me interesa). El catálogo es de cientos a pocos miles de dinosaurios.

## Opciones consideradas

### Opción A: red de dos torres (usuario y dinosaurio) en PyTorch
- **Pros:** combina historial y atributos (periodo, dieta, tamaño, región), lo que resuelve el arranque en
  frío con el cuestionario; los embeddings de dinosaurio se guardan en pgvector y la consulta es una
  búsqueda de vecinos cercanos, rápida en el servidor gratuito; acepta pesos por tipo de interacción y
  negativos explícitos.
- **Contras:** más complejo de entrenar y evaluar; requiere usuarios sintéticos al principio porque no hay
  datos reales suficientes.

### Opción B: filtrado colaborativo clásico (factorización de matrices)
- **Pros:** simple y probado.
- **Contras:** no maneja bien el arranque en frío; no usa los atributos de los dinosaurios; difícil de
  explicar.

### Opción C: reglas basadas en contenido (sin red neuronal)
- **Pros:** muy fácil de explicar e implementar.
- **Contras:** no aprende de las interacciones; recomendaciones repetitivas; no cumple el objetivo
  académico de usar una red neuronal.

## Decisión

Usar un **modelo de dos torres en PyTorch** con feedback implícito ponderado (vista=1, búsqueda=2,
me gusta=4, favorito=5, no me interesa=-3 como negativo explícito), arranque en frío con el cuestionario,
embeddings en pgvector, re-ranking de diversidad por periodo y dieta, y explicación por recomendación.
Se evalúa con Precision@K y Recall@K contra la línea base de "más populares".

## Consecuencias

- Positivas: recomendaciones desde el primer uso; servicio rápido con pgvector; métricas comparables.
- Negativas o riesgos: las métricas con usuarios sintéticos no reflejan el uso real; se reportan por
  separado de las de usuarios reales.
- A partir de ahora: reentrenamiento semanal; un modelo nuevo solo se activa si mejora al anterior; todo
  se registra en la tabla `modelos` (skill `taxodino-modelo`).
