# Taxodino — memoria del proyecto

App móvil educativa de dinosaurios (Android primero, también iOS) con recomendaciones personalizadas
por una red neuronal de dos torres. Datos solo de fuentes abiertas y gratuitas, con atribución.
Backend FastAPI + PostgreSQL (Neon); app Expo; documentación versionada con MkDocs + mike.

| Capa          | Tecnología                                                               |
|---------------|--------------------------------------------------------------------------|
| App           | React Native + Expo (SDK 58), TypeScript estricto, Expo Router, TanStack Query, expo-secure-store |
| Backend       | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2                  |
| Base de datos | PostgreSQL en Neon (ramas `dev`/`main`), `pg_trgm`, `pgvector`            |
| ML            | PyTorch, dos torres, feedback implícito                                   |
| Docs          | MkDocs Material + mike, ADRs, OpenAPI por versión                         |
| Despliegue    | Render (backend), EAS Build (APK)                                         |

## Mapa de carpetas

```
backend/   app/{api,core,models,schemas,services}, alembic/, scripts/, tests/
mobile/    app/ (rutas Expo Router), components/, hooks/, lib/, assets/, tests/
ml/        data/, src/, train.py, evaluate.py, models/ (versionados)
data/      raw/ (fuera de git salvo dinosaurios.csv), clean/, scripts/, cache/ (fuera de git)
docs/      páginas MkDocs, adr/, api/vX.Y.Z/openapi.json, ml/, manuales/
mkdocs.yml (en la raíz, docs_dir: docs)   .github/workflows/ci.yml
```

## Comandos (PowerShell, desde la raíz salvo que se indique)

**Backend** (`cd backend`)
- Instalar: `py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -e ".[dev]"`
- Correr: `uvicorn app.main:app --reload`
- Probar / lint: `pytest` · `ruff check .` · `ruff format --check .`
- Migrar: `alembic upgrade head` (usa `DATABASE_URL_DIRECTA`)
- Nueva migración: `alembic revision --autogenerate -m "descripcion"`
- Cargar catálogo (desde v0.2.0): `python -m scripts.seed`
- Exportar OpenAPI: `python -m scripts.exportar_openapi ../docs/api/vX.Y.Z/openapi.json`

**Mobile** (`cd mobile`)
- Instalar: `npm install` · agregar paquetes SIEMPRE con `npx expo install <paquete>`
- Desarrollar (celular por cable USB): solo `npm run dev` (`scripts/dev-usb.ps1`: API del venv,
  Expo, `adb reverse` y vigilante del cable). Si algo falla: `npm run diagnostico`. `mobile/.env` con
  `EXPO_PUBLIC_API_URL=http://127.0.0.1:8000`, nunca `localhost` (en el celular resuelve a IPv6).
  Emulador: `10.0.2.2:8000`. Wi-Fi: secundario. Ver `docs/manuales/probar-en-el-celular.md`
  (incluye «Problemas conocidos»). `npm run dev` nunca desde Claude: se queda corriendo.
- Verificar: `npx tsc --noEmit` · `npm run lint` · `npm test` · `npx expo-doctor`
- Compilar: `npx expo export --platform android`
- Tipos de la API: desde `backend/`, `python -m scripts.exportar_openapi ../mobile/lib/api/openapi.json`;
  luego en `mobile/`, `npm run tipos-api` (usa `npx openapi-typescript@7.13.0`; no se instala como
  dependencia porque pide TypeScript 5). `lib/api/esquema.ts` es generado: no se edita a mano.

**ML** (`cd ml`, desde v0.5.0; venv propio `ml/.venv` con Python 3.12)
- Instalar: `py -3.12 -m venv .venv`; `.\.venv\Scripts\python -m pip install torch --index-url
  https://download.pytorch.org/whl/cpu`; luego `-m pip install -r requirements.txt`.
- Usuarios sintéticos: `.\.venv\Scripts\python generar_datos.py` → `ml/data/` (fuera de git; nunca en la
  base, ADR-0021). Entrenar: `python train.py` · Evaluar: `python evaluate.py`
- Probar / lint: `.\.venv\Scripts\python -m pytest` · `.\.venv\Scripts\ruff check .`

