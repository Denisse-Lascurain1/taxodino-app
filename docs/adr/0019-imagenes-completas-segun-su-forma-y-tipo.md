# ADR-0019: Imágenes completas según su forma y tipo

- **Estado:** Aceptado
- **Fecha:** 2026-11-29

## Contexto

Las 1168 imágenes libres del catálogo vienen de Wikimedia Commons y son muy distintas: ilustraciones
horizontales, diagramas de esqueletos muy panorámicos, fotos verticales de fósiles con etiquetas de museo,
SVG, archivos de 150 px. La app las recortaba (`cover`) en un recuadro fijo, así que muchas se veían
cortadas. Además se pedía una sola miniatura de 400 px (Commons servía 500), escasa a todo el ancho de un
celular, y el crédito decía «Foto:» aunque la mayoría son ilustraciones.

Restricciones: solo fuentes abiertas y sin costo, nada se descarga desde la app más que la miniatura, y
nunca se inventa un dato (tampoco el tipo de imagen).

## Opciones consideradas

### Opción A: recortar mejor (cover con punto focal)
- **Pros:** recuadros uniformes; no requiere datos nuevos.
- **Contras:** Commons no da un punto focal; un diagrama o un esqueleto recortado pierde lo importante.

### Opción B: mostrar siempre completa (contain) y elegir el alto con las medidas del original
- **Pros:** nunca se corta nada; las horizontales ocupan el ancho y las verticales se ven más altas en la
  ficha; las medidas vienen gratis en la misma consulta a Commons (`iiprop=size`).
- **Contras:** quedan franjas alrededor de algunas imágenes; hay que guardar ancho y alto.

### Opción C: analizar los píxeles para elegir el color de fondo de cada imagen
- **Pros:** las franjas tomarían el color del borde de la imagen.
- **Contras:** descargar y procesar 1168 imágenes (y una dependencia nueva, Pillow) para algo que un fondo
  blanco resuelve casi siempre: la mayoría tiene fondo blanco o transparente.

## Decisión

Opción B:

- La app muestra cada imagen con `contentFit="contain"`, centrada sobre **fondo blanco** (`fondoImagen`),
  en la lista, las tarjetas y la ficha. Las de fondo blanco se funden con él y no parecen un hueco.
- En la ficha el alto sale de la proporción: horizontales a todo el ancho (mínimo 180 pt); cuadradas y
  verticales más altas, hasta el 60 % de la pantalla (tope 520 pt).
- Commons solo sirve anchos estándar y redondea hacia arriba, así que se piden **600 px → 960 px**
  (`miniatura`, listas y tarjetas) y **1200 px → 1280 px** (`miniatura_grande`, ficha). Si el original es
  más chico, Commons da el original.
- Se guardan `ancho`, `alto` y `tipo` en `imagenes` (migración `0006`). El **tipo** (`fosil`,
  `ilustracion`, `diagrama`, `modelo`, `mapa`) se deduce solo de las categorías de Commons y, de respaldo,
  del nombre del archivo; si no lo dicen, queda vacío. El crédito es «*Tipo* · Imagen: autor, licencia,
  vía Wikimedia Commons».
- Una imagen que no sirve se marca en `data/scripts/excepciones.json` (clave `imagen`, con el nombre del
  archivo) y se usa la silueta. La «Galería de imágenes» (solo en desarrollo) y
  `data/clean/reporte_imagenes.md` ayudan a encontrarlas.

## Consecuencias

- Positivas: ninguna imagen se recorta ni se deforma; miniaturas nítidas sin descargar originales; el
  crédito dice qué se está viendo.
- Negativas o riesgos: las fotos con fondo oscuro quedan con franjas blancas; el tipo depende de cómo
  esté categorizada cada imagen en Commons (72 quedan sin tipo y no se etiquetan).
- A partir de ahora: las tarjetas pasan `imagen_tipo` y la ficha usa `ImagenFicha`; cualquier pantalla
  nueva con imágenes usa `ImagenDinosaurio` (nunca `cover`).
