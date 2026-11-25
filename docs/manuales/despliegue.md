# Despliegue del backend en Render

El backend se despliega en el plan gratuito de Render con el archivo `render.yaml` de la raíz.
La base de datos de producción es la rama `main` de Neon.

## Primera vez

1. **Base de datos (`main` de Neon).** Desde tu computadora, con `DATABASE_URL_DIRECTA` apuntando
   **temporalmente** a la conexión directa de la rama `main`:
   ```powershell
   cd backend
   alembic upgrade head        # crea el esquema
   python -m scripts.seed      # carga el catálogo de data/clean/
   ```
   Después vuelve a dejar `DATABASE_URL_DIRECTA` apuntando a `dev`. El plan gratuito de Render no tiene
   un paso previo al despliegue (*pre-deploy*), así que las migraciones se aplican a mano y **antes** de
   desplegar el código que las necesita.
2. **Brevo.** Crea una cuenta gratuita, verifica el correo remitente (puede ser Gmail) y genera una API
   key en *SMTP & API*. Con remitente Gmail algunos correos pueden ir a spam (ADR-0012).
3. **Render.** *New → Blueprint*, conecta el repositorio de GitHub y elige `render.yaml`. Render pedirá
   los valores marcados con `sync: false`:
   - `DATABASE_URL`: conexión **pooled** de la rama `main` de Neon.
   - `URL_PUBLICA_API`: la URL que te asigne Render (p. ej. `https://taxodino-api.onrender.com`).
   - `EMAIL_API_KEY` y `EMAIL_REMITENTE`: los de Brevo.
   - `CORS_ORIGINS`: puede quedar vacío si solo usas la app nativa.

   `JWT_SECRET` lo genera Render. Nunca lo copies a git ni a la app.
4. **Comprobar la IP del cliente (ADR-0011).** En el primer despliegue, revisa en los logs que la última
   dirección de `X-Forwarded-For` sea la del cliente. Si Render agregara más de un proxy, ajusta
   `PROXIES_CONFIABLES`.
5. Abre `https://<tu-servicio>.onrender.com/v1/health`; debe responder `{"estado": "ok", ...}`.

## Cada versión nueva

1. Si la versión trae migraciones: `alembic upgrade head` contra `main` (ver arriba).
2. Si cambió el catálogo: `python -m scripts.seed` contra `main`. Usa `--podar` solo si debe desaparecer
   algún dinosaurio: borra también sus favoritos e interacciones.
3. Merge a `main` y push: Render despliega automáticamente desde `main`.

## El servidor dormido

El plan gratuito **duerme el servicio tras unos 15 minutos sin tráfico**. La primera petición lo despierta
y puede tardar alrededor de un minuto. Neon también suspende el cómputo, con unos segundos de espera extra.

Mitigación:

- **En la app (v0.4.0):** antes de cargar datos se llama a `GET /v1/health` con reintentos y se muestra
  "Despertando servidor…" en lugar de un error. TanStack Query ya reintenta 3 veces.
- **Opcional, ping periódico:** un servicio gratuito de cron (p. ej. cron-job.org) puede llamar a
  `GET /health` cada 14 minutos en el horario en que se espera uso. Un solo servicio despierto 24/7 consume
  unas 720 de las 750 horas mensuales gratuitas de Render; mejor limitarlo a las horas de uso. `/health`
  no toca la base, así que Neon sigue suspendiéndose y no gasta horas de cómputo.

## Respaldos de Neon

- Neon permite **restaurar a un punto en el tiempo** dentro de la ventana de historial de tu plan
  (en el gratuito es corta; revísala en el panel del proyecto).
- **Antes de cada versión**, un respaldo manual de `main`:
  ```powershell
  pg_dump "<conexión directa de main, sin +psycopg>" -Fc -f taxodino-main-AAAA-MM-DD.dump
  ```
  Guárdalo **fuera del repositorio**: contiene datos personales (LFPDPPP). Para restaurar:
  `pg_restore --clean --if-exists -d "<conexión>" archivo.dump`.
- El catálogo se puede reconstruir en cualquier momento desde `data/clean/` con el `seed`. Lo único
  irrecuperable sin respaldo son los datos de las personas usuarias.
