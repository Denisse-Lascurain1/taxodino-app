# ADR-0001: React Native con Expo

- **Estado:** Aceptado
- **Fecha:** 2026-11-24

## Contexto

Taxodino necesita una app móvil para Android (prioridad) que también compile para iOS. La desarrolla una
sola persona, con plazo académico y sin presupuesto. La versión anterior era web, así que se parte de cero
en móvil. Se requiere navegación entre muchas pantallas, almacenamiento seguro de tokens, modo sin conexión
(v0.6.0) y generar un APK sin tener Android Studio configurado.

## Opciones consideradas

### Opción A: React Native con Expo (TypeScript)
- **Pros:** un solo código para Android e iOS; Expo Router con rutas por archivos; módulos oficiales
  (`expo-secure-store`, `expo-sqlite`); EAS Build genera el APK en la nube con plan gratuito; TypeScript
  estricto detecta errores pronto; mucha documentación.
- **Contras:** cambios de API entre versiones del SDK; las librerías con código nativo requieren
  *development build*; el plan gratuito de EAS tiene cola y límite de compilaciones.

### Opción B: Flutter
- **Pros:** buen rendimiento y UI consistente; herramientas maduras.
- **Contras:** otro lenguaje (Dart) además de Python y TypeScript; compilar requiere el SDK de Android
  instalado localmente; menos afinidad con la experiencia previa web.

### Opción C: Android nativo (Kotlin)
- **Pros:** máximo control y rendimiento en Android.
- **Contras:** no sirve para iOS; más código para la misma funcionalidad; curva de aprendizaje mayor.

## Decisión

Usar **React Native con Expo** (SDK estable más reciente, hoy SDK 58), TypeScript estricto, Expo Router,
TanStack Query para el estado del servidor y `expo-secure-store` para los tokens.

## Consecuencias

- Positivas: una base de código para ambas plataformas; APK con EAS Build sin entorno nativo local.
- Negativas o riesgos: hay que consultar la documentación de la versión instalada antes de usar APIs de
  Expo; actualizar el SDK puede romper cosas.
- A partir de ahora: los paquetes se agregan con `npx expo install`; las carpetas `android/` e `ios/` no
  se editan a mano (se generan).
