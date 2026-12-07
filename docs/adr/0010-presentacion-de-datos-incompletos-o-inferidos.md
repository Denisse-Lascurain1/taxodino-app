# ADR-0010: Presentación de datos incompletos o inferidos

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

El catálogo tiene 1349 dinosaurios y ninguno tiene datos inventados, pero la cobertura es desigual: el 79 %
tiene la ficha básica completa y el 21 % además alguna medida. El 94 % de las dietas no se registró en el
propio género sino que PBDB la hereda de un clado superior, y 43 dinosaurios no tienen una época única
porque su primera aparición cruza el límite entre dos épocas. Hay que decidir qué ve el público en esos
casos.

## Opciones consideradas

### Opción A: mostrar solo los dinosaurios con ficha completa
- **Pros:** fichas uniformes.
- **Contras:** la app quedaría con 280 dinosaurios y excluiría a muchos conocidos solo porque Wikidata no
  tiene sus medidas.

### Opción B: mostrar todo y ocultar lo que falte, sin avisar
- **Pros:** sencillo.
- **Contras:** presenta una dieta heredada como si fuera un dato del género y oculta información real
  sobre el periodo.

### Opción C: mostrar todo e indicar el origen y la calidad del dato
- **Pros:** catálogo completo y honesto; se ve qué es dato del género y qué se deduce de su grupo.
- **Contras:** algo más de texto en la interfaz.

## Decisión

1. La app muestra **los 1349 dinosaurios**. "Ficha completa" es solo un **indicador visual**, nunca un
   filtro ni un criterio de orden oculto.
2. La dieta heredada se muestra como **"Herbívoro (inferida por su grupo)"**, según
   `fuentes.dieta.nivel`.
3. Si no hay época única pero sí extremos en `fuentes.periodo.entre`, el periodo se muestra como
   **"Entre <época 1> y <época 2>"**; si no hay dato, el campo se oculta.
4. Las medidas se muestran solo cuando existen.

Las reglas viven en `backend/app/services/presentacion.py` (`texto_periodo`, `texto_dieta`,
`ficha_completa`) para que la API entregue el texto listo y la app no las repita.

## Consecuencias

- Positivas: catálogo completo sin inventar nada; transparencia sobre el origen de los datos.
- Negativas o riesgos: la etiqueta "inferida" aparecerá en casi todas las fichas; hay que cuidar que no
  sature la pantalla de detalle (v0.4.0).
- A partir de ahora: cualquier dato derivado o heredado que se muestre debe indicar su origen.

## Actualización (2026-12-01)

La **dieta** ya no se oculta cuando falta: la ficha muestra «Dieta: Sin datos confiables» y una nota breve
(campo `dieta_nota` de la API). Para los sauropodomorfos tempranos la nota explica que se discute si eran
herbívoros u omnívoros. La dieta sigue vacía en la base: no se infiere por el grupo ni se toma de fuentes
sin referencia. Si PBDB precisa que un carnívoro es insectívoro o piscívoro, se muestra
«Carnívoro (insectívoro)»; la categoría sigue siendo «Carnívoro». Las demás reglas no cambian.
