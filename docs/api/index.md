# API

API REST en FastAPI. En desarrollo, la documentación interactiva está en `http://localhost:8000/docs`.
En cada versión se exporta el esquema OpenAPI a `docs/api/vX.Y.Z/openapi.json`.

## Rutas

| Método | Ruta      | Autenticación | Descripción                                   |
|--------|-----------|---------------|-----------------------------------------------|
| GET    | `/health` | No            | Estado del servidor y versión. No usa la base. |

### `GET /health`

Sirve para saber si el servidor está despierto (Render duerme en el plan gratuito).

```json
{ "estado": "ok", "version": "0.1.0" }
```

## Versiones del esquema OpenAPI

- [v0.2.0](v0.2.0/openapi.json)
- [v0.1.0](v0.1.0/openapi.json)
