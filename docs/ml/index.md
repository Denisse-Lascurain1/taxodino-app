# Recomendador

Modelo de **dos torres** en PyTorch (ver [ADR-0004](../adr/0004-recomendador-de-dos-torres.md)).
Se implementa en la v0.5.0.

## Señales y pesos

| Interacción    | Peso |
|----------------|------|
| vista          | 1    |
| búsqueda       | 2    |
| me gusta       | 4    |
| favorito       | 5    |
| no me interesa | -3 (negativo explícito) |

## Entradas del modelo

| Torre | Entradas | Cobertura en el catálogo |
|---|---|---|
| Usuario | Cuestionario: dieta, periodo, **grupo** y región ([ADR-0009](../adr/0009-cuestionario-por-grupo-en-lugar-de-tamano.md)) + historial de interacciones | — |
| Dinosaurio | Grupo | 99 % |
| Dinosaurio | Periodo (época única, o las dos épocas de `fuentes.periodo.entre`) | 96 % + 3 % |
| Dinosaurio | Dieta y su nivel (confirmada / inferida por clado) | 95 % (94 % inferida) |
| Dinosaurio | Región (continentes y países de los registros fósiles) | según PBDB |

Las medidas (longitud 23 %, peso 5 %, altura 2 %) **no** son entrada obligatoria. Si se prueban como
entrada opcional, deben ir con un indicador de "dato faltante", nunca con un valor estimado.

### Dieta y grupo están correlacionados

En PBDB, el 94 % de las dietas se hereda de un clado superior (`fuentes.dieta.registrada_en`), así que la
dieta depende casi por completo del grupo. En el catálogo de la v0.2.0:

| Grupo | Dieta |
|---|---|
| Ornitópodo, ceratopsio, anquilosaurio, estegosaurio, paquicefalosaurio, ornitisquio basal | 100 % Herbívoro |
| Sauropodomorfo | 83 % Herbívoro, 16 % sin dato |
| Ave | 97 % Carnívoro, 2 % Herbívoro |
| Terópodo (no ave) | 74 % Carnívoro, 22 % Omnívoro, 3 % Herbívoro |

Solo dentro de los terópodos la dieta añade algo de información al grupo. Consecuencias para la v0.5.0:

- Las dos variables aportan menos información de la que parece; hay que medir el aporte de cada una
  (ablación: entrenar sin dieta, sin grupo y con ambas).
- Los usuarios sintéticos no deben combinar gustos que no existen en el catálogo (p. ej. "ceratopsios
  carnívoros"), o el modelo aprendería ruido.
- Las explicaciones no deben repetir la misma razón dos veces ("porque te gustan los terópodos" y
  "porque te gustan los carnívoros"): se elige la más específica, el grupo.
- El re-ranking de diversidad debe mezclar **grupos** además de periodos y dietas; mezclar solo dietas no
  basta, porque casi equivale a mezclar grupos.

## Funcionamiento previsto

1. **Arranque en frío:** el cuestionario de gustos (dieta, periodo, grupo, región) alimenta la torre de
   usuario cuando todavía no hay historial.
2. **Embeddings:** la torre de dinosaurio genera un `embedding` por dinosaurio que se guarda en pgvector.
3. **`/recomendaciones`:** busca los vecinos más cercanos al vector del usuario, excluye los que ya marcó
   como me gusta, favorito o no me interesa, aplica un re-ranking de diversidad (grupos, periodos y
   dietas, no solo famosos) y devuelve los 10 primeros con su puntuación y una explicación breve.
4. **Actualización:** la lista se recalcula con cada "me gusta" o "no me interesa"; el modelo se reentrena
   cada semana y solo se activa si mejora al anterior.

## Evaluación

Precision@K y Recall@K (K=10) y diversidad de la lista, contra la línea base de "más populares".
Las métricas de usuarios sintéticos y reales se reportan por separado. Los resultados de cada versión del
modelo se publican en `docs/ml/resultados-vN.md`.
