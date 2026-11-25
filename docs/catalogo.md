# Catálogo de dinosaurios

El catálogo se construye desde fuentes abiertas con un script reproducible
([ADR-0008](adr/0008-catalogo-inicial-desde-fuentes-abiertas.md)). Las fuentes externas se consultan
**solo** desde los scripts de carga, nunca desde la API.

## Proceso

```mermaid
flowchart LR
    PBDB["PBDB<br/>géneros bajo Dinosauria"] --> R["Reglas de limpieza"]
    R --> WP["Wikipedia ES<br/>¿tiene artículo?"]
    WP --> WD["Wikidata<br/>mismo taxón, es dinosaurio,<br/>medidas e imagen P18"]
    WD --> C["Commons<br/>autor y licencia"]
    WD --> RES["Wikipedia ES<br/>resumen"]
    PBDB --> OC["PBDB<br/>ocurrencias"]
    C & RES & OC --> CSV["data/clean/*.csv<br/>+ reporte_limpieza.md"]
    CSV --> SEED["scripts.seed<br/>→ PostgreSQL"]
```

1. **PBDB:** todos los géneros bajo Dinosauria, con su estado taxonómico, marcas de icnotaxón y de taxón de
   forma, clado, primera aparición y dieta.
2. **Reglas de limpieza**, en este orden: silesáuridos, icnogéneros, taxones de forma (huevos), nombres de
   dudosa validez, sinónimos, aves sin registro mesozoico, duplicados. Las aves primitivas se conservan.
3. **Wikipedia en español:** solo entran los géneros con artículo. El artículo se toma del sitelink
   `eswiki` del ítem de Wikidata del género (mismo nombre de taxón, dentro de Dinosauria y con el mismo
   id de PBDB); si el género no tiene artículo pero una sola de sus especies sí, se usa el de la especie.
   La búsqueda por título es solo el respaldo, y Wikidata confirma que el artículo sea del mismo taxón.
4. **Enriquecimiento:** altura, longitud, masa e imagen de Wikidata; autor y licencia de Commons (solo
   licencias libres); descripción de la API de resumen de Wikipedia; registros fósiles de PBDB; países de
   Wikidata.
5. **Curiosidades:** solo frases construidas con datos de PBDB (autoría del nombre, países de los hallazgos
   y formación con más registros), cada una con su fuente.

Los campos sin dato quedan vacíos. Cada valor guarda su fuente y licencia en `dinosaurios.fuentes`.

## Cliente HTTP

`data/scripts/cliente_http.py` envía el `User-Agent` de Taxodino (con correo de contacto real), espera al
menos 1 s entre peticiones al mismo servicio, respeta `Retry-After`, reintenta con espera exponencial ante
429 y 5xx, y guarda cada respuesta en `data/cache/` (fuera de git) para no repetir consultas.

## Archivos generados

| Archivo | Contenido |
|---|---|
| `data/clean/dinosaurios_limpio.csv` | Catálogo final con la columna `fuentes` (JSON) |
| `data/clean/imagenes.csv` | Imagen principal libre de cada dinosaurio, con autor y licencia |
| `data/clean/registros_fosiles.csv` | Ocurrencias de PBDB (país, coordenadas, formación, edad) |
| `data/clean/curiosidades.csv` | Curiosidades derivadas de datos reales, con fuente |
| `data/clean/periodos.csv`, `dietas.csv`, `paises.csv` | Catálogos |
| `data/clean/reporte_limpieza.md` | Conteos de lo eliminado y por qué, y completitud de cada campo |

## Siluetas

Si un dinosaurio no tiene imagen libre, la app muestra una silueta SVG original de su grupo
(`mobile/assets/siluetas/`), o una genérica si no tiene grupo. Grupos: terópodo, ave, sauropodomorfo,
ornitópodo, ceratopsio, paquicefalosaurio, estegosaurio, anquilosaurio y ornitisquio basal.

## Comandos

```powershell
# Construir el catálogo (desde la raíz; la primera vez tarda por el límite de velocidad)
backend\.venv\Scripts\python data\scripts\construir_catalogo.py

# Cargarlo en la base (desde backend/; usa DATABASE_URL_DIRECTA)
python -m scripts.seed
```

## Licencias de los datos

Las fuentes, licencias y la forma de atribuirlas están en [Atribución de los datos](atribucion.md)
(archivo `data/clean/ATRIBUCION.md`, que el script regenera en cada corrida). La app tendrá una pantalla
de **Créditos y fuentes** con esa información.

## Cómo se muestra en la app ([ADR-0010](adr/0010-presentacion-de-datos-incompletos-o-inferidos.md))

- La app muestra **los 1349 dinosaurios**. "Ficha completa" (descripción, imagen libre, grupo, periodo,
  dieta y al menos una medida) es solo un indicador visual, nunca un filtro.
- La dieta heredada de un clado se muestra como "Herbívoro **(inferida por su grupo)**".
- Si la primera aparición cruza dos épocas, el periodo se muestra como "Entre Cretácico Inferior y
  Cretácico Superior" (dato en `fuentes.periodo.entre`). Sin dato, el campo se oculta.
- Las medidas se muestran solo cuando existen. El cuestionario de gustos pregunta por **grupo**, no por
  tamaño ([ADR-0009](adr/0009-cuestionario-por-grupo-en-lugar-de-tamano.md)).

## Excepciones

Las reglas automáticas tienen excepciones documentadas en `data/scripts/excepciones.json`, cada una con su
motivo y evidencia en fuentes abiertas (por ejemplo, *Changchunsaurus*, que PBDB marca por error como taxón
de forma). Las que se aplicaron aparecen en el [reporte de limpieza](reporte-limpieza.md).
