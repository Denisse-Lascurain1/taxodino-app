# ADR-0015: Recomendación «Según tus gustos»

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

La pantalla de Inicio tiene arriba una sección de recomendaciones, pero la red neuronal llega en la v0.5.0.
La v0.5.0 además necesita:

- una **línea base** contra la que comparar el modelo, además de "más populares";
- un **respaldo** para usuarios con pocos datos.

La app se puede usar sin cuenta. Los invitados guardan el cuestionario en el teléfono.

## Opciones consideradas

### Opción A: ocultar la sección hasta la v0.5.0
- **Pros:** sin trabajo extra.
- **Contras:** la pantalla principal queda pobre; el cuestionario no sirve para nada hasta la v0.5.0.

### Opción B: lista provisional dentro de la app
- **Pros:** rápida.
- **Contras:** la lógica quedaría en el teléfono y no serviría como línea base ni como respaldo en el
  servidor.

### Opción C: función reutilizable en el backend
- **Pros:** una sola implementación para la app (v0.4.0), la evaluación del modelo y el respaldo
  (v0.5.0); se puede probar y es determinista.
- **Contras:** dos rutas más que mantener.

## Decisión

Opción C: `recomendar_por_gustos(sesion, gustos, excluir_ids, limite)` en
`app/services/recomendaciones.py`.

- **Puntuación:** coincidencias ÷ preguntas respondidas, sobre grupo, dieta, periodo y región (continente
  o país de los hallazgos). Solo entran dinosaurios con al menos una coincidencia.
- **Desempate fijo:** ficha completa primero y luego el nombre. El mismo cuestionario da siempre la misma
  lista, condición para usarla como línea base.
- **Exclusiones:** favoritos, me gusta y no me interesa, **igual que `/recomendaciones` en la v0.5.0**, para
  que la comparación con la red neuronal sea justa.
- **Sin cuestionario:** dinosaurios con ficha completa, en un orden que cambia cada día (`md5` del id y la
  fecha). La respuesta lo indica con `basado_en: "fichas_completas"`.
- **Explicación** construida solo con lo que coincide: "Porque te gustan los terópodos carnívoros del
  Cretácico Superior."
- **Rutas:**
  - `GET /v1/recomendaciones/segun-gustos`: con sesión; usa los gustos guardados.
  - `POST /v1/recomendaciones/segun-gustos`: sin sesión; recibe el cuestionario del teléfono, lo valida
    contra los catálogos y no guarda nada.
- En la app la sección se llama **«Según tus gustos»**, para no confundirla con las recomendaciones del
  modelo.

## Consecuencias

- Positivas: la sección funciona desde la v0.4.0 y para invitados; en la v0.5.0 la misma función es la
  línea base (junto con "más populares") y el respaldo.
- Negativas o riesgos: como dieta y grupo están correlacionados (`docs/ml`), quien marque los dos verá
  muchas coincidencias dobles. No hay re-ranking de diversidad: eso es parte del modelo de la v0.5.0.
- A partir de ahora: cualquier cambio en la puntuación debe mantener el determinismo y actualizar
  `tests/test_recomendaciones.py`.
