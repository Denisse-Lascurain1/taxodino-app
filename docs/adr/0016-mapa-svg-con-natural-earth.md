# ADR-0016: Mapa SVG con Natural Earth

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

La app tiene una pantalla de mapa con el número de dinosaurios hallados en cada país. El proyecto solo usa
servicios gratuitos y sin clave, la app debe funcionar en **Expo Go** y en la v0.6.0 tendrá modo sin
conexión. Los países pequeños son difíciles de tocar en un mapa, y un lector de pantalla no puede recorrer
un dibujo.

## Opciones consideradas

### Opción A: `react-native-maps` con Google Maps
- **Pros:** mapa detallado y conocido.
- **Contras:** en Android exige una API key de Google con una cuenta de facturación; depende de internet.

### Opción B: MapLibre con teselas gratuitas (p. ej. OpenFreeMap)
- **Pros:** mapa detallado, sin clave.
- **Contras:** depende de un servicio externo y de su política de uso; requiere *development build* (no
  funciona en Expo Go); sin conexión no hay mapa.

### Opción C: SVG propio generado desde Natural Earth
- **Pros:** dominio público y sin clave; el archivo va dentro de la app (unos 70 KB); funciona en Expo Go
  y sin conexión; los colores siguen el tema de la app.
- **Contras:** menos detalle (escala 1:110m); sin calles ni relieve, que no se necesitan; hay que
  implementar el zoom.

## Decisión

Opción C, elegida por la usuaria:

- `data/scripts/generar_mapa.py` descarga Natural Earth **Admin 0 Countries 1:110m**, en una versión fija
  (v5.1.2) y con caché.
- Proyecta con **Equal Earth**, que conserva las áreas y se ve natural, y simplifica con Douglas-Peucker
  (tolerancia 0.6 unidades sobre un ancho de 1000).
- Escribe `mobile/assets/mapa/paises.json`: 177 países, cada uno con su código ISO, nombre en español y
  trazo SVG.
- El código ISO sale de `ISO_A2_EH`, porque Natural Earth pone `-99` en `ISO_A2` para Francia y Noruega.
  Los territorios sin código (Chipre del Norte, Somalilandia) se dibujan, pero no se pueden tocar.
- La app lo dibuja con `react-native-svg`:
  - zoom con dos dedos y arrastre con `react-native-gesture-handler` y `react-native-reanimated`, ambos
    incluidos en Expo Go;
  - los países se colorean según el número de dinosaurios de `GET /v1/catalogos/paises`;
  - tocar un país abre el catálogo filtrado.
- **Vista alternativa de lista de países**, ordenable por nombre o por número de dinosaurios, para lectores
  de pantalla y para países pequeños.
- La atribución ("Mapa: Natural Earth, dominio público") aparece en la pantalla del mapa y en Créditos.

## Consecuencias

- Positivas: sin claves ni costos; funciona en Expo Go y sin conexión; accesible gracias a la lista.
- Negativas o riesgos: los microestados no aparecen en 1:110m (se ven en la lista). Las fronteras son las
  de Natural Earth, con sus criterios para territorios en disputa; se indica en Créditos.
- A partir de ahora: para cambiar la escala o la versión de Natural Earth, se actualiza el script y se
  regenera el JSON; nunca se edita a mano.
