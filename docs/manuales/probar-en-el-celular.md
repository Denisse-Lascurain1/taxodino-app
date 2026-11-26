# Probar la app en el celular

Para probar la app mientras se desarrolla, el celular necesita llegar a dos cosas de tu computadora:
**Metro** (puerto 8081), que entrega la app a Expo Go, y la **API** (puerto 8000), que entrega los datos.
Hay tres formas; la primera es la recomendada.

| Método | Cuándo usarlo | `EXPO_PUBLIC_API_URL` | API con |
|---|---|---|---|
| **Cable USB** (principal) | Siempre que puedas | `http://localhost:8000` | `--host 127.0.0.1` |
| Emulador de Android | Sin celular a mano | `http://10.0.2.2:8000` | `--host 127.0.0.1` |
| Wi-Fi (secundario) | Sin cable y en una red de casa | `http://<tu-IPv4>:8000` | `--host 0.0.0.0` |

`EXPO_PUBLIC_API_URL` va en `mobile/.env` (Git lo ignora; hay un ejemplo en `mobile/.env.example`), siempre
**sin `/v1`**. Expo lo lee al arrancar: si lo cambias, reinicia Expo.

## 1. Cable USB con `adb reverse` (método principal)

`adb reverse` hace que, en el celular, `localhost:8000` y `localhost:8081` sean los puertos de tu
computadora a través del cable. No importa la red Wi-Fi, no hace falta abrir el firewall y la API no queda
expuesta a la red.

### Una sola vez: activar la depuración USB

1. En el celular: **Ajustes → Acerca del teléfono** → toca **7 veces "Número de compilación"** para activar
   las Opciones de desarrollador. En algunos modelos está en *Información de software*.
2. **Ajustes → Sistema → Opciones de desarrollador** → activa **"Depuración por USB"**.
3. Conecta el cable. Debe ser **de datos**, no solo de carga. Elige "Transferencia de archivos" si el celular
   pregunta.
4. Acepta el aviso **"¿Permitir la depuración por USB?"** y marca "Permitir siempre desde esta computadora".

`adb` viene con Android Studio (*SDK Manager → SDK Tools → Android SDK Platform-Tools*) y queda en
`%LOCALAPPDATA%\Android\Sdk\platform-tools`. Para comprobar la conexión: `adb devices` debe decir `device`,
no `unauthorized`.

### Cada vez

1. **API**, en una terminal. Se corre **desde `backend`**, con su propio entorno, y solo en la computadora
   (`127.0.0.1`):
   ```powershell
   cd backend
   .\.venv\Scripts\Activate.ps1
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   En el navegador de la computadora puedes comprobarla en `http://localhost:8000/v1/health`.
2. `mobile/.env` con:
   ```
   EXPO_PUBLIC_API_URL=http://localhost:8000
   ```
3. **App**, en otra terminal:
   ```powershell
   cd mobile
   npm run android:usb
   ```
   El script (`mobile/scripts/android-usb.ps1`) busca `adb`, verifica que el celular esté autorizado
   (si no, explica qué hacer), hace `adb reverse` de los puertos 8000 y 8081, avisa si la API no responde o
   si `.env` no apunta a `localhost:8000`, y arranca `npx expo start --android`, que abre la app en Expo Go.

Si desconectas el cable, `adb reverse` se pierde: vuelve a correr `npm run android:usb`.

## 2. Emulador de Android (alternativa)

En el emulador de Android Studio, `10.0.2.2` es tu computadora. No hace falta `adb reverse` para la API.

1. API igual que arriba (`--host 127.0.0.1`).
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
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000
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

## Problemas comunes

| Síntoma | Causa probable |
|---|---|
| `npm run android:usb` dice que no hay celular | Depuración USB apagada, cable solo de carga o aviso de autorización sin aceptar. |
| `adb devices` dice `unauthorized` | Desbloquea el celular y acepta el aviso; si no aparece, en Opciones de desarrollador usa "Revocar autorizaciones de depuración USB" y reconecta. |
| La app se queda en "Despertando el servidor…" | La API no está corriendo, o `EXPO_PUBLIC_API_URL` no coincide con el método (USB: `localhost:8000`). |
| Funcionaba y dejó de funcionar al reconectar el cable | `adb reverse` se pierde al desconectar: vuelve a correr el script. |
| Cambié `.env` y la app sigue usando la URL vieja | Reinicia Expo. |

Alternativa sin computadora: desplegar la API en Render (ver [Despliegue en Render](despliegue.md)) y poner
su URL en `EXPO_PUBLIC_API_URL`.
