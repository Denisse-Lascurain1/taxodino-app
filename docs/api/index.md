# API

API REST en FastAPI. **Todas las rutas van bajo `/v1`** ([ADR-0014](../adr/0014-versionado-de-la-api.md)).
En desarrollo, la documentación interactiva está en `http://localhost:8000/docs`. En cada versión se exporta
el esquema OpenAPI a `docs/api/vX.Y.Z/openapi.json`.

## Convenciones

- **Autenticación:** `Authorization: Bearer <access_token>`. El token de acceso dura 15 minutos; se renueva
  con el de renovación (7 días) en `POST /v1/auth/renovar`.
- **Errores:** siempre `{"detalle": "…"}` en español y sin detalles internos. Los de validación (422) añaden
  `"errores": [{"campo", "mensaje"}]` y **nunca repiten el valor enviado**.
- **Límite de intentos:** 429 con `Retry-After` ([ADR-0011](../adr/0011-limite-de-intentos-en-memoria.md)).
- **Propiedad de los datos:** el usuario siempre sale del token; nadie puede leer ni modificar datos de otro.
- **Correo sin verificar:** no bloquea nada; `GET /v1/perfil` devuelve `email_verificado` para mostrar un
  aviso ([ADR-0012](../adr/0012-correo-con-brevo.md)).

## Rutas

| Método | Ruta | Sesión | Descripción |
|---|---|---|---|
| GET | `/v1/health` | No | Estado del servidor (sirve para despertarlo) |
| POST | `/v1/auth/registro` | No | Crear cuenta y enviar enlace de verificación |
| POST | `/v1/auth/login` | No | Iniciar sesión con usuario o correo |
| POST | `/v1/auth/renovar` | No | Renovar la sesión (rota el token de renovación) |
| POST | `/v1/auth/cerrar-sesion` | No | Revocar un token de renovación o todos (`todas`) |
| GET | `/v1/auth/verificar-correo?token=` | No | Enlace del correo: muestra una página HTML |
| POST | `/v1/auth/reenviar-verificacion` | Sí | Reenviar el enlace de verificación |
| POST | `/v1/auth/recuperar` | No | Pedir un código de 6 dígitos (siempre 202) |
| POST | `/v1/auth/restablecer` | No | Nueva contraseña con el código (máx. 5 intentos) |
| GET | `/v1/dinosaurios` | No | Listado paginado con filtros |
| GET | `/v1/dinosaurios/buscar?q=` | No | Búsqueda difusa por nombre |
| GET | `/v1/dinosaurios/{id}` | Opcional | Ficha; con sesión incluye `mi_estado` |
| PUT, DELETE | `/v1/dinosaurios/{id}/me-gusta` | Sí | Marcar o quitar «me gusta» |
| PUT, DELETE | `/v1/dinosaurios/{id}/no-me-interesa` | Sí | Marcar o quitar «no me interesa» |
| GET | `/v1/favoritos?orden=&grupo=` | Sí | Mis favoritos, paginados: `reciente` (por defecto) o `nombre`, y un grupo opcional |
| GET | `/v1/favoritos/grupos` | Sí | Grupos presentes en mis favoritos, con cuántos hay (para filtrar) |
| PUT, DELETE | `/v1/favoritos/{id}` | Sí | Agregar o quitar un favorito |
| POST | `/v1/interacciones` | Sí | Registrar una vista o una búsqueda |
| GET | `/v1/catalogos/grupos` | No | Grupos con nombre, silueta y conteo |
| GET | `/v1/catalogos/periodos` | No | Periodos en orden cronológico |
| GET | `/v1/catalogos/dietas` | No | Dietas con conteo |
| GET | `/v1/catalogos/paises` | No | Países con hallazgos (para el mapa) |
| GET | `/v1/creditos` | No | Fuentes y licencias de los datos |
| GET, PATCH | `/v1/perfil` | Sí | Ver o editar nombre y usuario |
| POST | `/v1/perfil/contrasena` | Sí | Cambiar contraseña (cierra las demás sesiones) |
| DELETE | `/v1/perfil` | Sí | Borrar la cuenta (pide la contraseña) |
| GET, PUT | `/v1/perfil/gustos` | Sí | Ver o reemplazar los gustos del cuestionario |

