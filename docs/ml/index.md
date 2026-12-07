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

### «Dieta desconocida» es un valor válido

69 dinosaurios (5 %) no tienen dieta: 58 sauropodomorfos tempranos (*Aardonyx*, *Massospondylus*…) y 11
saurisquios basales sin grupo (*Herrerasaurus*, *Eoraptor*…). PBDB no la registra en el género ni en
ningún clado superior, y Wikidata (P1034) solo la tiene para 16 y casi siempre sin referencia. Por la
regla de no inventar datos, **se quedan vacíos** (decisión de la usuaria, 2026-12-01); la app muestra
«Dieta: Sin datos confiables» con una nota.

Para la v0.5.0:

- En la torre del dinosaurio, la dieta se codifica con una categoría propia **«desconocida»** (p. ej. un
  vector de 4: carnívoro, herbívoro, omnívoro, desconocida), nunca imputándola por el grupo ni por la
  dieta más común. Así el modelo aprende que falta, en vez de aprender un valor falso.
- Un usuario que marcó «Herbívoro» en el cuestionario no coincide por dieta con un dinosaurio de dieta
  desconocida (ni a favor ni en contra): esa pregunta no suma para ese dinosaurio.
- Los usuarios sintéticos no generan preferencias por «dieta desconocida»: no es una opción del
  cuestionario, solo un estado del dato.
- Las métricas por segmento deben reportar aparte a los dinosaurios sin dieta, para comprobar que no
  quedan relegados en las recomendaciones solo por faltarles el dato.

## Modelo v1 (v0.5.0)

Código en `ml/src/` (`caracteristicas.py`, `modelo.py`, `entrenamiento.py`); se entrena con
`cd ml` y `.\.venv\Scripts\python train.py`, con los [usuarios sintéticos](datos-sinteticos.md).

| Parte | Cómo es |
|---|---|
| Torre de dinosaurio | grupo (+ sin grupo), épocas, dieta en 4 categorías (con «desconocida»), si la dieta está confirmada, continentes (+ sin continente) y un embedding de id de 16 → MLP 128 → 64, normalizado |
| Torre de usuario | cuestionario multi-hot (+ si respondió) + media ponderada de los embeddings de sus positivos (vista 1, búsqueda 2, me gusta 4, favorito 5) + media de sus «no me interesa» + si tiene cada uno → MLP 128 → 64, normalizado |
| Puntuación | coseno entre los dos vectores |
| Pérdida | softmax sobre todo el catálogo (coseno / 0.1), ponderada por la señal del dinosaurio objetivo, sin contar sus otros positivos como negativos; más un término logístico con peso 3 que baja a un «no me interesa» escondido |
| Muestras | por usuario, un objetivo escondido con todas sus interacciones (como en la evaluación), parte de su historia escondida al azar y, el 10 % de las veces, sin historia (arranque en frío) |
| Selección | se para cuando NDCG@10 de **validación** deja de mejorar; se entrena con 5 semillas y se queda la de mejor NDCG@10 de validación, porque el resultado varía más con la semilla que entre hiperparámetros razonables |
| Servicio | la torre de usuario se exporta a `backend/app/recomendador/modelo_v1.json` y se calcula en Python puro (sin PyTorch); los embeddings de los dinosaurios irán a pgvector |

**Cambio respecto al plan:** el plan decía «negativos del lote + 50 al azar». Como el catálogo tiene solo
1349 dinosaurios, la softmax se calcula contra todos: incluye a esos negativos, no tiene el sesgo de
popularidad de los negativos del lote y cuesta lo mismo.

La ablación (sin dieta, sin grupo, sin ninguno de los dos) se promedia sobre las mismas 5 semillas y se
guarda en `ml/models/modelo_v1.json`; los resultados se comentan en la etapa 3.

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
