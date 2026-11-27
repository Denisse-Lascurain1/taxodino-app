# Probar la app en el celular

Para probar la app mientras se desarrolla, el celular necesita llegar a dos cosas de tu computadora:
**Metro** (puerto 8081), que entrega la app a Expo Go, y la **API** (puerto 8000), que entrega los datos.

| Método | Cuándo usarlo | `EXPO_PUBLIC_API_URL` |
|---|---|---|
| **Cable USB con `npm run dev`** (principal) | Siempre que puedas | `http://127.0.0.1:8000` |
| Emulador de Android | Sin celular a mano | `http://10.0.2.2:8000` |
| Wi-Fi (secundario) | Sin cable y en una red de casa | `http://<tu-IPv4>:8000` |

`EXPO_PUBLIC_API_URL` va en `mobile/.env` (Git lo ignora; hay un ejemplo en `mobile/.env.example`), siempre
**sin `/v1`**. Expo lo lee al arrancar: si lo cambias, reinicia Expo.

!!! warning "Con cable USB, siempre `127.0.0.1`, nunca `localhost`"
    En algunos celulares `localhost` resuelve a IPv6 (`::1`) y el túnel de `adb reverse` solo cubre IPv4:
    la app se queda en «Despertando el servidor…» aunque todo lo demás esté bien.

## 1. Cable USB: `npm run dev` (método principal)

### Una sola vez: activar la depuración USB

1. En el celular: **Ajustes → Acerca del teléfono** → toca **7 veces "Número de compilación"** para activar
   las Opciones de desarrollador. En algunos modelos está en *Información de software*.
2. **Ajustes → Sistema → Opciones de desarrollador** → activa **"Depuración por USB"**.
3. Conecta el cable. Debe ser **de datos**, no solo de carga. Elige "Transferencia de archivos" si el celular
   pregunta.
4. Acepta el aviso **"¿Permitir la depuración por USB?"** y marca "Permitir siempre desde esta computadora".

`adb` viene con Android Studio (*SDK Manager → SDK Tools → Android SDK Platform-Tools*) y queda en
`%LOCALAPPDATA%\Android\Sdk\platform-tools`.

También una sola vez: el entorno del backend (`backend\.venv`, ver el README) y `mobile/.env` copiado de
`mobile/.env.example` (con `EXPO_PUBLIC_API_URL=http://127.0.0.1:8000`).

### Cada vez: un solo comando

```powershell
cd mobile
npm run dev
```

El script (`scripts/dev-usb.ps1`):

1. Busca `adb` y comprueba que haya un celular **autorizado**; si no, explica qué hacer.
2. Revisa `mobile/.env` y avisa si usa `localhost`, termina en `/v1` o tiene otra URL.
3. Revisa los puertos 8000 y 8081: si quedó un uvicorn o un Metro viejo, lo cierra y dice cuál era. Si los
   ocupa otro programa, no lo toca y te lo dice.
4. Abre la **API** en otra ventana («Taxodino · API») con el Python de `backend\.venv` (nunca el uvicorn
   global), en `127.0.0.1:8000`, y espera a que `/v1/health` responda.
5. Abre **Expo** en otra ventana («Taxodino · Expo») con `--android --localhost --port 8081` y espera a que
   Metro esté listo.
6. Crea `adb reverse tcp:8081` y `tcp:8000`, lo confirma con `adb reverse --list` y abre la app en Expo Go.
7. Se queda **vigilando el cable**: si lo desconectas y lo vuelves a conectar, recrea los dos túneles y
   abre la app solo.
8. Con **Ctrl+C** en esa terminal cierra la API y Metro, para que no queden puertos ocupados.

Para recargar la app, usa la ventana «Taxodino · Expo» (tecla `r`).

En desarrollo, la pantalla «Despertando el servidor» muestra abajo la **URL de la API** que está usando la
app: si no es `http://127.0.0.1:8000`, el `.env` está mal o Expo no se reinició después de cambiarlo.

### Si algo falla: `npm run diagnostico`

```powershell
cd mobile
npm run diagnostico
```

No cambia nada; revisa paso por paso y al final lista qué falla y cómo arreglarlo:

1. `adb` y el celular (autorizado, sin autorizar u *offline*).
2. Los túneles `adb reverse` de los puertos 8081 y 8000.
3. La API desde la computadora (`http://127.0.0.1:8000/v1/health`).
4. La API y Metro desde el celular con `adb shell` (solo si el celular tiene `curl`; muchos no lo traen, y
   entonces lo dice y te remite a la URL de la pantalla «Despertando el servidor»).
5. La URL de `mobile/.env`.
6. Quién ocupa los puertos 8000 y 8081 (procesos duplicados, un uvicorn que no es el de `backend\.venv`,
   otro programa).

## 2. Emulador de Android (alternativa)

En el emulador de Android Studio, `10.0.2.2` es tu computadora. No hace falta `adb reverse` para la API.

