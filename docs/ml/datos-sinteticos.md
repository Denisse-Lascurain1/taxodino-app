# Datos sintéticos

La app todavía no tiene usuarios reales con historial, así que el recomendador se entrena y evalúa con
**usuarios sintéticos** generados por reglas explícitas a partir de los **1349 dinosaurios reales** del
catálogo ([ADR-0021](../adr/0021-usuarios-sinteticos-solo-en-archivos.md)).

!!! warning "Qué miden estos datos"
    Las métricas con usuarios sintéticos dicen cuánto recupera el modelo las reglas de este generador,
    no cómo le irá con personas. Por eso el generador incluye gustos que el cuestionario no recoge: si
    las reglas fueran solo las del cuestionario, «Según tus gustos» ganaría por construcción.

## Dónde están

- Código: `ml/src/catalogo.py`, `ml/src/sinteticos.py` y `ml/src/division.py`.
- Generar: `cd ml` y `.\.venv\Scripts\python generar_datos.py` (unos 20 s).
- Salida en `ml/data/` (**fuera de git**, nunca en la base): `usuarios_sinteticos.jsonl`,
  `division.json` y `resumen_sinteticos.json`.
- Semilla fija `SEMILLA = 42`: la misma semilla da exactamente los mismos usuarios.
- Cada usuario lleva `es_sintetico: true`, un id `sint_0001`… y ningún nombre ni correo.

## Reglas

### 1. Gusto real (el modelo no lo ve)

| Parte | Regla |
|---|---|
| Grupos | 1 (60 %) o 2 (40 %), sorteados en proporción a la raíz de cuántos dinosaurios hay de cada grupo |
| Épocas | 1 (60 %) o 2 (40 %), solo entre las que tienen al menos 3 dinosaurios de esos grupos |
| Región | 40 % de los usuarios: un continente con al menos 3 dinosaurios de sus grupos y épocas |
| Dieta | 30 % de los usuarios: una dieta con al menos 3 dinosaurios de sus grupos; nunca «desconocida» |

Así no aparecen combinaciones que no existen (como «ceratopsios carnívoros»), según
[Dieta y grupo están correlacionados](index.md#dieta-y-grupo-estan-correlacionados).

### 2. Rasgos que el cuestionario no recoge

- **Afinidad por los conocidos** (0, 0.5 o 1, al azar): suma a los dinosaurios con alguna medida en
  Wikidata (316 de 1349), un dato real que suele indicar que el dinosaurio es más conocido.
  **Cambio respecto al plan:** el plan decía «imagen o ficha completa», pero la ficha completa (que
  incluye la imagen) es el desempate de «Según tus gustos» y su orden sin cuestionario; usarla aquí
  premiaría a esa línea base por construcción.
- **Curiosidad** (entre 10 % y 20 %): parte de sus vistas son dinosaurios al azar.

### 3. Cuestionario declarado

- El 15 % no responde el cuestionario.
- Quien lo responde contesta cada pregunta de su gusto real con 80 % de probabilidad; a veces deja fuera
  un valor (10 %, si eligió varios) o agrega uno de más (15 %).
- Las regiones del cuestionario son continentes, como en la app.

### 4. Interacciones

Afinidad de un usuario por un dinosaurio = 2 × grupo + 1 × época + 1 × región + 1 × dieta + afinidad por
los conocidos × (tiene medidas) + ruido normal (σ = 0.5).

| Señal | Regla |
|---|---|
| Vista | número por usuario con distribución log-normal (mediana 25, de 3 a 150); cada vista es al azar con su curiosidad, y si no, se sortea con softmax de la afinidad (temperatura 1.0) |
| Búsqueda | 15 % de los dinosaurios que vio |
| Me gusta | de lo que vio, con probabilidad logística: 50 % con afinidad 3 (pendiente 2) |
| Favorito | 35 % de los que le gustan |
| No me interesa | 30 % de los que vio, no le gustaron y no son de sus grupos |

Me gusta y favorito nunca conviven con no me interesa, como en la app.

**Ajuste por realismo, antes de entrenar:** con temperatura 0.5 y umbral 2.5, el 81 % de las vistas eran
de sus grupos y le gustaba el 69 % de lo que veía. Se cambió a temperatura 1.0 y umbral 3.0 (58 % y
38 %). Se decidió mirando solo estas proporciones, sin ninguna métrica del modelo.

## Resumen generado

Números de `ml/data/resumen_sinteticos.json` con la semilla 42:

| Dato | Valor |
|---|---|
| Usuarios | 2000 |
| Dinosaurios con alguna interacción | 1349 de 1349 |
| Vistas | 64 804 (mediana 26 por usuario; de 3 a 150) |
| Búsquedas | 9 113 |
| Me gusta | 23 271 |
| Favoritos | 8 229 |
| No me interesa | 7 433 |
| Dinosaurios con me gusta o favorito por usuario | mediana 9; 29 usuarios sin ninguno |
| Preguntas respondidas (0 / 1 / 2 / 3 / 4) | 304 / 320 / 777 / 516 / 83 usuarios |

## División

Por usuario, con la misma semilla:

| Conjunto | Usuarios |
|---|---|
| Entrenamiento | 1400 |
| Validación (evaluables) | 286 (14 con menos de 2 positivos quedan fuera) |
| Prueba (evaluables) | 286 (14 quedan fuera) |

A cada usuario de validación y de prueba se le esconde el 20 % (al menos 1) de los dinosaurios que marcó
con me gusta o favorito, junto con **todas** sus interacciones con ellos. Relevancia: favorito 2, me
gusta 1.
