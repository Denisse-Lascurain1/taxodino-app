# ADR-0018: Tipos de la app generados desde el OpenAPI

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

La app consume unas 30 rutas de la API. Si los tipos de TypeScript de la app se escriben a mano, cualquier
cambio en el backend (un campo nuevo, un nombre distinto) se descubre en el teléfono y no al compilar. El
backend ya publica su contrato en OpenAPI (FastAPI lo genera) y se exporta en cada versión (ADR-0014).

## Opciones consideradas

### Opción A: tipos escritos a mano
- **Pros:** sin herramientas extra.
- **Contras:** se desincronizan; duplican el trabajo del backend.

### Opción B: cliente completo generado (p. ej. `openapi-generator`)
- **Pros:** no hay que escribir el cliente.
- **Contras:** código generado grande y difícil de leer; no controlamos los reintentos, la renovación de
  sesión ni los errores en español, que son justo lo delicado.

### Opción C: solo los tipos, generados con `openapi-typescript`, y cliente propio
- **Pros:** un archivo de tipos sin código en tiempo de ejecución; el cliente pequeño y probado sigue siendo
  nuestro; `tsc` avisa cuando el backend cambia algo que la app usa.
- **Contras:** hay que regenerar los tipos al cambiar la API.

## Decisión

Opción C:

1. Desde `backend/`: `python -m scripts.exportar_openapi ../mobile/lib/api/openapi.json`.
2. En `mobile/`: `npm run tipos-api`, que genera `lib/api/esquema.ts`. **No se edita a mano.**
3. `lib/api/tipos.ts` da nombres cortos a los tipos que usan las pantallas (`DinosaurioResumen`,
   `Recomendaciones`, …), y `lib/api/rutas.ts` tiene una función tipada por ruta.

`openapi-typescript` (versión fija 7.13.0) se ejecuta con `npx` y **no** se instala como dependencia, porque
declara TypeScript 5 como dependencia par y el proyecto usa TypeScript 6. Así no hace falta forzar la
instalación con `--legacy-peer-deps`, y el resultado es el mismo archivo.

## Consecuencias

- Positivas: un cambio incompatible en la API rompe `tsc` en CI en lugar de la app en el teléfono.
- Negativas o riesgos: si alguien olvida regenerar, la app compila con tipos viejos. Lo mitiga la skill
  `taxodino-endpoint`, que incluye regenerar los tipos al agregar o cambiar una ruta.
- A partir de ahora: `lib/api/openapi.json` y `lib/api/esquema.ts` se actualizan juntos en el mismo commit
  que el cambio de la API.
