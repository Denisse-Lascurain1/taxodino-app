# Registro de cambios

Todos los cambios importantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

## [0.2.0] - 2026-11-25

### Agregado

- Modelos SQLAlchemy de las 14 tablas: catálogos, dinosaurios, usuarios y recomendaciones.
- Migración inicial `0001`: extensiones `vector` y `pg_trgm`, todo el esquema e índices trigram
  sobre `nombre` y `nombre_cientifico`.
- Columnas `grupo`, `pbdb_id` y `fuentes` (atribución por campo) en `dinosaurios`.
- Conexión a la base para la app (`app/core/db.py`) con la URL pooled de Neon.
- Pruebas del esquema y pruebas `db` de la migración con PostgreSQL + pgvector en CI.
- ADR-0006 (PostgreSQL con pgvector en CI), ADR-0007 (dimensión 64 del embedding) y
  ADR-0008 (catálogo inicial desde fuentes abiertas).
- `.gitattributes` para usar finales de línea LF.
- Cliente HTTP para fuentes externas con User-Agent, límite de velocidad, reintentos y caché local.
- Construcción del catálogo desde PBDB, Wikidata, Wikimedia Commons y Wikipedia en español, con
  reglas de limpieza, atribución por campo y `reporte_limpieza.md` (ADR-0008).
- Catálogo limpio en `data/clean/` (dinosaurios, imágenes, registros fósiles, curiosidades,
  periodos, dietas y países).
- Siluetas SVG originales por grupo para dinosaurios sin imagen libre.
- Script `seed` idempotente que carga `data/clean/` en la base.
- Página de documentación del catálogo y pruebas de las reglas de limpieza y del `seed`.
- Artículo de Wikipedia ES por el sitelink `eswiki` de Wikidata (con P842 = id de PBDB) y búsqueda por
  título solo como respaldo: el catálogo pasa de 1309 a 1349 dinosaurios (40 recuperados, ninguno perdido).
- Excepciones documentadas a las reglas de limpieza (`data/scripts/excepciones.json`): *Changchunsaurus*
  y *Balaur*.
- Nivel de la dieta (confirmada en el género o inferida por clado) y reporte de cobertura con "ficha
  completa".
- `data/clean/ATRIBUCION.md` con fuentes y licencias, incluido en la documentación.
- Migración `0002`: el cuestionario de gustos pregunta por grupo en lugar de tamaño; `preferencias_usuario`
  solo admite dieta, periodo, grupo y región (ADR-0009).
- Periodo "Entre <época 1> y <época 2>" cuando la primera aparición cruza dos épocas (43 dinosaurios),
  guardado en `fuentes.periodo.entre`.
- Reglas de presentación (`app/services/presentacion.py`): dieta "(inferida por su grupo)", periodo entre
  épocas e indicador de ficha completa, que no filtra (ADR-0010).
- Plan del recomendador actualizado: entradas sin medidas obligatorias y nota sobre la correlación entre
  dieta y grupo.
- Opción `--podar` del `seed` y protección de las pruebas `db` contra apuntar a `dev` o `main`
  (`TEST_DATABASE_URL`).

## [0.1.0] - 2026-11-24

### Agregado

- Estructura del repositorio: `backend/`, `mobile/`, `ml/`, `data/` y `docs/`.
- `CLAUDE.md` con las reglas del proyecto y skills `taxodino-release`, `taxodino-adr`,
  `taxodino-datos`, `taxodino-endpoint`, `taxodino-pantalla` y `taxodino-modelo`.
- Backend FastAPI con la ruta `GET /health`, configuración por `.env` y Alembic inicializado.
- App Expo (Expo Router, TanStack Query, expo-secure-store) con la pantalla de bienvenida.
- Documentación en MkDocs Material con `mike`, diagrama entidad-relación y ADR 0001 a 0005.
- Integración continua en GitHub Actions: pruebas, lint y build de la documentación.
- `README.md`, `LICENSE` (MIT), `.gitignore` y `.env.example`.
