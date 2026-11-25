# ADR-0005: Estrategia de versionado

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

El proyecto se entrega por versiones (v0.1.0 a v1.0.0) que deben poder revisarse por separado: código,
cambios y documentación de cada una. Trabaja una persona con ayuda de un asistente de código, así que las
reglas deben ser simples y verificables.

## Opciones consideradas

### Opción A: SemVer + Conventional Commits + Keep a Changelog + Git Flow ligero + mike
- **Pros:** números de versión con significado; historial legible y filtrable por tipo de cambio;
  `CHANGELOG.md` estándar; ramas `main`/`develop`/`feature/*` sencillas; `mike` publica una copia de la
  documentación por versión, junto con su OpenAPI.
- **Contras:** disciplina extra en cada commit y en cada cierre de versión.

### Opción B: versionado por fecha (CalVer) y trunk-based
- **Pros:** muy simple; sin ramas largas.
- **Contras:** no comunica el alcance de los cambios; no encaja con el plan por entregables.

### Opción C: sin convención formal
- **Pros:** cero esfuerzo inicial.
- **Contras:** imposible saber qué cambió en cada entrega; documentación sin versión.

## Decisión

Usar **SemVer**, **Conventional Commits**, `CHANGELOG.md` en formato **Keep a Changelog** (sección
"Sin publicar" durante el desarrollo), una **etiqueta Git `vX.Y.Z`** por versión, ramas **`main`**
(publicadas), **`develop`** (integración) y **`feature/*`**, y documentación versionada con **MkDocs
Material + mike** (`mike deploy X.Y latest`). El OpenAPI se exporta en `docs/api/vX.Y.Z/`.

## Consecuencias

- Positivas: cada entrega es reproducible y revisable; la documentación de versiones anteriores sigue
  disponible.
- Negativas o riesgos: cerrar una versión tiene varios pasos; se automatizan con la skill
  `taxodino-release`.
- A partir de ahora: ningún push ni cambio de versión sin aprobación de la usuaria.
