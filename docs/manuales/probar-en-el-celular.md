# Probar la app en el celular (Expo Go)

Para probar la app mientras se desarrolla, el celular necesita llegar a dos cosas: al servidor de Expo
(Metro), que entrega la app, y a la API, que entrega los datos. Esta guía es para Windows y la API corriendo
en tu computadora.

## 1. Encontrar la IP correcta de tu computadora

En PowerShell:

```powershell
ipconfig
```

Busca el bloque del **adaptador de LAN inalámbrica Wi-Fi** (no "Ethernet", "vEthernet", "WSL" ni
"VirtualBox") y toma la **Dirección IPv4**. En una red de casa empieza con uno de estos prefijos, que son
los rangos privados:

| Prefijo | Ejemplo |
|---|---|
| `192.168.` | `192.168.1.34` |
| `10.` | `10.0.0.12` |
| `172.16.` a `172.31.` | `172.20.10.3` |

Si tu IPv4 **no** empieza así (por ejemplo `19.73.10.221`), no estás en una red privada común: puede ser
una red de escuela u oficina que no deja que los dispositivos se vean entre sí. Usa el
[hotspot del celular](#4-si-no-estas-en-una-red-de-casa-hotspot-del-celular).

No uses `169.254.x.x`: significa que el adaptador no obtuvo dirección.

## 2. Levantar la API

La API se corre **desde la carpeta `backend`, con su propio entorno virtual**, no desde la raíz del
proyecto:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- `--host 0.0.0.0` significa "escuchar en todas las interfaces" para que el celular pueda conectarse.
  **No es una dirección para abrir en el navegador.**
- En el navegador de **tu computadora** usa `http://localhost:8000/v1/health`.
- En el navegador del **celular** usa `http://<tu-IPv4>:8000/v1/health`, por ejemplo
  `http://192.168.1.34:8000/v1/health`. Debe responder `{"estado":"ok", ...}`.

### Firewall de Windows

La primera vez, Windows pregunta si Python puede recibir conexiones. Marca **solo "Redes privadas"** y
**nunca "Redes públicas"**: en una red pública (cafetería, aeropuerto) cualquiera podría conectarse a tu
API de desarrollo.

Tu red Wi-Fi de casa debe estar configurada como **privada**: *Configuración → Red e Internet → Wi-Fi → (tu
red) → Tipo de perfil de red → Privada*. Si ya respondiste mal al aviso, corrígelo en *Seguridad de Windows
→ Firewall y protección de red → Permitir una aplicación a través del firewall*: deja marcada solo la
columna "Privada" para Python.

## 3. Arrancar la app

1. Crea `mobile/.env` (Git lo ignora) con tu IPv4, **sin `/v1`**:
   ```
   EXPO_PUBLIC_API_URL=http://192.168.1.34:8000
   ```
2. En otra terminal:
   ```powershell
   cd mobile
   npx expo start
   ```
   Si cambias `.env`, detén Expo y arráncalo de nuevo (las variables se leen al iniciar).
3. En el celular, abre **Expo Go** (versión para el SDK 58) y escanea el código QR.

## 4. Si no estás en una red de casa: hotspot del celular

1. Activa el **punto de acceso / hotspot** del celular.
2. Conecta la computadora a esa red Wi-Fi.
3. Vuelve a correr `ipconfig`: la nueva IPv4 del adaptador Wi-Fi suele empezar con `192.168.` o
   `172.20.10.` (iPhone). Actualiza `mobile/.env`, reinicia la API y Expo.
4. Si Windows marca la red del hotspot como pública, cámbiala a **privada** (paso 2) solo si es tu propio
   celular.

El hotspot usa datos móviles: la app es ligera, pero las imágenes de Wikimedia Commons sí consumen datos.

## 5. Problemas comunes

| Síntoma | Causa probable |
|---|---|
| La app se queda en "Despertando el servidor…" | El celular no llega a la API: revisa la IP, el firewall y que el celular esté en la misma red. |
| `http://<IP>:8000/v1/health` no abre en el celular | Firewall bloqueando Python, red pública o red con aislamiento de dispositivos. |
| Expo Go no encuentra el proyecto | Mismo problema de red; `npx expo start --tunnel` resuelve solo la conexión con Expo, no con la API. |
| La app muestra datos viejos después de cambiar `.env` | Reinicia `npx expo start`. |

Alternativa sin red local: desplegar la API en Render (ver [Despliegue en Render](despliegue.md)) y poner su
URL en `EXPO_PUBLIC_API_URL`.
