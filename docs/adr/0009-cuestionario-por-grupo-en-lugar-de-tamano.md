# ADR-0009: Cuestionario por grupo en lugar de tamaño

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

El cuestionario de gustos (arranque en frío del recomendador, ADR-0004) preguntaba por dieta, periodo,
**tamaño** y región. El catálogo construido desde fuentes abiertas (ADR-0008) tiene longitud solo para el
23 % de los dinosaurios, peso para el 5 % y altura para el 2 %, y no se pueden inventar. En cambio, el
**grupo** (terópodo, saurópodo, ceratopsio…) está en el 99 % del catálogo y viene de la clasificación de
PBDB.

## Opciones consideradas

### Opción A: mantener "tamaño"
- **Pros:** es una pregunta intuitiva para el público ("grandes" o "pequeños").
- **Contras:** para el 77 % del catálogo no hay dato; la preferencia no podría compararse con la mayoría
  de los dinosaurios, y el modelo aprendería sobre todo de la ausencia del dato.

### Opción B: estimar el tamaño a partir del grupo
- **Pros:** daría un valor a todos.
- **Contras:** es inventar datos (va contra las reglas del proyecto) y añade sesgo.

### Opción C: reemplazar "tamaño" por "grupo"
- **Pros:** dato real casi completo; los grupos son reconocibles para el público y coinciden con las
  siluetas de la app; mejor señal para el arranque en frío.
- **Contras:** se pierde la pregunta de tamaño; el grupo está correlacionado con la dieta (los terópodos
  son casi todos carnívoros y los ornitisquios herbívoros), así que aporta menos información nueva.

## Decisión

El cuestionario pregunta por **dieta, periodo, grupo y región**. `preferencias_usuario.tipo` solo admite
esos cuatro valores (CHECK de la migración `0002`); para `grupo`, los valores son los de `dinosaurios.grupo`.
Las medidas (longitud, peso, altura) **se muestran en la ficha cuando existan**, pero no se preguntan ni son
entrada obligatoria del modelo. Reemplaza parcialmente los atributos del cuestionario descritos en
ADR-0004.

## Consecuencias

- Positivas: preferencias comparables con casi todo el catálogo; menos ruido en el modelo.
- Negativas o riesgos: correlación dieta-grupo; el modelo y las explicaciones deben tenerla en cuenta
  (ver `docs/ml`).
- A partir de ahora: la pantalla de cuestionario (v0.4.0) muestra los grupos con su silueta; la API
  (v0.3.0) valida tipo y valor de cada preferencia.
