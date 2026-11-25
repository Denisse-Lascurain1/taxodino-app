---
name: taxodino-datos
description: Úsala cuando haya que limpiar, corregir, ampliar o enriquecer el catálogo de dinosaurios de Taxodino (construido desde PBDB, ver ADR-0008) o consultar PBDB, Wikidata, Wikimedia Commons o Wikipedia en español desde los scripts de carga.
---

# Limpiar y enriquecer el catálogo

Las consultas a fuentes externas viven SOLO en `data/scripts/` y `backend/scripts/`; nunca en rutas de la API.

## Reglas de limpieza (de las DECISIONES del proyecto)

- Quitar duplicados por `nombre_cientifico` (normalizado: sin espacios extra, mayúscula inicial).
- Quitar los que no son dinosaurios: pterosaurios, ictiosaurios, mosasaurios, placodontos, tortugas,
  arcosaurios basales, gorgonopsios, diadectomorfos, ammonites, silesáuridos, dinosauriformes.
- Quitar icnogéneros (huellas) y registros "de dudosa validez" (*nomen dubium*).
- **Conservar las aves primitivas** (Archaeopteryx, Confuciusornis…): las aves son dinosaurios.
- Unificar periodos: "Temprano" → "Inferior", "Medio" → "Medio", "Tardío" → "Superior"
  (p. ej. "Jurásico Temprano" → "Jurásico Inferior").
- Altura e imágenes se completan desde Wikidata/Commons. Si no hay dato, el campo queda vacío.
- **Nunca inventar valores**, ni curiosidades, ni usar imágenes de relleno.

## Pasos

1. **Obtén la lista base** (ADR-0008): géneros de PBDB bajo Dinosauria
   (`taxa/list.json?base_name=Dinosauria&rank=genus&show=class,attr,app,ecospace`), o
   `data/raw/dinosaurios.csv` si algún día se recupera. Guarda los conteos iniciales.
2. **Aplica las reglas** una por una. Cada registro eliminado se anota con su motivo
   (para el reporte), en el orden en que se aplicó la regla.
3. **Clasifica con PBDB**: la clasificación (`show=class`) dice si un taxón está dentro de Dinosauria
   y a qué grupo pertenece (→ `dinosaurios.grupo`).
4. **Enriquece** cada dinosaurio:
   - **Wikidata (SPARQL):** QID, altura, descubridor, año, imagen P18. Endpoint
     `https://query.wikidata.org/sparql`.
   - **Wikimedia Commons:** de la imagen P18, `imageinfo` con `iiprop=url|extmetadata` para guardar
     URL, miniatura, autor (`Artist`), licencia (`LicenseShortName`) y URL de la fuente. Solo
     licencias libres (CC0, CC BY, CC BY-SA, dominio público).
   - **Wikipedia ES:** `https://es.wikipedia.org/api/rest_v1/page/summary/<título>` para la descripción;
     guarda la fuente (URL del artículo y licencia CC BY-SA).
   - **PBDB:** `occs/list.json` con `base_name`, `show=coords,loc,time` para registros fósiles
     (país, coordenadas, formación, edad).
5. **Cliente HTTP compartido** (`data/scripts/cliente_http.py`) con:
   - `User-Agent` tomado de `USER_AGENT` del `.env` (debe incluir un correo real).
   - Límite de velocidad (≥ 1 s entre peticiones a cada servicio; respeta `Retry-After`).
   - Reintentos con espera exponencial ante 429/5xx (máx. 5).
   - Caché local en `data/cache/<servicio>/<hash>.json`: no repetir consultas ya hechas.
6. **Curiosidades:** solo las que se derivan de datos reales (p. ej. "Se han encontrado fósiles en
   3 países", "Fue descrito en 1824 por William Buckland"), cada una con su `fuente`.
7. **Genera salidas:**
   - `data/clean/dinosaurios_limpio.csv` (UTF-8, columnas del esquema `dinosaurios`).
   - `data/clean/reporte_limpieza.md` con: total inicial, eliminados por cada regla (con ejemplos),
     total final, cuántos tienen imagen, altura y descripción, y lista de campos vacíos.
8. **Pruebas** (`pytest`) de las funciones de limpieza con casos pequeños (incluye un ave primitiva que
   debe conservarse y un pterosaurio que debe eliminarse).
9. Agrega la entrada en `CHANGELOG.md` ("Sin publicar").

## Lista de verificación final

- [ ] Ningún valor inventado; campos sin dato quedan vacíos.
- [ ] Aves primitivas conservadas; no dinosaurios, icnogéneros y dudosos eliminados.
- [ ] Periodos unificados.
- [ ] Cada dato e imagen externa tiene atribución (autor, licencia, URL fuente).
- [ ] User-Agent, límite de velocidad, reintentos y caché en `data/cache/` funcionando.
- [ ] `dinosaurios_limpio.csv` y `reporte_limpieza.md` generados.
- [ ] Nada de `data/cache/` ni datos personales en git.
- [ ] Entrada en el CHANGELOG.
