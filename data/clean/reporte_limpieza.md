# Reporte de limpieza del catálogo

Generado el 2026-12-01 por `data/scripts/construir_catalogo.py` (ADR-0008).

## Resumen

| Paso | Géneros |
|---|---|
| Géneros de PBDB bajo Dinosauria (todos los estados) | 4230 |
| − No es dinosaurio (silesáurido dentro de Dinosauria en PBDB) | 13 |
| − Icnogénero (huellas u otras trazas) | 296 |
| − Taxón de forma (p. ej. oogénero: huevos) | 83 |
| − De dudosa validez (nomen dubium, nudum o vanum) | 214 |
| − Sinónimo o nombre reemplazado (cuenta el género válido) | 402 |
| − Ave sin registro mesozoico (no es un ave primitiva) | 1692 |
| − Duplicado por nombre científico | 1 |
| − Sin artículo en Wikipedia en español (ADR-0008) | 152 |
| − El artículo de Wikipedia no corresponde a este dinosaurio | 26 |
| − Su título en Wikipedia redirige al artículo de otro género (Wikipedia lo trata como sinónimo) | 2 |
| **Catálogo final** | **1349** |

## Cobertura

| Campo | Con dato | Fuente |
|---|---|---|
| Total de dinosaurios | 1349 | |
| Descripción en español | 1349 (100 %) | Wikipedia ES (resumen) |
| Imagen libre | 1167 (87 %) | Wikidata P18 + Commons |
| Clado (grupo) | 1338 (99 %) | PBDB |
| Periodo | 1290 (96 %) | PBDB (primera aparición) |
| — sin época única: se muestra «Entre … y …» | 43 (3 %) | PBDB (`fuentes.periodo.entre`) |
| — sin dato de periodo | 16 (1 %) | |
| Dieta (total) | 1280 (95 %) | PBDB (`jdt`) |
| — dieta confirmada en el género | 13 (1 %) | PBDB (`jdtb` = género) |
| — dieta inferida por clado | 1267 (94 %) | PBDB (`jdtb` = clado superior) |
| Descubridor y año | 1349 (100 %) | PBDB (autoría) |
| Especies válidas (para buscar) | 1333 (99 %) | PBDB (especies aceptadas) |
| Especie tipo | 1281 (95 %) | PBDB, Wikidata P427 o única especie válida |
| Longitud | 314 (23 %) | Wikidata (P2043) |
| Peso | 65 (5 %) | Wikidata (P2067) |
| Altura | 23 (2 %) | Wikidata (P2048) |
| **Ficha básica completa** | **1063 (79 %)** | |
| **Ficha completa** | **279 (21 %)** | |

- **Ficha básica completa:** descripción en español, imagen libre, clado, periodo y dieta.
- **Ficha completa:** lo anterior y al menos una medida (longitud, peso o altura).

Registros fósiles: 6445. Curiosidades: 3131. Imágenes descartadas por licencia no libre o sin autor: 19.

Los campos sin dato quedan **vacíos**; nunca se rellenan. Sin imagen libre, la app muestra la silueta SVG propia del grupo (o una genérica si no hay grupo).

## Cómo se obtuvo el artículo de Wikipedia

| Método | Dinosaurios |
|---|---|
| Sitelink eswiki del ítem del género en Wikidata | 1107 |
| Sitelink eswiki de la única especie con artículo | 232 |
| Búsqueda por título (respaldo) | 9 |
| Excepción documentada | 1 |

### Cambios respecto a la corrida anterior (solo búsqueda por título)

- **Recuperados (antes excluidos):** 0
- **Ya no entran:** 0
- **Cambian de artículo:** 0

## Excepciones documentadas aplicadas

- *Changchunsaurus*: se conserva pese a «Taxón de forma (p. ej. oogénero: huevos)»
- *Balaur*: artículo «Balaur bondoc»
- *Supersaurus*: imagen «James A. Jensen.jpg» reemplazada por la silueta (Es una foto del paleontólogo James A. Jensen, que lo describió, no del dinosaurio. Revisada por la usuaria el 2026-12-01.)

Las excepciones, con su motivo y evidencia, están en `data/scripts/excepciones.json`.

## Ejemplos de cada exclusión

