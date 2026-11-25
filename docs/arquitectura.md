# Arquitectura

```mermaid
flowchart LR
    subgraph Dispositivo
        APP["App Expo<br/>(React Native)"]
    end
    subgraph Render["Render (plan gratuito)"]
        API["API FastAPI"]
    end
    subgraph Neon["Neon (PostgreSQL)"]
        DB[("Base de datos<br/>pg_trgm + pgvector")]
    end
    subgraph Local["Scripts de carga (fuera de la app)"]
        SEED["seed / actualización"]
        ML["Entrenamiento ML<br/>(PyTorch, semanal)"]
    end
    subgraph Fuentes["Fuentes abiertas"]
        PBDB["PBDB"]
        WD["Wikidata"]
        WC["Wikimedia Commons"]
        WP["Wikipedia ES"]
    end

    APP -- "HTTPS + JWT" --> API
    API -- "SQL (conexión pooled)" --> DB
    SEED -- "User-Agent + caché" --> PBDB & WD & WC & WP
    SEED --> DB
    ML -- "interacciones" --> DB
    ML -- "embeddings y modelo" --> DB
```

## Componentes

- **App móvil (`mobile/`):** Expo Router para la navegación, TanStack Query para los datos y
  `expo-secure-store` para los tokens. Si la API tarda (Render despertando), muestra
  "Despertando servidor…" en lugar de fallar.
- **API (`backend/`):** FastAPI con SQLAlchemy 2. Autenticación con JWT (acceso de 15 min y renovación
  de 7 días, guardada como hash y revocable). **Nunca** consulta fuentes externas.
- **Base de datos:** PostgreSQL en Neon con ramas `dev` y `main`. La app usa la conexión *pooled*
  (`DATABASE_URL`) y Alembic la directa (`DATABASE_URL_DIRECTA`).
- **Scripts de carga (`data/scripts/`, `backend/scripts/`):** limpian el catálogo y lo enriquecen con las
  fuentes abiertas, con `User-Agent`, límite de velocidad, reintentos y caché local.
- **Recomendador (`ml/`):** se entrena una vez por semana; guarda los embeddings en pgvector y la API
  busca los vecinos más cercanos.

## Despliegue

El backend se despliega en Render con un `render.yaml`. El plan gratuito duerme el servidor tras un tiempo
sin uso; la mitigación (aviso en la app y, opcionalmente, un ping periódico a `/health`) se documenta en
los manuales.
