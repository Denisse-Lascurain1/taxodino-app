# ADR-0008: Catálogo inicial desde fuentes abiertas

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

El plan suponía partir de `data/raw/dinosaurios.csv`, exportado de la versión web anterior, y de sus
imágenes en `img_legacy/`. Ninguno de los dos está disponible. El catálogo debe seguir las mismas reglas de
limpieza: solo dinosaurios, con las aves primitivas; sin icnogéneros ni taxones dudosos; periodos
unificados y nada inventado. Además, las siluetas de respaldo necesitan saber el grupo de cada dinosaurio, y
el proyecto pide guardar la atribución de **cada** dato, no solo de la descripción y las imágenes.

## Opciones consideradas

### Opción A: construir el catálogo desde PBDB, con Wikidata, Commons y Wikipedia ES
- **Pros:** PBDB tiene la clasificación científica (permite filtrar Dinosauria, marcar icnotaxones y
  taxones dudosos, y deducir el grupo); los datos son trazables y tienen licencia clara; el proceso es
  repetible con un script.
- **Contras:** PBDB lista miles de géneros, muchos poco conocidos y sin imagen ni descripción en español;
  hay que acotar el catálogo y aceptar campos vacíos; PBDB no trae longitud ni peso, y Wikidata los tiene
  solo para algunos.

### Opción B: esperar a recuperar el CSV heredado
- **Pros:** respeta el plan original.
- **Contras:** bloquea la v0.2.0 sin fecha; el CSV traía datos sin fuente.

### Opción C: capturar a mano una lista corta
- **Pros:** control del contenido.
- **Contras:** sin trazabilidad y propenso a errores; va contra la regla de no inventar datos.

## Decisión

El catálogo se construye **desde fuentes abiertas** con scripts reproducibles en `data/scripts/`:

1. **PBDB** (`taxa/list` bajo Dinosauria, solo rango de género válido): nombre científico, `pbdb_id`,
   clasificación (→ `grupo`), dieta (`diet`), intervalo temprano y tardío (→ `periodo`), y ocurrencias (→
   `registros_fosiles`). Se descartan los icnotaxones y los nombres dudosos o inválidos.
2. **Wikidata** (por el nombre del taxón, P225): `wikidata_id`, altura, longitud, masa, descubridor o autor
   del taxón, año e imagen P18.
3. **Wikimedia Commons:** autor y licencia de la imagen; solo licencias libres.
4. **Wikipedia en español:** resumen como `descripcion`, con su fuente.

Para que el catálogo sea útil en la app, se **incluyen solo los géneros que tienen artículo en Wikipedia en
español** (criterio confirmado por la usuaria). El criterio es objetivo y se reporta en
`reporte_limpieza.md`.

**Cómo se encuentra el artículo** (actualizado el 2026-11-25): se toma el sitelink `eswiki` del ítem de
Wikidata del género: el ítem con ese nombre de taxón (P225), que desciende de Dinosauria (P171) y, si lo
tiene, con el mismo identificador de PBDB (P842). Si el género no tiene artículo pero una sola de sus
especies sí, se usa el de esa especie. Los títulos se normalizan siguiendo las redirecciones. La búsqueda
por título es solo el respaldo y siempre se verifica en Wikidata. Si dos géneros llegan al mismo artículo,
se lo queda el que llega sin redirección (Wikipedia trata al otro como sinónimo). Esto evita los títulos
ambiguos (por ejemplo, «Balaur» es también un dragón del folclore).

**Excepciones:** los errores puntuales de las fuentes se corrigen solo con excepciones documentadas en
`data/scripts/excepciones.json`, cada una con su motivo y evidencia; el reporte lista las que se aplicaron. Se agregan tres columnas a
`dinosaurios`: `grupo` (valores fijos, derivado de PBDB), `pbdb_id` y `fuentes` (JSONB con la atribución
por campo). El `.gitignore` conserva la excepción de `dinosaurios.csv` por si se recupera el archivo.

## Consecuencias

- Positivas: catálogo trazable, reproducible y sin datos inventados; las siluetas tienen el grupo.
- Negativas o riesgos: muchos campos quedarán vacíos (sobre todo altura y peso); la primera descarga es
  lenta por los límites de velocidad, pero la caché en `data/cache/` la hace repetible.
- A partir de ahora: la skill `taxodino-datos` parte de PBDB en lugar del CSV; cada campo nuevo que se
  llene debe registrar su fuente en `fuentes`.
