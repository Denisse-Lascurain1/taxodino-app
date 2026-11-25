# Reporte de limpieza del catálogo

Generado el 2026-11-24 por `data/scripts/construir_catalogo.py` (ADR-0008).

## Resumen

| Paso | Géneros |
|---|---|
| Géneros de PBDB bajo Dinosauria (todos los estados) | 4230 |
| − No es dinosaurio (silesáurido dentro de Dinosauria en PBDB) | 13 |
| − Icnogénero (huellas u otras trazas) | 296 |
| − Taxón de forma (p. ej. oogénero: huevos) | 84 |
| − De dudosa validez (nomen dubium, nudum o vanum) | 214 |
| − Sinónimo o nombre reemplazado (cuenta el género válido) | 402 |
| − Ave sin registro mesozoico (no es un ave primitiva) | 1692 |
| − Duplicado por nombre científico | 1 |
| − Sin artículo en Wikipedia en español (ADR-0008) | 173 |
| − El artículo de Wikipedia no corresponde a este dinosaurio | 46 |
| **Catálogo final** | **1309** |

## Ejemplos de cada exclusión

- **No es dinosaurio (silesáurido dentro de Dinosauria en PBDB)** (13): *Amanasaurus*, *Asilisaurus*, *Diodorus*, *Eucoelophysis*, *Gamatavus*, *Kwanasaurus*, *Lewisuchus*, *Lutungutali*…
- **Icnogénero (huellas u otras trazas)** (296): *Abelichnus*, *Acheralichnus*, *Aetonychopus*, *Afrodelatorrichnus*, *Agialopous*, *Alaripeda*, *Amblonyx*, *Amblydactylus*…
- **Taxón de forma (p. ej. oogénero: huevos)** (84): *Ageroolithus*, *Arriagadoolithus*, *Boletuoolithus*, *Cairanoolithus*, *Changchunsaurus*, *Continuoolithus*, *Coralloidoolithus*, *Dendroolithus*…
- **De dudosa validez (nomen dubium, nudum o vanum)** (214): *Acanthopholis*, *Aepisaurus*, *Aetonyx*, *Agathaumas*, *Agrosaurus*, *Albisaurus*, *Alcodes*, *Algoasaurus*…
- **Sinónimo o nombre reemplazado (cuenta el género válido)** (402): *Aberratiodontus*, *Aegialitis*, *Aestrelata*, *Aethyopus*, *Ajaja*, *Ajancingenia*, *Aliwalia*, *Amphisaurus*…
- **Ave sin registro mesozoico (no es un ave primitiva)** (1692): *Aburria*, *Acanthis*, *Acanthisitta*, *Accipiter*, *Aceros*, *Acridotheres*, *Acrocephalus*, *Acryllium*…
- **Duplicado por nombre científico** (1): *Saurornithoides*
- **Sin artículo en Wikipedia en español (ADR-0008)** (173): *Abitusavis*, *Ahshislesaurus*, *Alcmonavis*, *Almas*, *Anatalavis*, *Ancistrodon*, *Antarcticavis*, *Anteavis*…
- **El artículo de Wikipedia no corresponde a este dinosaurio** (46): *Actiosaurus*, *Ampelognathus*, *Avalonianus*, *Balaur*, *Beg*, *Bolong*, *Caenagnathus*, *Cariocecus*…

### Grupos que no son dinosaurios

Pterosaurios, ictiosaurios, mosasaurios, placodontos, tortugas, arcosaurios basales, gorgonopsios, diadectomorfos, ammonites y dinosauriformes no aparecen: la lista parte del clado Dinosauria de PBDB, que no los incluye. Los silesáuridos sí están dentro de Dinosauria en PBDB y se eliminan explícitamente.

### Aves

Las aves son dinosaurios. Se conservan las **aves primitivas** (con primera aparición en el Mesozoico, antes de 66 Ma, p. ej. *Archaeopteryx* y *Confuciusornis*) y se excluyen las aves que solo se conocen del Cenozoico.

### Criterio de Wikipedia en español (ADR-0008)

Solo entran los géneros con artículo en Wikipedia en español. Se siguen las redirecciones (en géneros con una sola especie el artículo suele titularse con la especie) y se descartan las páginas de desambiguación. Wikidata confirma que el artículo corresponde a ese género (o a una especie suya, propiedad P225) y que el taxón desciende de Dinosauria (P171).

## Completitud del catálogo final

| Campo | Con dato | Fuente |
|---|---|---|
| grupo | 1299 (99 %) | PBDB (clado) |
| periodo | 1253 (96 %) | PBDB (primera aparición) |
| dieta | 1243 (95 %) | PBDB (`jdt`) |
| descripcion | 1309 (100 %) | Wikipedia ES (resumen) |
| descubridor y año | 1309 (100 %) | PBDB (autoría del nombre) |
| longitud_m | 269 (21 %) | Wikidata (P2043) |
| altura_m | 20 (2 %) | Wikidata (P2048) |
| peso_kg | 54 (4 %) | Wikidata (P2067) |
| imagen libre | 1052 (80 %) | Wikidata P18 + Commons |

Registros fósiles: 6369. Curiosidades: 3039. Imágenes descartadas por licencia no libre o sin autor: 16.

Los campos sin dato quedan **vacíos**; nunca se rellenan. Sin imagen libre, la app muestra la silueta SVG propia del grupo (o una genérica si no hay grupo).

## Grupos

| Grupo | Dinosaurios |
|---|---|
| teropodo | 432 |
| sauropodomorfo | 344 |
| ornitopodo | 171 |
| ave | 121 |
| ceratopsio | 82 |
| anquilosaurio | 67 |
| ornitisquio_basal | 44 |
| estegosaurio | 22 |
| paquicefalosaurio | 16 |
| (sin grupo) | 10 |

## Criterios de derivación

- **Periodo:** la época del ICS (según la escala de PBDB) que contiene por completo el intervalo de primera aparición del género. Si ese intervalo cruza un límite entre épocas, el periodo queda vacío. Los nombres se unifican como "Inferior", "Medio" y "Superior" ("Jurásico Temprano" → "Jurásico Inferior").
- **Dieta:** se traduce el campo `jdt` de PBDB: solo animales (carnivore, piscivore, insectivore) → Carnívoro; solo plantas (herbivore, granivore, frugivore, folivore) → Herbívoro; omnivore o una mezcla de ambos → Omnívoro. El valor original se guarda en `fuentes`.
- **Descubridor y año:** autoría y año de la descripción del género en PBDB (campo `att`).
- **Medidas:** valores normalizados a metros y kilogramos de Wikidata; si hay varios, el mayor.
- **Edad de un registro fósil:** punto medio del intervalo de edad de la ocurrencia en PBDB.
- **Curiosidades:** solo frases construidas con datos de PBDB (autoría, países de los hallazgos y formación con más registros), cada una con su fuente.

## Fuentes y licencias

- Paleobiology Database — CC BY 4.0
- Wikidata — CC0 1.0
- Wikipedia en español — CC BY-SA 4.0
- Wikimedia Commons — licencia de cada imagen (CC0, CC BY, CC BY-SA o dominio público)

## Códigos de país sin resolver

- `O2`: 1 registros (quedan sin país)
