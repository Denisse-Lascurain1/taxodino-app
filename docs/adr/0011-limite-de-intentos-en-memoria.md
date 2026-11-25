# ADR-0011: Límite de intentos en memoria

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

El login, el registro, la recuperación de contraseña y el borrado de cuenta necesitan un límite de
intentos para frenar ataques de fuerza bruta y abusos. El backend corre en **una sola instancia** del plan
gratuito de Render, que se duerme tras un rato sin uso. Render está detrás de un proxy, así que la IP que ve
la app no es la del cliente.

## Opciones consideradas

### Opción A: en memoria del proceso
- **Pros:** sin infraestructura extra ni consultas a la base; muy rápido; suficiente con una instancia.
- **Contras:** se pierde al reiniciar o dormir el servidor; no se comparte entre instancias.

### Opción B: en la base de datos (tabla de intentos)
- **Pros:** sobrevive a reinicios y funciona con varias instancias.
- **Contras:** una escritura por intento en Neon (latencia y horas de cómputo del plan gratuito); hay que
  limpiar la tabla.

### Opción C: Redis u otro servicio externo
- **Pros:** la solución estándar con varias instancias.
- **Contras:** otro servicio más; los planes gratuitos son limitados.

## Decisión

**Límite en memoria** (`app/core/limite.py`), con ventana deslizante por clave y respuesta **429** con
`Retry-After`:

| Acción | Límite |
|---|---|
| Login por IP | 20 cada 15 min |
| Login por cuenta (solo fallos) | 5 cada 15 min |
| Registro por IP | 5 por hora |
| Recuperar contraseña | 3 por hora por correo y 10 por hora por IP |
| Reenviar verificación | 3 por hora por usuario |
| Borrar cuenta / cambiar contraseña | los mismos límites que el login |
| Interacciones | 120 por minuto por usuario |

**Cómo se obtiene la IP en Render.** Render pone un proxy delante de la app, que agrega la IP del cliente
**al final** de `X-Forwarded-For`. Lo que el cliente escriba en ese encabezado queda **a la izquierda**.
`ip_cliente()` usa la variable `PROXIES_CONFIABLES` (N):

- **N = 1 (Render):** se toma la última dirección del encabezado. Una IP inventada por el cliente no sirve
  para saltarse el límite.
- **N = 0 (desarrollo y pruebas):** el encabezado se ignora y se usa la IP de la conexión.

No se usa la opción `--proxy-headers` de uvicorn, para que la regla quede en el código y tenga pruebas
(`test_x_forwarded_for_falso_*`). Hay que **confirmarlo en el primer despliegue**: registrar una vez
`X-Forwarded-For` en el log y comprobar que la última dirección es la del cliente.

## Consecuencias

- Positivas: sin costo ni latencia extra; con pruebas de que un `X-Forwarded-For` falso no salta el límite.
- Negativas o riesgos:
  - **El límite se reinicia cuando Render duerme o reinicia el servidor**, así que un atacante paciente
    tiene más intentos. Lo mitigan el costo de bcrypt (12) y el límite por cuenta.
  - **Con varias instancias habría que moverlo a la base** (opción B) o a Redis, porque cada instancia
    tendría su propio contador.
- A partir de ahora: `PROXIES_CONFIABLES=1` en Render (`render.yaml`) y `0` en local.
