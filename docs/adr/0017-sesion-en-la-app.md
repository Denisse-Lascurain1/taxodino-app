# ADR-0017: Sesión en la app

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

La API usa un token de acceso de 15 minutos y uno de renovación de 7 días que rota en cada uso
(v0.3.0, ver `docs/api`). La app se puede usar **sin cuenta** (decisión de la v0.4.0): un invitado ve el catálogo,
busca y responde el cuestionario, pero necesita cuenta para marcar me gusta, favoritos o no me interesa.
Hay que decidir dónde se guardan los tokens, cómo se renuevan sin que la persona lo note y qué pasa con el
cuestionario del invitado cuando crea una cuenta.

## Opciones consideradas

### Opción A: ambos tokens en AsyncStorage
- **Pros:** sencillo.
- **Contras:** AsyncStorage no está cifrado; un token de 7 días en texto plano es un riesgo si el teléfono se
  pierde o se analiza un respaldo.

### Opción B: token de renovación en `expo-secure-store` y de acceso en memoria
- **Pros:** el token de larga vida queda en el Keychain/Keystore cifrado del sistema; el de acceso, que vence
  en 15 minutos, nunca se escribe en disco.
- **Contras:** al abrir la app siempre hay que renovar (una petición más).

### Opción C: exigir cuenta para todo
- **Pros:** un solo estado.
- **Contras:** obliga a registrarse antes de ver nada; contradice la decisión de uso sin cuenta.

## Decisión

Opción B, con tres estados de sesión (`cargando`, `invitado`, `usuario`) en `contexto/Sesion.tsx`:

- **Al abrir la app:** si hay un token de renovación guardado, se renueva; si no o si falla, la persona es
  **invitada**.
- **Renovación única:** si varias peticiones reciben 401 a la vez, `lib/api/cliente.ts` hace **una sola**
  renovación compartida y luego repite cada petición (probado en `tests/cliente.test.ts`). Si la renovación
  falla, la sesión pasa a invitado y se avisa. En las rutas con sesión opcional (la ficha) se sigue como
  invitado en lugar de fallar.
- **Sin red no se descarta la sesión:** solo se borra el token si la API lo rechaza.
- **Invitados:** las acciones que necesitan cuenta muestran un aviso amable para crearla; no se llama a la
  API.
- **Cuestionario del invitado:** se guarda en AsyncStorage, porque no es información sensible. Al iniciar
  sesión o registrarse:
  - si la cuenta no tenía gustos, se suben los del teléfono y se borran del teléfono;
  - si ya tenía otros, **no se pisan**: un diálogo pregunta "Usar los de este teléfono" o "Conservar los de
    mi cuenta".
- **Cerrar sesión** revoca el token en la API (o todos, con "cerrar en todos los dispositivos") y borra la
  copia local; los datos privados en caché de TanStack Query se eliminan.

## Consecuencias

- Positivas: tokens protegidos según su vida útil; la sesión se renueva sin que la persona lo note; el
  cuestionario del invitado no se pierde ni sobrescribe nada sin preguntar.
- Negativas o riesgos: si el token de acceso vence con la app abierta y no hay red, la primera petición con
  sesión falla hasta que vuelva la conexión (se reintenta como cualquier error de red).
- A partir de ahora: ninguna pantalla guarda tokens por su cuenta; todo pasa por `useSesion()` y el cliente.
