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

### Actualización 2026-11-25: búsqueda por especie (migración `0005`)

"rex" no encontraba a *Tyrannosaurus*, porque es el nombre de la especie y no del género. Se intentó usar
solo la **especie tipo**, pero las fuentes no la tienen completa:

| Fuente | Géneros |
|---|---|
| PBDB (`type_taxon`, solo si es del mismo género) | 601 |
| Wikidata, tipo nomenclatural (P427) | 73 más |
| Única especie válida del género en PBDB | 605 más |
| **Total con especie tipo** | **1281 de 1349** |

Los 59 restantes tienen varias especies válidas y ninguna fuente marca cuál es la tipo. Entre ellos están
*Tyrannosaurus* (PBDB tiene *T. rex* y *T. mcraeensis* sin marcar la tipo), *Velociraptor*, *Stegosaurus*,
*Iguanodon* y *Archaeopteryx*. Por decisión de la usuaria:

- `dinosaurios.especie_tipo` guarda la especie tipo **solo si una fuente la da**, con la fuente y el método
  en `fuentes.especie_tipo`. No se deduce cuando hay varias especies.
- `dinosaurios.especies` guarda **todas las especies válidas** del género según PBDB (1333 de 1349).
- `dinosaurios.texto_busqueda` (lo llena el seed) une las especies completas y abreviadas
  ("Tyrannosaurus rex, T. rex"), con su propio índice trigram sobre `normalizar_nombre(texto_busqueda)`.
- La puntuación suma la `word_similarity` contra ese texto, multiplicada por 0.95 para que una coincidencia
  por nombre de género pese un poco más.

Con el catálogo real, *Tyrannosaurus* sale primero con "rex", "t rex", "T. rex", "tyrannosaurus rex" y
"tiranosaurio rex"; *Raptorex* y *Rhinorex* quedan detrás. Un epíteto compartido por muchas especies
("mongoliensis") devuelve todos esos géneros con la misma puntuación.

## Consecuencias

- Positivas: tolera los errores más comunes y busca por género y por especie sin servicios externos;
  probado con casos reales.
- Negativas o riesgos: un epíteto común da varios resultados empatados (se ordenan por nombre). La especie
  tipo queda vacía en 68 géneros.
- A partir de ahora: cada mejora de la búsqueda agrega su caso a `test_buscar_tolera_errores` o
  `test_buscar_por_especie`.