1. API desde `backend`: `.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
2. `mobile/.env` con `EXPO_PUBLIC_API_URL=http://10.0.2.2:8000`.
3. Abre el emulador y luego `cd mobile; npm run android`.

## 3. Por Wi-Fi (secundario)

Solo si no tienes cable y estás en una red de casa. El celular y la computadora deben estar en la **misma
red**.

### Encontrar la IP correcta

```powershell
ipconfig
```

Busca el bloque del **adaptador de LAN inalámbrica Wi-Fi** (no "Ethernet", "vEthernet", "WSL" ni
"VirtualBox") y toma la **Dirección IPv4**. En una red de casa empieza con uno de los prefijos privados:
`192.168.`, `10.` o `172.16.` a `172.31.`. Si no empieza así (por ejemplo `19.73.10.221`), es una red de
escuela u oficina que probablemente no deja que los dispositivos se vean entre sí: usa el cable USB o el
hotspot de tu celular. No uses `169.254.x.x`: significa que el adaptador no obtuvo dirección.

### API visible en la red

```powershell
cd backend
.\.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

`0.0.0.0` significa "escuchar en todas las interfaces"; **no es una dirección para el navegador**. En el
celular abre `http://<tu-IPv4>:8000/v1/health` para comprobarla.

**Firewall de Windows:** cuando pregunte por Python, permite **solo "Redes privadas"**, nunca "Redes
públicas". Tu Wi-Fi de casa debe estar como red privada (*Configuración → Red e Internet → Wi-Fi → tu red →
Tipo de perfil de red*). Para corregir un permiso: *Seguridad de Windows → Firewall y protección de red →
Permitir una aplicación a través del firewall*.

**Hotspot:** si no estás en una red de casa, activa el punto de acceso del celular, conecta la computadora a
esa red y vuelve a buscar la IPv4 con `ipconfig`. El hotspot consume datos móviles (las imágenes de Commons
sobre todo).

Luego `mobile/.env` con `EXPO_PUBLIC_API_URL=http://<tu-IPv4>:8000`, `npx expo start` y escanea el QR con
Expo Go.

## Problemas conocidos

Los seis problemas que aparecieron al correr la app por cable USB, y cómo quedan resueltos.

| # | Síntoma | Causa | Solución |
|---|---|---|---|
| 1 | La app se queda en «Despertando el servidor…» aunque la API responde en la computadora. | `mobile/.env` usaba `http://localhost:8000`; en el celular `localhost` resolvía a IPv6 (`::1`) y el túnel de `adb reverse` solo cubre IPv4. | Usar siempre `EXPO_PUBLIC_API_URL=http://127.0.0.1:8000` y reiniciar Expo. `npm run dev` y `npm run diagnostico` avisan si el `.env` usa `localhost`; la pantalla de espera muestra la URL en desarrollo. |
| 2 | Al arrancar, «el puerto 8000 (u 8081) ya está en uso», o la app habla con una API vieja. | Quedaron un uvicorn o un Metro de una sesión anterior (o dos a la vez). | `npm run dev` cierra el uvicorn o Metro viejo al arrancar y dice cuál era; Ctrl+C cierra los dos al terminar. El diagnóstico (paso 6) muestra quién ocupa cada puerto. |
| 3 | La API arranca pero falla al importar dependencias o usa otra configuración. | Se corrió el `uvicorn` global (o el de otro proyecto) en vez del de `backend\.venv`. | `npm run dev` arranca la API con `backend\.venv\Scripts\python.exe -m uvicorn`. El diagnóstico avisa si el uvicorn del puerto 8000 no es el del entorno. |
| 4 | Funcionaba y dejó de funcionar al desconectar y reconectar el cable. | `adb reverse` se pierde al desconectar el celular. | El vigilante de `npm run dev` espera la reconexión (`adb wait-for-device`), recrea los dos túneles y abre la app. A mano: `adb reverse tcp:8081 tcp:8081` y `adb reverse tcp:8000 tcp:8000`. |
| 5 | Expo Go no carga la app («Could not connect to development server») o se queda en blanco. | Faltaba el túnel del puerto 8081, o Metro anunciaba la IP de la red en vez de `127.0.0.1`. | `npm run dev` arranca Expo con `--localhost --port 8081` y crea los túneles cuando Metro ya está listo; luego los confirma con `adb reverse --list`. El diagnóstico (paso 2) dice qué túnel falta. |
| 6 | `adb devices` no muestra el celular, o lo muestra como `unauthorized`. | Depuración USB apagada, cable solo de carga o el aviso de autorización sin aceptar. | `npm run dev` y el diagnóstico (paso 1) lo detectan y explican qué hacer: aceptar el aviso en el celular o, si no aparece, «Revocar autorizaciones de depuración USB» y reconectar. |

Además: si cambias `mobile/.env`, **reinicia Expo** (Ctrl+C y `npm run dev` otra vez); Expo solo lo lee al
arrancar.

Alternativa sin computadora: desplegar la API en Render (ver [Despliegue en Render](despliegue.md)) y poner
su URL en `EXPO_PUBLIC_API_URL`.
