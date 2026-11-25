# ADR-0007: Dimensión 64 del embedding

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

La columna `dinosaurios.embedding` (pgvector) guarda la salida de la torre de dinosaurio del recomendador
(ADR-0004), y la API busca los vecinos más cercanos al vector del usuario. La dimensión se fija en la
migración: cambiarla después obliga a migrar la columna y recalcular todos los vectores. El catálogo tiene
del orden de cientos a pocos miles de dinosaurios y unos pocos atributos (periodo, dieta, tamaño, región,
grupo), y el servidor es el plan gratuito de Render.

## Opciones consideradas

### Opción A: 32 dimensiones
- **Pros:** muy ligero; suficiente para pocos atributos.
- **Contras:** poco margen si después se agregan señales (texto de la descripción, más historial).

### Opción B: 64 dimensiones
- **Pros:** margen para crecer sin sobreajustar con un catálogo pequeño; 256 bytes por vector; la búsqueda
  exacta sobre unos miles de filas es instantánea, y si hiciera falta, un índice HNSW es barato.
- **Contras:** algo más de memoria y tiempo de entrenamiento que 32.

### Opción C: 128 dimensiones o más
- **Pros:** más capacidad expresiva.
- **Contras:** con tan pocos datos tiende a sobreajustar; más costo sin beneficio claro.

## Decisión

Usar **64 dimensiones** (`vector(64)`), definidas en una sola constante: `DIMENSION_EMBEDDING` en
`backend/app/models/base.py`. El modelo de `ml/` debe producir vectores de ese tamaño.

## Consecuencias

- Positivas: tamaño fijo y conocido para el modelo y la base.
- Negativas o riesgos: cambiarla requiere una migración nueva, reentrenar y recalcular todos los embeddings.
- A partir de ahora: `ml/` importa o replica esa constante y una prueba verifica que coincidan.
