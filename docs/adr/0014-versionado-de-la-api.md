# ADR-0014: Versionado de la API

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

La app móvil se instala en teléfonos y no todos la actualizan a la vez: durante un tiempo convivirán
versiones viejas y nuevas de la app contra la misma API. Un cambio incompatible en una ruta rompería las
apps viejas.

## Opciones consideradas

### Opción A: prefijo de versión en la ruta (`/v1/...`)
- **Pros:** explícito, fácil de ver en logs y en la documentación; permite servir `/v1` y `/v2` a la vez.
- **Contras:** rutas un poco más largas.

### Opción B: versión en un encabezado (`Accept-Version`)
- **Pros:** URLs limpias.
- **Contras:** invisible en logs y enlaces; más fácil de olvidar en el cliente; más difícil de probar.

### Opción C: sin versionado
- **Pros:** simple.
- **Contras:** cualquier cambio incompatible rompe las apps ya instaladas.

## Decisión

**Todas las rutas de la API van bajo `/v1`** (`PREFIJO_API` en `app/main.py`). Una prueba comprueba que
todas las rutas del OpenAPI empiezan por `/v1/`.

La única excepción es `GET /health`, que también existe **fuera** de `/v1`. Es infraestructura: el chequeo
de salud de Render y el ping para despertar el servidor. No aparece en el OpenAPI; para la app existe
`GET /v1/health`.

Dentro de `/v1` solo se hacen cambios **compatibles**: agregar rutas o campos opcionales. Un cambio
incompatible (quitar o renombrar campos, cambiar significados) se hace en `/v2`, manteniendo `/v1` mientras
haya apps que la usen.

## Consecuencias

- Positivas: las apps viejas siguen funcionando; la versión es visible en todas partes.
- Negativas o riesgos: mantener dos versiones a la vez cuesta trabajo; hay que decidir cuándo retirar una.
- A partir de ahora: el OpenAPI de cada versión del proyecto se exporta a `docs/api/vX.Y.Z/` y la app
  guarda en `lib/api.ts` la URL base con `/v1`.
