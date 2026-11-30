# Atribución de los datos

Los datos de `data/clean/` vienen de fuentes abiertas. El **código** de Taxodino es MIT, pero estos datos conservan **su propia licencia**, y quien los reutilice debe dar el mismo crédito.

La app móvil tendrá una pantalla de **Créditos y fuentes** que muestra esta atribución, y en cada ficha el autor y la licencia de la imagen, y el enlace al artículo de Wikipedia de la descripción.

| Fuente | Qué se usa | Licencia | Cómo se atribuye |
|---|---|---|---|
| [Paleobiology Database](https://paleobiodb.org) (PBDB) | Lista de géneros, clasificación, periodo, dieta, autoría del nombre y 6445 registros fósiles | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) | Enlace a la ficha del taxón en `dinosaurios.fuentes` y en cada curiosidad |
| [Wikidata](https://www.wikidata.org) | Identificadores, medidas, imagen principal y países | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.es) | No exige atribución; se guarda el ítem de origen en `dinosaurios.fuentes` |
| [Wikipedia en español](https://es.wikipedia.org) | 1349 descripciones (resumen del artículo) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es) | Enlace al artículo en `fuente_descripcion`. Las descripciones son obra derivada y se comparten con la misma licencia |
| [Wikimedia Commons](https://commons.wikimedia.org) | 1168 imágenes | La de cada archivo (abajo) | Autor, licencia y página del archivo en `imagenes.csv` |
| [Natural Earth](https://www.naturalearthdata.com) | Contornos de los países del mapa de la app (Admin 0 Countries 1:110m, `mobile/assets/mapa/paises.json`) | Dominio público | Se cita en el mapa y en Créditos; las fronteras siguen los criterios de Natural Earth |

## Licencias de las imágenes

| Licencia | Imágenes |
|---|---|
| CC BY-SA 4.0 | 360 |
| CC BY-SA 3.0 | 219 |
| CC BY 4.0 | 201 |
| CC BY 3.0 | 110 |
| CC BY 2.5 | 74 |
| Public domain | 67 |
| CC BY 2.0 | 57 |
| CC0 | 37 |
| CC BY-SA 2.0 | 34 |
| CC BY-SA 2.5 | 5 |
| CC BY 2.5 ar | 2 |
| CC BY-SA 3.0 pl | 1 |
| CC BY-SA 2.5 it | 1 |

Solo se aceptan imágenes con licencia libre (CC0, CC BY, CC BY-SA o dominio público) y con autor identificado. Si un dinosaurio no tiene imagen libre, se muestra una silueta original de Taxodino (MIT); nunca imágenes de relleno de terceros.

## Formato de atribución en la app

- Imagen: «*Tipo* · Imagen: *Autor*, *Licencia*, vía Wikimedia Commons» con enlace a la página del archivo. El tipo («Fósil», «Ilustración», «Diagrama» o «Modelo») solo aparece si las categorías de Commons lo indican.
- Descripción: «Texto: Wikipedia en español, CC BY-SA 4.0» con enlace al artículo.
- Datos científicos: «Datos: Paleobiology Database (CC BY 4.0) y Wikidata (CC0)».