- **No es dinosaurio (silesáurido dentro de Dinosauria en PBDB)** (13): *Amanasaurus*, *Asilisaurus*, *Diodorus*, *Eucoelophysis*, *Gamatavus*, *Kwanasaurus*, *Lewisuchus*, *Lutungutali*…
- **Icnogénero (huellas u otras trazas)** (296): *Abelichnus*, *Acheralichnus*, *Aetonychopus*, *Afrodelatorrichnus*, *Agialopous*, *Alaripeda*, *Amblonyx*, *Amblydactylus*…
- **Taxón de forma (p. ej. oogénero: huevos)** (83): *Ageroolithus*, *Arriagadoolithus*, *Boletuoolithus*, *Cairanoolithus*, *Continuoolithus*, *Coralloidoolithus*, *Dendroolithus*, *Dictyoolithus*…
- **De dudosa validez (nomen dubium, nudum o vanum)** (214): *Acanthopholis*, *Aepisaurus*, *Aetonyx*, *Agathaumas*, *Agrosaurus*, *Albisaurus*, *Alcodes*, *Algoasaurus*…
- **Sinónimo o nombre reemplazado (cuenta el género válido)** (402): *Aberratiodontus*, *Aegialitis*, *Aestrelata*, *Aethyopus*, *Ajaja*, *Ajancingenia*, *Aliwalia*, *Amphisaurus*…
- **Ave sin registro mesozoico (no es un ave primitiva)** (1692): *Aburria*, *Acanthis*, *Acanthisitta*, *Accipiter*, *Aceros*, *Acridotheres*, *Acrocephalus*, *Acryllium*…
- **Duplicado por nombre científico** (1): *Saurornithoides*
- **Sin artículo en Wikipedia en español (ADR-0008)** (152): *Abitusavis*, *Ahshislesaurus*, *Alcmonavis*, *Anatalavis*, *Ancistrodon*, *Antarcticavis*, *Apatornis*, *Apsaravis*…
- **El artículo de Wikipedia no corresponde a este dinosaurio** (26): *Actiosaurus*, *Ampelognathus*, *Avalonianus*, *Caenagnathus*, *Cariocecus*, *Fenestrosaurus*, *Galvesaurus*, *Gspsaurus*…
- **Su título en Wikipedia redirige al artículo de otro género (Wikipedia lo trata como sinónimo)** (2): *Eucentrosaurus*, *Hoplosaurus*

### Grupos que no son dinosaurios

Pterosaurios, ictiosaurios, mosasaurios, placodontos, tortugas, arcosaurios basales, gorgonopsios, diadectomorfos, ammonites y dinosauriformes no aparecen: la lista parte del clado Dinosauria de PBDB, que no los incluye. Los silesáuridos sí están dentro de Dinosauria en PBDB y se eliminan explícitamente.

### Aves

Las aves son dinosaurios. Se conservan las **aves primitivas** (con primera aparición en el Mesozoico, antes de 66 Ma, p. ej. *Archaeopteryx* y *Confuciusornis*) y se excluyen las aves que solo se conocen del Cenozoico.

### Criterio de Wikipedia en español (ADR-0008)

Solo entran los géneros con artículo en Wikipedia en español. El artículo se obtiene del sitelink `eswiki` del ítem de Wikidata del género: el ítem con ese nombre de taxón (P225) que desciende de Dinosauria (P171) y, si lo tiene, con el mismo identificador de PBDB (P842). Si el género no tiene artículo propio pero una sola de sus especies sí, se usa el de la especie. Solo si nada de eso funciona se busca por título (siguiendo redirecciones y descartando desambiguaciones), y Wikidata confirma que el artículo encontrado es del mismo taxón y de un dinosaurio.

## Grupos

| Grupo | Dinosaurios |
|---|---|
| teropodo | 454 |
| sauropodomorfo | 349 |
| ornitopodo | 175 |
| ave | 122 |
| ceratopsio | 85 |
| anquilosaurio | 69 |
| ornitisquio_basal | 46 |
| estegosaurio | 22 |
| paquicefalosaurio | 16 |
| (sin grupo) | 11 |

## Criterios de derivación

- **Periodo:** la época del ICS (según la escala de PBDB) que contiene por completo el intervalo de primera aparición del género. Si ese intervalo cruza un límite entre épocas, el periodo queda vacío. Los nombres se unifican como "Inferior", "Medio" y "Superior" ("Jurásico Temprano" → "Jurásico Inferior").
- **Dieta:** se traduce el campo `jdt` de PBDB: solo animales (carnivore, piscivore, insectivore) → Carnívoro; solo plantas (herbivore, granivore, frugivore, folivore) → Herbívoro; omnivore o una mezcla de ambos → Omnívoro. Es **confirmada** si PBDB la registró en el propio género e **inferida por clado** si la hereda de un grupo superior (campo `jdtb`). El valor original, el taxón donde se registró y el nivel se guardan en `fuentes`.
- **Descubridor y año:** autoría y año de la descripción del género en PBDB (campo `att`).
- **Medidas e imagen:** del ítem de Wikidata del género; si no las tiene y el artículo es de una especie, del ítem de esa especie. Valores normalizados a metros y kilogramos; si hay varios, el mayor.
- **Edad de un registro fósil:** punto medio del intervalo de edad de la ocurrencia en PBDB.
- **Curiosidades:** solo frases construidas con datos de PBDB (autoría, países de los hallazgos y formación con más registros), cada una con su fuente.

## Fuentes y licencias

Ver `ATRIBUCION.md` en esta misma carpeta.

## Códigos de país sin resolver

- `O2`: 1 registros (quedan sin país)
