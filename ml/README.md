# Recomendador de Taxodino

Red neuronal de **dos torres** (usuario y dinosaurio) en PyTorch que estima qué tan probable es que a un
usuario le guste cada dinosaurio. Se implementa en la **v0.5.0** con la skill `taxodino-modelo`.

## Señales (feedback implícito)

| Interacción      | Peso |
|------------------|------|
| vista            | 1    |
| búsqueda         | 2    |
| me gusta         | 4    |
| favorito         | 5    |
| no me interesa   | -3 (ejemplo negativo explícito) |

## Piezas

- **Torre de usuario:** preferencias del cuestionario (dieta, periodo, grupo, región; ADR-0009) + historial.
- **Torre de dinosaurio:** grupo, periodo, dieta (con su nivel: confirmada o inferida por clado), región.
  Las medidas no son entrada obligatoria (solo el 23 % tiene longitud).
- **Ojo:** dieta y grupo están muy correlacionados (el 94 % de las dietas se hereda del clado). Ver
  `docs/ml/index.md`.
- **Arranque en frío:** solo el cuestionario de gustos.
- **Servicio:** los embeddings de dinosaurios se guardan en pgvector y `/recomendaciones` busca los
  vecinos más cercanos, excluye lo ya marcado y aplica un re-ranking de diversidad (periodos y dietas).
- **Evaluación:** Precision@K y Recall@K (K=10) y diversidad, contra "más populares".
- **Reentrenamiento:** semanal. Un modelo nuevo solo se activa si mejora al anterior.

## Cómo se usa

```powershell
cd ml
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python generar_datos.py   # usuarios sintéticos en data/ (fuera de git, ADR-0021)
.\.venv\Scripts\python train.py         # 5 semillas + ablaciones; --sin-ablacion, --busqueda
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\ruff check .
```

## Carpetas

- `data/`: usuarios sintéticos y su división (fuera de git; se regeneran con `generar_datos.py`).
- `src/`: código del modelo y de los usuarios sintéticos.
- `models/`: modelos versionados: `modelo_vN.json` (metadatos) y `busqueda_vN.json` en git;
  `modelo_vN.pt` y `embeddings_vN.csv` fuera de git. La torre de usuario para servir sin PyTorch va en
  `backend/app/recomendador/modelo_vN.json`.
- `train.py`, `evaluate.py`: puntos de entrada.