**Datos** (raíz, con el venv del backend; consultan fuentes externas con caché en `data/cache/`)
- Construir catálogo: `backend\.venv\Scripts\python data\scripts\construir_catalogo.py` → `data/clean/`
- Siluetas SVG: `backend\.venv\Scripts\python data\scripts\generar_siluetas.py` → `mobile/assets/siluetas/`
- Imagen que no sirve → clave `imagen` en `data/scripts/excepciones.json` (ver `docs/catalogo.md`);
  revisar en la «Galería de imágenes» (Perfil, solo en desarrollo) y `data/clean/reporte_imagenes.md`.
- Fuente del cuerpo (cero sin diagonal, ADR-0020): `py -3.12 -m pip install fonttools` y
  `py -3.12 scripts/fuentes/quitar_cero_tachado.py` → `mobile/assets/fuentes/`.
- Probar / lint: `python -m pytest data/tests` · `ruff check data` (usa `data/ruff.toml`)
- Pruebas `db` del backend: solo con `TEST_DATABASE_URL` apuntando a una base desechable, nunca a `dev`/`main`.

**Docs** (raíz)
- Instalar: `pip install -r docs/requirements.txt`
- Ver: `mkdocs serve` · Verificar: `mkdocs build --strict`
- Publicar versión: `mike deploy X.Y latest --update-aliases` (local; el push lo decide la usuaria)

## Reglas obligatorias

1. Español en código, comentarios, documentación y nombres de dominio (`dinosaurio`, `usuario`, `favorito`).
2. Commits con Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`…), en ramas `feature/*` desde `develop`.
3. Cada cambio de funcionalidad agrega una entrada en `CHANGELOG.md` bajo "Sin publicar".
4. Cada decisión técnica nueva es un ADR (skill `taxodino-adr`).
5. Nunca secretos ni datos personales en git (`.env`, `usuarios.csv`, dumps de la base).
6. Nunca consultar fuentes de datos externas desde rutas de la app: solo desde scripts de
   carga/actualización, con `User-Agent` de Taxodino, caché, reintentos y atribución guardada.
   Única excepción: el envío de correo (Brevo), siempre en segundo plano con `BackgroundTasks`
   y sin que la respuesta dependa de él (ADR-0012).
7. No inventar datos ni curiosidades. Sin dato → campo vacío. Sin imagen libre → silueta SVG por grupo.
   El catálogo se construye desde PBDB + Wikidata + Commons + Wikipedia ES (ADR-0008); cada campo
   registra su fuente en `dinosaurios.fuentes`.
8. Prohibido Freepik, Dinosaur Facts y cualquier API de pago.
9. Pruebas para cada ruta nueva (caso feliz, sin autenticación, datos inválidos).
10. Errores al cliente genéricos (sin `str(e)`); detalles solo al log. CORS restringido.
    Cada usuario solo lee/modifica sus propios datos.
11. No pasar a la siguiente versión sin aprobación explícita de la usuaria. Nunca hacer push sin permiso.

## Versión

- **Actual:** v0.4.0 — app móvil con todas las pantallas conectadas a la API: bienvenida, sesión y
  recuperación, dino encuesta, Inicio con «Según tus gustos», Buscar, ficha, Favoritos, Perfil completo
  con borrado de cuenta, Mapa por país (SVG + lista), Créditos y Aviso de privacidad. Migración `0006`,
  ADR 0015–0020.
- **Siguiente:** v0.5.0 — red neuronal (skill `taxodino-modelo`); empieza solo con aprobación de la usuaria.
  Pendiente: correo del equipo en `CORREO_EQUIPO` (`mobile/lib/privacidad.ts`).
- Pruebas de la API: `tests/conftest.py` carga `tests/datos_seed` una vez por archivo y cada prueba
  corre en un SAVEPOINT; necesitan `TEST_DATABASE_URL` (rama `test` de Neon o el contenedor de CI).
- Decisiones vigentes de presentación: se muestran todos los dinosaurios; "ficha completa" es solo
  indicador; dieta "(inferida por su grupo)"; periodo "Entre X y Y" (ADR-0010).
- Plan completo en `docs/index.md`. Fecha de entrega: por definir.

## Qué skill usar

| Tarea                                              | Skill               |
|----------------------------------------------------|---------------------|
| Cerrar una versión (changelog, tag, docs)           | `taxodino-release`  |
| Registrar una decisión técnica                      | `taxodino-adr`      |
| Limpiar o ampliar el catálogo / enriquecer datos    | `taxodino-datos`    |
| Agregar una ruta a la API                           | `taxodino-endpoint` |
| Agregar una pantalla a la app                       | `taxodino-pantalla` |
| Entrenar o evaluar la red neuronal                  | `taxodino-modelo`   |
