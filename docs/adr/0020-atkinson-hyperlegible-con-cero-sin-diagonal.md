# ADR-0020: Atkinson Hyperlegible con cero sin diagonal

- **Estado:** Aceptado
- **Fecha:** 2026-11-29

## Contexto

El tema usa Atkinson Hyperlegible para el texto. Esa fuente dibuja el cero con una diagonal («Ø») para
distinguirlo de la O; en la app se veía raro en años y licencias («2010», «CC0»). La usuaria pidió
quitarlo desde el tema.

Revisando la fuente (con fontTools): solo tiene los glifos `zero` y `zero.tf` (cifras tabulares, que es
un compuesto del mismo cero), ambos con diagonal, y ninguna función OpenType (`zero`, `ss01`…) que lo
cambie. Atkinson Hyperlegible Next tampoco tiene un cero sin diagonal. Por eso no se puede desactivar con
`fontVariant`.

## Opciones consideradas

### Opción A: cambiar la fuente del cuerpo
- **Pros:** sin archivos propios.
- **Contras:** se pierde la tipografía aprobada, elegida por su legibilidad (lo que distingue I, l y 1).

### Opción B: copia derivada de Atkinson Hyperlegible con el cero redibujado
- **Pros:** se conserva todo lo demás de la fuente; la licencia SIL OFL 1.1 permite modificarla y la
  fuente no declara un nombre reservado; el cambio es reproducible con un script.
- **Contras:** tres archivos de fuente propios en el repositorio; si se actualiza el paquete original hay
  que volver a generarlos.

## Decisión

Opción B. `scripts/fuentes/quitar_cero_tachado.py` toma las fuentes de
`@expo-google-fonts/atkinson-hyperlegible`, conserva el contorno exterior del cero y reemplaza los dos
huecos que deja la diagonal por el hueco de la «O» de la misma fuente, escalado al interior del cero (así
conserva el grosor del trazo y, en la cursiva, la inclinación; sigue siendo más angosto que la O). La
familia se renombra «Atkinson Hyperlegible Taxodino» y se guarda en `mobile/assets/fuentes/` con su
licencia. El tema usa `AtkinsonTaxodino_400Regular`, `_400Regular_Italic` y `_700Bold`.

## Consecuencias

- Positivas: «2010», «CC0» y «127.0.0.1» se leen con un cero normal en toda la app.
- Negativas o riesgos: el cero y la O mayúscula se parecen más (el cero es más angosto); el glifo nuevo no
  tiene instrucciones de hinting propias.
- A partir de ahora: para regenerar las fuentes, `py -3.12 -m pip install fonttools` y
  `py -3.12 scripts/fuentes/quitar_cero_tachado.py`. Nunca cargar en la app las fuentes originales de
  Atkinson.
