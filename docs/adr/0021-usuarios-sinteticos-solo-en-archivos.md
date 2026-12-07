# ADR-0021: Usuarios sintéticos solo en archivos

- **Estado:** Aceptado
- **Fecha:** 2026-12-07

## Contexto

El recomendador de dos torres (ADR-0004) necesita interacciones para entrenar, y la app todavía no tiene
usuarios reales con historial. Hay que generar usuarios sintéticos. El skill `taxodino-modelo` decía
crearlos en la tabla `usuarios` con `es_sintetico=true` y registrar ahí sus interacciones. Pero la
usuaria pidió que **nunca** se guarden en las bases `dev` ni `main`: mezclarlos con cuentas reales
complica el borrado de cuentas, las métricas y cualquier consulta de la API, y un error podría
mostrarlos como si fueran personas.

## Opciones consideradas

### Opción A: usuarios sintéticos en la base, marcados con `es_sintetico`
- **Pros:** el entrenamiento lee igual que leerá datos reales; la columna ya existe.
- **Contras:** viven junto a las cuentas reales; cada consulta debe acordarse de filtrarlos; ensucian
  `dev` y, por error, podrían llegar a `main`; regenerarlos con otra semilla obliga a borrar filas.

### Opción B: usuarios sintéticos solo en archivos, fuera de git
- **Pros:** imposible mezclarlos con personas; se regeneran en segundos con la semilla
  (`python generar_datos.py`); no consumen la base gratuita; no hay datos que borrar.
- **Contras:** cuando haya usuarios reales, el entrenamiento necesitará un segundo lector (desde la base)
  con el mismo formato.

## Decisión

Opción B:

- `ml/generar_datos.py` genera 2000 usuarios con `SEMILLA = 42` a partir del catálogo real de
  `data/clean/` (los mismos CSV que carga `seed`; sin conectarse a ninguna base) y escribe
  `ml/data/usuarios_sinteticos.jsonl`, `division.json` y `resumen_sinteticos.json`.
- Cada usuario lleva `es_sintetico: true`, un id `sint_NNNN` y ningún dato personal.
- `ml/data/` queda fuera de git (salvo `.gitkeep`).
- Las reglas de generación están en `docs/ml/datos-sinteticos.md` y en `ml/src/sinteticos.py`.
- Reemplaza los pasos 1 (crear usuarios en la base) y 6 (en lo que toca a usuarios) del skill
  `taxodino-modelo`, que se actualiza. La tabla `modelos` y `dinosaurios.embedding` sí se escriben, con
  permiso de la usuaria, porque son resultados del modelo, no personas.

## Consecuencias

- Positivas: ninguna cuenta sintética en la base; resultados reproducibles; sin costo de base.
- Negativas o riesgos: las métricas con estos datos miden cuánto recupera el modelo las reglas del
  generador, no su utilidad con personas; se dice así en cada reporte (ADR-0022).
- A partir de ahora: la columna `usuarios.es_sintetico` queda sin uso; cuando haya datos reales se
  leerán de la base, se reportarán por separado y nunca se mezclarán con los sintéticos.
