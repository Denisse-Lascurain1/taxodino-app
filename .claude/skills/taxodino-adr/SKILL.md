---
name: taxodino-adr
description: Úsala cuando se tome o cambie una decisión técnica en Taxodino (elegir una librería, un servicio, un patrón, una estructura de datos, reemplazar una decisión anterior) para registrarla como ADR numerado en docs/adr/.
---

# Crear un ADR (Architecture Decision Record)

## Pasos

1. **Número siguiente.** Lista `docs/adr/` y toma el número más alto `NNNN` + 1, con 4 dígitos (`0006`).
2. **Nombre del archivo:** `docs/adr/NNNN-titulo-en-kebab-case.md` (español, sin acentos ni ñ en el nombre).
3. **Escribe el ADR con esta plantilla** (todo en español):

   ```markdown
   # ADR-NNNN: Título de la decisión

   - **Estado:** Propuesto | Aceptado | Reemplazado por ADR-MMMM | Obsoleto
   - **Fecha:** AAAA-MM-DD

   ## Contexto

   Qué problema hay, qué restricciones existen (costo cero, Android primero, plazos, etc.).

   ## Opciones consideradas

   ### Opción A: nombre
   - **Pros:** …
   - **Contras:** …

   ### Opción B: nombre
   - **Pros:** …
   - **Contras:** …

   ## Decisión

   Qué se eligió y por qué, en pocas líneas.

   ## Consecuencias

   - Positivas: …
   - Negativas o riesgos: …
   - Qué hay que hacer a partir de ahora.
   ```

   Incluye al menos dos opciones reales con pros y contras honestos.
4. **Si reemplaza a otro ADR**, cambia el estado del anterior a `Reemplazado por ADR-NNNN` (no lo borres).
5. **Índice:** agrega una fila a la tabla de `docs/adr/index.md` (número, título enlazado, estado, fecha).
6. **Navegación:** agrega la página al `nav` de `mkdocs.yml` (en la raíz) dentro de "Decisiones (ADR)",
   en orden numérico.
7. **Verifica** con `mkdocs build --strict` desde la raíz.
8. Si el ADR cambia una regla del proyecto, actualiza `CLAUDE.md` y agrega una entrada en `CHANGELOG.md`.

## Lista de verificación final

- [ ] Número consecutivo y nombre `NNNN-titulo.md`.
- [ ] Secciones Estado, Fecha, Contexto, Opciones consideradas (con pros y contras), Decisión, Consecuencias.
- [ ] Fila en `docs/adr/index.md`.
- [ ] Entrada en el `nav` de `mkdocs.yml`.
- [ ] `mkdocs build --strict` sin errores.
