# Taxodino

Taxodino es una app móvil educativa de dinosaurios. Recomienda a cada persona los dinosaurios que más
probablemente le gusten, usando una red neuronal de dos torres. Todos los datos vienen de fuentes
abiertas (PBDB, Wikidata, Wikimedia Commons y Wikipedia en español) y conservan su atribución.

## Principios

- **Datos reales:** nunca se inventan datos ni curiosidades; si no hay dato, el campo queda vacío.
- **Imágenes con licencia libre:** si no hay, se muestra una silueta propia por grupo.
- **Sin costo:** solo servicios y fuentes gratuitas.
- **Privacidad:** cumplimiento de la LFPDPPP, borrado de cuenta desde la app.

## Plan de versiones

| Versión | Entregable | Estado |
|---|---|---|
| v0.1.0 | Estructura, CLAUDE.md, skills, README, docs base, ADR-0001 a ADR-0005, CI | Publicada |
| v0.2.0 | Modelos, migración inicial, limpieza del catálogo y script `seed` con enriquecimiento | Publicada |
| v0.3.0 | API completa (auth, catálogo, búsqueda, favoritos, interacciones, perfil, gustos) con pruebas | Publicada |
| v0.4.0 | App móvil: todas las pantallas conectadas a la API, con mapa, créditos, aviso de privacidad y borrado de cuenta | Actual |
| v0.5.0 | Red neuronal: usuarios sintéticos, entrenamiento, evaluación y `/recomendaciones` | Siguiente |
| v0.6.0 | Modo sin conexión, accesibilidad, Sentry, panel de administración | Pendiente |
| v1.0.0 | Manuales, pruebas con usuarios, APK con EAS Build | Pendiente |

## Pendientes

| Para | Pendiente |
|---|---|
| ~~v0.3.0~~ | ~~Búsqueda difusa tolerante a la ortografía en español.~~ **Hecho en la v0.3.0** ([ADR-0013](adr/0013-busqueda-difusa-normalizada.md)): normalización, búsqueda por especie y casos reales probados. |
| ~~v0.6.0~~ | ~~Aviso de privacidad y borrado de cuenta en la app.~~ **Adelantados a la v0.4.0**. Falta el correo del equipo para los derechos ARCO (`CORREO_EQUIPO` en `mobile/lib/privacidad.ts`; hoy dice «Correo por confirmar»). |
| v0.5.0 | Actualizar `expo` a ~58.1.1 y `expo-router` a ~58.0.34 (`npx expo-doctor` los marcó al cerrar la v0.4.0). |

## Secciones

- [Arquitectura](arquitectura.md)
- [Base de datos](base-de-datos.md)
- [API](api/index.md)
- [Recomendador](ml/index.md)
- [Privacidad](privacidad.md)
- [Manuales](manuales/index.md)
- [Decisiones técnicas (ADR)](adr/index.md)