## Autenticación

**Registro** — `POST /v1/auth/registro`

```json
{ "nombre": "Ana", "username": "ana.rex", "email": "ana@ejemplo.com", "password": "dinosaurio123" }
```

- `username`: de 3 a 20 caracteres (letras, números, `_` y `.`, sin espacios); se guarda en minúsculas.
- `password`: de 8 a 64 caracteres y como máximo 72 bytes en UTF-8 (límite de bcrypt).
- Responde 201 con el usuario. Si el usuario o el correo ya existen: 409 *"El nombre de usuario o el
  correo ya están en uso."* (límite: 5 registros por hora por IP).

**Login** — `POST /v1/auth/login` con `{"identificador": "ana.rex", "password": "…"}`:

```json
{ "access_token": "…", "refresh_token": "…", "token_type": "bearer", "expira_en": 900 }
```

- Con credenciales incorrectas responde 401 *"Credenciales inválidas."*, igual si la cuenta no existe. El
  tiempo de respuesta también es el mismo: se verifica contra un hash bcrypt falso.
- Límites: 5 fallos por cuenta y 20 intentos por IP cada 15 minutos.

**Renovación:** cada renovación revoca el token usado. Si alguien reutiliza un token ya revocado, se
cierran **todas** las sesiones de esa cuenta.

**Recuperación:** `POST /v1/auth/recuperar` siempre responde 202 (no revela si el correo existe). El correo
trae un código de 6 dígitos que vence en 15 minutos. `POST /v1/auth/restablecer` con
`{email, codigo, password_nueva}` cambia la contraseña y cierra todas las sesiones.

## Catálogo

`GET /v1/dinosaurios?pagina=1&por_pagina=20&grupo=teropodo&periodo=…&dieta=…&pais=US&continente=Asia&orden=nombre|antiguedad`

- Devuelve **todos** los dinosaurios: la ficha completa es solo un indicador
  ([ADR-0010](../adr/0010-presentacion-de-datos-incompletos-o-inferidos.md)).
- Cada elemento trae `periodo_texto` ("Entre … y …" si cruza dos épocas), `dieta_texto` ("… (inferida por
  su grupo)" si es heredada), `miniatura` o `silueta`, y `ficha_completa`.

La ficha (`GET /v1/dinosaurios/{id}`) añade descripción con su fuente, las medidas, la imagen con autor y
licencia, las curiosidades con su fuente, los países de los hallazgos y los enlaces a PBDB y Wikidata.

**Búsqueda** — `GET /v1/dinosaurios/buscar?q=tiranosaurus` devuelve hasta 20 resultados con `puntuacion`.
Tolera acentos, y/i, letras dobles y errores comunes, y busca también por especie: "rex", "t rex" o
"tyrannosaurus rex" encuentran a *Tyrannosaurus*
([ADR-0013](../adr/0013-busqueda-difusa-normalizada.md)).

La ficha incluye `especie_tipo`, que queda vacía si ninguna fuente la indica, y `especies`, las especies
válidas del género según PBDB.

## Perfil y gustos

- `PUT /v1/perfil/gustos` reemplaza las respuestas del cuestionario:
  `{"dieta": [], "periodo": [], "grupo": [], "region": []}`. Admite hasta 5 valores por tipo, validados
  contra los catálogos; región puede ser un continente o un código ISO de país.
- `DELETE /v1/perfil` con `{"password": "…"}` borra la cuenta y, en cascada, gustos, favoritos,
  interacciones, recomendaciones y tokens. Hay pruebas de que no queda ninguna fila del usuario.

## Señales

- Me gusta, favorito y no me interesa son **estados**: hay como máximo uno por dinosaurio y las rutas son
  idempotentes.
- «No me interesa» quita me gusta y favorito; me gusta y favorito quitan «no me interesa».
- `POST /v1/interacciones` registra **eventos** (vista y búsqueda, con duración opcional de 0 a 3600 s),
  hasta 120 por minuto.

## Versiones del esquema OpenAPI

- [v0.4.0](v0.4.0/openapi.json)
- [v0.3.0](v0.3.0/openapi.json)
- [v0.2.0](v0.2.0/openapi.json)
- [v0.1.0](v0.1.0/openapi.json)
