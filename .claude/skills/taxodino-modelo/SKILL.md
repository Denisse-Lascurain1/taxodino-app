---
name: taxodino-modelo
description: Úsala cuando haya que generar usuarios sintéticos, entrenar, evaluar, reentrenar o activar la red neuronal de recomendaciones de Taxodino (ml/), o documentar sus resultados.
---

# Entrenar y evaluar el recomendador

Pesos de las señales: vista=1, búsqueda=2, me gusta=4, favorito=5, no me interesa=-3
(este último se usa como ejemplo negativo explícito).

## Pasos

1. **Usuarios sintéticos** (ADR-0021): **solo en archivos** de `ml/data/` (fuera de git), **nunca** en
   la base. `cd ml` y `.\.venv\Scripts\python generar_datos.py` los genera con `SEMILLA = 42` a partir
   del catálogo real de `data/clean/` (`ml/src/catalogo.py`, `sinteticos.py`). Reglas y números en
   `docs/ml/datos-sinteticos.md`: gusto real con combinaciones que existen (dieta y grupo están
   correlacionados; nunca «dieta desconocida»), rasgos que el cuestionario no recoge, cuestionario
   declarado imperfecto e interacciones de todos los tipos. Ids `sint_NNNN`, `es_sintetico: true`, sin
   nombre ni correo. Si cambias una regla, actualiza el documento.
2. **División** (`ml/src/division.py`): **por usuario**, 70/15/15, con semilla fija (también en `torch`,
   `numpy` y `random`). En validación y prueba se esconde el 20 % de los me gusta y favoritos con todas
   sus interacciones. Los hiperparámetros se ajustan solo con validación; prueba se mira una vez.
3. **Entrena** el modelo de dos torres (`ml/train.py`): torre de usuario (preferencias del cuestionario
   + historial) y torre de dinosaurio (atributos), con pérdida que use los pesos y los negativos.
   El arranque en frío usa solo las preferencias del cuestionario.
4. **Evalúa** (`ml/evaluate.py`) con K=10:
   - Precision@K y Recall@K.
   - Diversidad de la lista (periodos y dietas distintos, y proporción de no famosos).
   - Contra la línea base de "más populares".
   - **Nunca mezcles** usuarios sintéticos con reales en las métricas que se reporten como "reales":
     repórtalas por separado.
5. **Guarda** el modelo versionado en `ml/models/modelo_vN.pt` (fuera de git) y sus metadatos
   `ml/models/modelo_vN.json` (fecha, semilla, hiperparámetros, métricas).
6. **Registra** el modelo en la tabla `modelos` (version, fecha_entrenamiento, metricas JSONB,
   activo=false). Escribir en `dev` o `main` (modelos y embeddings) solo con permiso de la usuaria y
   mostrándole antes el endpoint `ep-…`.
7. **Documenta** los resultados en `docs/ml/resultados-vN.md` con gráficas (PNG en `docs/ml/img/`):
   comparación contra la línea base, curvas de pérdida y diversidad. Agrégalo al `nav` de `mkdocs.yml`.
8. **Activa** el modelo nuevo (`activo=true`, y el anterior a `false`) **solo si mejora** al anterior en
   Precision@K y Recall@K sin empeorar la diversidad. Si no mejora, déjalo registrado e inactivo y explica
   por qué en el documento.
9. Recalcula los `embedding` de dinosaurios en pgvector si el modelo se activó.
10. Entrada en `CHANGELOG.md` ("Sin publicar").

## Lista de verificación final

- [ ] Usuarios sintéticos solo en `ml/data/` (nunca en la base), `es_sintetico: true`, perfiles coherentes y negativos.
- [ ] División por usuario con semilla fija; resultados reproducibles.
- [ ] Precision@K, Recall@K y diversidad contra la línea base de populares.
- [ ] Métricas sintéticas y reales reportadas por separado.
- [ ] Modelo versionado en `ml/models/` y registrado en `modelos`.
- [ ] `docs/ml/resultados-vN.md` con gráficas y en el `nav`.
- [ ] Activado solo si mejora; embeddings actualizados.
- [ ] Entrada en el CHANGELOG.
