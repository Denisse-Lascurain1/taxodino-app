---
name: taxodino-endpoint
description: Úsala cuando haya que agregar o cambiar una ruta de la API de Taxodino (FastAPI en backend/), por ejemplo favoritos, búsqueda, perfil, interacciones o recomendaciones.
---

# Agregar una ruta a la API

## Pasos

1. **Diseña el contrato:** método, ruta (en español: `/dinosaurios`, `/favoritos`…), quién puede usarla
   (pública, usuario autenticado, `admin`) y códigos de respuesta.
2. **Esquemas Pydantic v2** en `backend/app/schemas/<dominio>.py`: uno de entrada (con validaciones:
   `EmailStr`, longitudes, rangos) y uno de salida. Nunca devolver `password_hash` ni tokens.
3. **Servicio** en `backend/app/services/<dominio>.py` con la lógica y las consultas SQLAlchemy 2
   (`select()`), sin nada de HTTP. Sin llamadas a APIs externas.
4. **Ruta** en `backend/app/api/<dominio>.py` con `APIRouter`, dependencias de sesión de base y de
   autenticación (`usuario_actual`, `requiere_admin`). Regístrala en `app/main.py`.
   - Cada usuario solo lee o modifica sus propios datos (filtra por `usuario.id` del token).
   - Errores genéricos al cliente (`HTTPException(404, "No encontrado")`); el detalle va a `logger`,
     nunca `str(e)` en la respuesta.
5. **Migración** si cambia el esquema: modelo en `app/models/`, luego
   `alembic revision --autogenerate -m "descripcion"`, revisa el archivo generado y
   `alembic upgrade head` contra la rama `dev` de Neon.
6. **Pruebas pytest** en `backend/tests/test_<dominio>.py`, como mínimo:
   - Caso feliz.
   - Sin autenticación (401) si la ruta es protegida, y con otro usuario (403/404) si aplica.
   - Datos inválidos (422).
7. **Calidad:** `ruff check .`, `ruff format .`, `pytest`.
8. **CHANGELOG:** entrada en "Sin publicar" (Agregado/Cambiado).
9. **Tipos de la app (ADR-0018):** desde `backend/`,
   `python -m scripts.exportar_openapi ../mobile/lib/api/openapi.json`; en `mobile/`, `npm run tipos-api`
   y, si la ruta la usa la app, agrégala a `lib/api/rutas.ts`. `npx tsc --noEmit` debe pasar.
10. **Documentación:** describe la ruta en `docs/api/index.md` (propósito, autenticación, ejemplo de
   petición y respuesta). El OpenAPI se exporta al cerrar la versión.

## Lista de verificación final

- [ ] Esquemas de entrada y salida con validación.
- [ ] Servicio separado de la ruta.
- [ ] Dependencia de autenticación y control de propiedad de los datos.
- [ ] Errores genéricos; detalles solo en el log.
- [ ] Migración creada y revisada (si aplica).
- [ ] Pruebas: feliz, sin autenticación, datos inválidos. Todo en verde.
- [ ] CHANGELOG y `docs/api` actualizados.
- [ ] Tipos de la app regenerados (`lib/api/openapi.json` y `esquema.ts`).
