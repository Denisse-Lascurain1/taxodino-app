# Taxodino

App móvil educativa de dinosaurios con recomendaciones personalizadas por una red neuronal.
Los datos vienen solo de fuentes abiertas (PBDB, Wikidata, Wikimedia Commons y Wikipedia en español),
con su atribución, y nunca se inventan curiosidades ni se usan imágenes de relleno.

## Partes del proyecto

| Carpeta    | Qué contiene                                                     |
|------------|------------------------------------------------------------------|
| `backend/` | API en FastAPI + SQLAlchemy + Alembic (PostgreSQL en Neon).      |
| `mobile/`  | App en React Native con Expo y Expo Router (TypeScript).         |
| `ml/`      | Recomendador de dos torres en PyTorch.                            |
| `data/`    | Catálogo original, catálogo limpio y scripts de limpieza.        |
| `docs/`    | Documentación (MkDocs Material) y decisiones técnicas (ADR).     |

## Requisitos

- Python 3.12
- Node.js 22 y npm
- Una base de datos PostgreSQL en [Neon](https://neon.tech) (ramas `dev` y `main`)

## Inicio rápido

```powershell
# Configuración
Copy-Item .env.example .env   # y llena los valores reales

# Backend
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload   # http://localhost:8000/health
pytest

# App móvil
cd ..\mobile
npm install
npx expo start

# Documentación (desde la raíz)
pip install -r docs/requirements.txt
mkdocs serve
```

En macOS o Linux usa `python3.12 -m venv .venv` y `source .venv/bin/activate`.

## Documentación

La documentación completa (arquitectura, base de datos, API, modelo y ADRs) está en `docs/`
y se publica por versión con `mike`.

## Contribuir

- Ramas: `main` (versiones publicadas), `develop` (integración) y `feature/*`.
- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/).
- Cada cambio de funcionalidad agrega una entrada en `CHANGELOG.md`.

## Licencia

Código bajo licencia [MIT](LICENSE). Los datos e imágenes externos conservan su propia licencia.
