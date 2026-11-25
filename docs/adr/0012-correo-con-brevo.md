# ADR-0012: Correo con Brevo

- **Estado:** Aceptado
- **Fecha:** 2026-11-25

## Contexto

La API envía dos tipos de correo: el enlace para verificar la cuenta y el código para restablecer la
contraseña. El proyecto no tiene dominio propio ni presupuesto. En desarrollo no se debe enviar nada real.

## Opciones consideradas

### Opción A: Brevo (plan gratuito)
- **Pros:** API HTTP sencilla; plan gratuito con envío diario suficiente; permite remitente con un correo
  verificado (p. ej. Gmail) **sin dominio propio**.
- **Contras:** con remitente Gmail, sin SPF/DKIM del dominio, algunos correos pueden llegar a **spam**.

### Opción B: Resend
- **Pros:** API muy simple y buena entregabilidad.
- **Contras:** **requiere un dominio propio** verificado para enviar a cualquier destinatario.

### Opción C: SMTP de Gmail
- **Pros:** gratuito.
- **Contras:** contraseñas de aplicación, límites bajos, poco fiable desde servidores en la nube.

## Decisión

- **Brevo** en producción (`EMAIL_PROVEEDOR=brevo`, `EMAIL_API_KEY`, `EMAIL_REMITENTE`,
  `EMAIL_REMITENTE_NOMBRE`). En desarrollo, `EMAIL_PROVEEDOR=consola` imprime el correo en la terminal.
  La interfaz `EnviadorCorreo` (`app/core/correo.py`) permite cambiar de proveedor sin tocar las rutas.
- El envío se hace en **segundo plano** (`BackgroundTasks`): la respuesta no espera a Brevo, y si falla,
  solo se registra en el log (sin destinatario ni contenido). Es la **única excepción** a la regla de no
  llamar servicios externos desde las rutas (CLAUDE.md, regla 6).
- **Verificación por enlace** (abre una página de la API, 24 h, un solo uso) y **recuperación por código**
  de 6 dígitos que se escribe en la app (15 min, máximo 5 intentos, guardado con HMAC). Así no hace falta
  un dominio ni enlaces que abran la app.
- **El correo sin verificar no bloquea nada:** la persona puede usar la app con normalidad;
  `GET /v1/perfil` devuelve `email_verificado` para que la app muestre un aviso y un botón para reenviar
  el enlace. Se decidió así porque el remitente Gmail puede caer en spam y no queremos dejar a nadie fuera
  por eso.

## Consecuencias

- Positivas: costo cero; desarrollo sin envíos reales; proveedor intercambiable.
- Negativas o riesgos: **con remitente Gmail algunos correos pueden llegar a spam**; la app debe decir
  "revisa tu carpeta de spam". Las cuentas sin verificar pueden tener correos mal escritos.
- A partir de ahora: **si el proyecto consigue un dominio propio, se puede cambiar a Resend** (u otro
  proveedor) agregando una clase `ResendEnviador`, y configurar SPF/DKIM para mejorar la entrega.
