# ADR-0002: PostgreSQL en Neon

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

Se necesita una base de datos relacional gratuita y accesible desde Render, con búsqueda tolerante a
errores de escritura (nombres científicos difíciles) y almacenamiento de vectores para las
recomendaciones. También conviene separar los datos de desarrollo de los de producción.

## Opciones consideradas

### Opción A: PostgreSQL en Neon
- **Pros:** plan gratuito; ramas (`dev` y `main`) para separar entornos; soporta `pgvector` y `pg_trgm`;
  conexión *pooled* para la app y directa para migraciones; restauración a un punto en el tiempo.
- **Contras:** el cómputo se suspende sin uso (primera consulta más lenta); límites de almacenamiento y
  horas de cómputo en el plan gratuito.

### Opción B: Supabase (PostgreSQL)
- **Pros:** plan gratuito; también tiene `pgvector`; incluye autenticación y almacenamiento.
- **Contras:** los proyectos gratuitos se pausan tras días sin uso; no hay ramas en el plan gratuito; sus
  servicios extra (auth) no se usarían porque la autenticación es propia.

### Opción C: MySQL (como la versión anterior)
- **Pros:** conocido por el equipo; fácil de hospedar.
- **Contras:** sin `pgvector` ni trigramas equivalentes; habría que usar otro servicio para los vectores.

## Decisión

Usar **PostgreSQL en Neon** con ramas `dev` y `main`, y las extensiones `vector` y `pg_trgm`. La app usa
`DATABASE_URL` (conexión *pooled*) y Alembic usa `DATABASE_URL_DIRECTA` (conexión directa), ambas con el
driver `postgresql+psycopg://` y `sslmode=require`.

## Consecuencias

- Positivas: una sola base para datos, búsqueda difusa y embeddings; entornos separados por rama.
- Negativas o riesgos: latencia al despertar el cómputo (se suma a la de Render); hay que vigilar los
  límites del plan gratuito.
- A partir de ahora: las migraciones se prueban primero en `dev`; los respaldos se documentan y nunca se
  guardan en el repositorio.
