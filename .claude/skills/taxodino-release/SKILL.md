---
name: taxodino-release
description: Úsala cuando la usuaria pida cerrar, publicar o etiquetar una versión de Taxodino (por ejemplo "cierra la v0.2.0"). Verifica pruebas, mueve el CHANGELOG, sube versiones, exporta OpenAPI, publica la documentación con mike y crea el commit y la etiqueta, sin hacer push.
---

# Cerrar una versión de Taxodino

Sustituye `X.Y.Z` por la versión que se cierra (y `X.Y` por mayor.menor). Usa la fecha de hoy (AAAA-MM-DD).

## Pasos

1. **Confirmar la versión.** Revisa en `CLAUDE.md` cuál es la versión actual y que la usuaria aprobó cerrarla.
   Debe haber trabajo en "Sin publicar" del `CHANGELOG.md`; si está vacío, detente y avisa.
2. **Estado de Git.** `git status` limpio salvo los cambios de la versión; estar en `develop` o en la rama
   `feature/*` de la versión.
3. **Verificar pruebas y lint** (todo debe pasar; si algo falla, corrígelo antes de seguir):
   - Backend (`backend/`): `ruff check .`, `ruff format --check .`, `pytest`.
   - Mobile (`mobile/`): `npx tsc --noEmit`, `npm run lint`, `npm test`, `npx expo-doctor`,
     `npx expo export --platform android`.
   - ML (`ml/`, si tiene código): `ruff check .` y sus pruebas.
   - Docs (raíz): `mkdocs build --strict`.
4. **CHANGELOG.** Mueve el contenido de `## [Sin publicar]` a una sección nueva `## [X.Y.Z] - AAAA-MM-DD`
   justo debajo, y deja `## [Sin publicar]` vacío arriba. Mantén las subsecciones de Keep a Changelog
   (Agregado, Cambiado, Obsoleto, Eliminado, Corregido, Seguridad).
5. **Subir la versión** en todos los lugares:
   - `backend/pyproject.toml` (`version`) y `backend/app/__init__.py` (`__version__`).
   - `mobile/package.json` (`version`) y `mobile/app.json` (`expo.version`).
   - `ml/` si tiene número de versión.
   - `CLAUDE.md` (sección Versión: actual y lo que sigue) y `docs/index.md` (tabla de versiones).
6. **Exportar OpenAPI:** desde `backend/`,
   `python -m scripts.exportar_openapi ../docs/api/vX.Y.Z/openapi.json`, y enlázalo en `docs/api/index.md`.
7. **Verificar de nuevo** `pytest` y `mkdocs build --strict` tras los cambios de versión.
8. **Commit de la versión:** `git add` de los archivos cambiados y
   `git commit -m "chore(release): vX.Y.Z"`.
9. **Integrar ramas:** merge a `develop` (si venías de `feature/*`) y luego `develop` a `main`
   con `git merge --no-ff`.
10. **Etiqueta** en `main`: `git tag -a vX.Y.Z -m "Taxodino vX.Y.Z"`.
11. **Publicar la documentación** desde `main` (raíz del repo), con el venv de docs activado
    (`.\.venv\Scripts\Activate.ps1`): `mike` llama a `mkdocs` y falla si no está en el PATH.
    `mike deploy X.Y latest --update-aliases` y, si es la primera vez, `mike set-default latest`.
    Esto solo crea commits en la rama local `gh-pages`.
12. **Volver a `develop`** para seguir trabajando.
13. **NO hacer push.** Muestra a la usuaria el resumen y los comandos para que ella decida:
    ```
    git push origin main develop
    git push origin vX.Y.Z
    git push origin gh-pages
    ```

## Lista de verificación final

- [ ] Pruebas y lint de backend, mobile, ml y docs en verde.
- [ ] `CHANGELOG.md` con `## [X.Y.Z] - fecha` y "Sin publicar" vacío.
- [ ] Versión X.Y.Z en pyproject, `__init__.py`, package.json, app.json, CLAUDE.md y docs.
- [ ] `docs/api/vX.Y.Z/openapi.json` exportado y enlazado.
- [ ] Commit `chore(release): vX.Y.Z` y etiqueta `vX.Y.Z` en `main`.
- [ ] `mike deploy X.Y latest` hecho en local.
- [ ] No se hizo push; se mostraron resumen y comandos a la usuaria.
