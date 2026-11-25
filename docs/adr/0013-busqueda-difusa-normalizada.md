# ADR-0013: Búsqueda difusa normalizada

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

Los nombres científicos son difíciles de escribir y el público los busca como suenan en español
("tiranosaurus", "velosiraptor", "braquiosaurio"). Con `pg_trgm` aplicado al nombre tal cual,
"tiranosaurus" daba 0.50 para *Tyrannosaurus*, igual que para *Ouranosaurus*, y no salía primero.

## Opciones consideradas

### Opción A: `pg_trgm` sobre una forma normalizada del nombre
- **Pros:** dentro de PostgreSQL, con índice; sin servicios externos; fácil de probar.
- **Contras:** reglas de normalización hechas a mano.

### Opción B: búsqueda de texto completo (`tsvector`)
- **Pros:** buena para textos largos.
- **Contras:** no tolera errores de ortografía dentro de una palabra.

### Opción C: motor externo (Meilisearch, Typesense)
- **Pros:** tolerancia a errores muy buena.
- **Contras:** otro servicio que desplegar y sincronizar; va contra el costo cero.

## Decisión

Opción A (migración `0004`):

- Extensión `unaccent` y función inmutable `normalizar_nombre(texto)`: quita acentos, pasa a minúsculas,
  convierte y→i y reduce las letras repetidas ("Tyrannosaurus" → "tiranosaurus").
- Índice GIN trigram sobre `normalizar_nombre(nombre)`.
- `GET /v1/dinosaurios/buscar?q=` (de 2 a 50 caracteres) devuelve hasta 20 resultados. La puntuación es
  el mayor de `similarity` y `word_similarity` sobre las formas normalizadas, más 0.3 si el nombre empieza
  por la consulta; el umbral es 0.3.
- La ruta `/buscar` se declara **antes** que `/{dinosaurio_id}` (hay una prueba de que "buscar" no se
  interpreta como id).

**Validación con el catálogo real (1349 dinosaurios):** el esperado sale **primero** en
tiranosaurus → *Tyrannosaurus*, velosiraptor → *Velociraptor*, triceratop → *Triceratops*,
estegosaurus → *Stegosaurus*, arqueopterix → *Archaeopteryx*, braquiosaurio → *Brachiosaurus*,
espinosaurio → *Spinosaurus*, iguanodonte → *Iguanodon*, alosaurio → *Allosaurus* y
diplodocus → *Diplodocus*.

La búsqueda por nombre castellanizado extraído de la descripción de Wikipedia, que se propuso como
opcional, **no hace falta por ahora**: la normalización ya resuelve esos casos.

## Consecuencias

- Positivas: tolera los errores más comunes sin servicios externos; probado con casos reales.
- Negativas o riesgos: solo busca por nombre de género. "rex" no encuentra *Tyrannosaurus* porque es el
  nombre de la especie. Si hace falta, se puede agregar una columna con los nombres de especie (de PBDB) y
  buscar también en ella.
- A partir de ahora: cada mejora de la búsqueda agrega su caso a `test_buscar_tolera_errores`.
