---
name: taxodino-pantalla
description: Úsala cuando haya que agregar o cambiar una pantalla de la app móvil de Taxodino (mobile/, Expo Router), por ejemplo inicio, búsqueda, detalle, favoritos, mapa o perfil.
---

# Agregar una pantalla a la app

Antes de usar una API de Expo, revisa la documentación de la versión instalada (ver `mobile/AGENTS.md`).

## Pasos

1. **Ruta** en `mobile/app/` siguiendo Expo Router (p. ej. `app/dinosaurio/[id].tsx`,
   grupos `(auth)`, `(tabs)`). Componentes reutilizables en `mobile/components/`.
2. **Datos con TanStack Query:** un hook en `mobile/hooks/` (`useDinosaurio(id)`, `useFavoritos()`…) que
   use el cliente de `mobile/lib/api.ts`. Mutaciones con `useMutation` e invalidación de las consultas
   afectadas. Los tokens solo en `expo-secure-store`.
3. **Estados obligatorios:**
   - Carga (indicador con `accessibilityLabel`, y mensaje "Despertando servidor…" si tarda, por Render).
   - Error (mensaje genérico en español y botón "Reintentar").
   - Vacío (texto que explique qué hacer).
4. **Imágenes:** si el dinosaurio no tiene imagen libre, usa la silueta propia de su grupo; nunca
   imágenes de terceros de relleno. Muestra autor y licencia cuando haya imagen.
5. **Accesibilidad:**
   - `accessibilityLabel` y `accessibilityRole` en botones, imágenes e iconos (corazón, favorito,
     "No me interesa").
   - Contraste mínimo 4.5:1 para texto normal.
   - Respetar el tamaño de letra del sistema (no fijar `allowFontScaling={false}`); áreas táctiles ≥ 44×44.
6. **Prueba** con Jest + Testing Library en `mobile/tests/<pantalla>.test.tsx`: render, estado de carga,
   error y vacío (simula el hook o `fetch`).
7. **Calidad:** `npx tsc --noEmit`, `npm run lint`, `npm test`.
8. **CHANGELOG:** entrada en "Sin publicar".

## Lista de verificación final

- [ ] Ruta en Expo Router y navegación probada.
- [ ] Hooks de TanStack Query; tokens solo en secure-store.
- [ ] Estados de carga, error y vacío.
- [ ] Accesibilidad: etiquetas, contraste, tamaño de letra, áreas táctiles.
- [ ] Sin imágenes de relleno de terceros.
- [ ] Prueba Jest en verde; tsc y lint limpios.
- [ ] Entrada en el CHANGELOG.
