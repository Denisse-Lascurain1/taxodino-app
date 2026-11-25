# ADR-0006: PostgreSQL con pgvector en CI

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

Desde la v0.2.0 hay migraciones, un script `seed` y, en la v0.3.0, rutas que consultan la base. El esquema
usa funciones propias de PostgreSQL (`vector`, `pg_trgm`, JSONB, índices parciales y GIN), así que no se
puede probar con SQLite. Las pruebas deben correr en GitHub Actions sin costo y sin tocar los datos de Neon.

## Opciones consideradas

### Opción A: contenedor `pgvector/pgvector` como servicio de GitHub Actions
- **Pros:** gratis; el mismo motor y las mismas extensiones que en Neon; cada ejecución empieza con una base
  vacía; sin secretos en CI.
- **Contras:** la versión menor puede no coincidir exactamente con Neon; agrega unos segundos al job.

### Opción B: una rama `ci` de Neon
- **Pros:** el mismo servicio que en producción.
- **Contras:** requiere guardar credenciales en GitHub; las ejecuciones en paralelo chocan entre sí; consume
  horas de cómputo del plan gratuito.

### Opción C: SQLite en memoria
- **Pros:** sin infraestructura.
- **Contras:** no soporta `vector`, `pg_trgm` ni JSONB; las pruebas no probarían el esquema real.

## Decisión

Usar un **servicio `pgvector/pgvector` (PostgreSQL 17)** en el job de backend de CI. Las pruebas que
necesitan base se marcan con `@pytest.mark.db` y se saltan si `TEST_DATABASE_URL` no está definida, así las
pruebas sin base siguen corriendo en cualquier máquina.

## Consecuencias

- Positivas: la migración (`upgrade` → `downgrade` → `upgrade`) y el `seed` se prueban en cada push.
- Negativas o riesgos: en local, las pruebas `db` necesitan Docker o una rama de Neon propia en
  `TEST_DATABASE_URL`; nunca se apuntan a `dev` ni a `main`.
- A partir de ahora: toda prueba que use la base va marcada `db` y limpia lo que crea.
