# ADR-0003: Fuentes de datos gratuitas

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

La app es educativa: los datos deben ser reales, verificables y con atribución. La versión anterior usaba
fuentes de pago o con licencias poco claras (Freepik, Dinosaur Facts) e imágenes de relleno. El proyecto
no tiene presupuesto y las licencias deben permitir mostrar el contenido en la app.

## Opciones consideradas

### Opción A: fuentes abiertas sin clave (PBDB, Wikidata, Wikimedia Commons, Wikipedia ES)
- **Pros:** gratuitas y sin clave; licencias claras (CC0, CC BY, CC BY-SA); Commons da autor y licencia
  de cada imagen vía `extmetadata`; PBDB es la referencia científica de fósiles; Wikipedia ES da
  descripciones en español.
- **Contras:** cobertura desigual (algunos dinosaurios sin imagen o sin altura); hay que respetar límites
  de uso y la política de `User-Agent`; los datos requieren limpieza.

### Opción B: APIs comerciales o de pago (Freepik, Dinosaur Facts y similares)
- **Pros:** imágenes atractivas y uniformes; datos ya resumidos.
- **Contras:** costo; licencias restrictivas; datos sin fuente verificable; dependencia de un proveedor.

### Opción C: capturar los datos a mano
- **Pros:** control total del contenido.
- **Contras:** lento, propenso a errores y sin trazabilidad de la fuente.

## Decisión

Usar **solo PBDB, Wikidata (SPARQL), Wikimedia Commons y la API de resumen de Wikipedia en español**.
Están prohibidos Freepik, Dinosaur Facts y cualquier API de pago. Las consultas se hacen **solo desde
scripts de carga y actualización**, nunca durante el uso de la app, con un `User-Agent` que identifica a
Taxodino (con correo de contacto real), límite de velocidad, reintentos y caché local. Se guarda la
atribución de cada dato e imagen.

## Consecuencias

- Positivas: costo cero; datos trazables; la pantalla de créditos puede mostrar autor y licencia.
- Negativas o riesgos: habrá campos vacíos e imágenes faltantes; se mostrará una silueta propia por grupo
  en lugar de imágenes de relleno.
- A partir de ahora: las curiosidades solo se derivan de datos reales; nunca se inventa texto.
