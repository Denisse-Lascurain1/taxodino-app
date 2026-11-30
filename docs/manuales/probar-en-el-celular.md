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
5. Abre **Expo** en otra ventana («Taxodino · Expo») con `--android --localhost --port 8081`, guarda su
   salida en **`mobile/.expo-dev.log`** (Git lo ignora) y espera a que
   `http://127.0.0.1:8081/status` responda `packager-status:running` (no depende del primer bundle).
6. Crea `adb reverse tcp:8081` y `tcp:8000`, lo confirma con `adb reverse --list` y abre la app en Expo Go.
7. Se queda **vigilando el cable**: si lo desconectas y lo vuelves a conectar, recrea los dos túneles y
   abre la app solo.
8. Con **Ctrl+C** en esa terminal cierra la API y Metro, para que no queden puertos ocupados.

Teclas en la terminal de `npm run dev`: **`r`** recarga la app en el celular y **`l`** muestra las últimas
líneas del log de Expo. (La ventana de Expo no acepta teclas: su salida va al log.)

**Preguntas de Expo.** Como su salida va al log, Expo no se queda esperando una respuesta: termina con un
mensaje, y el script lo reconoce y te dice qué contestar:

| Expo pregunta… | Qué contestar / hacer |
|---|---|
| Si usa otro puerto porque el 8081 está ocupado | **No.** Cierra el otro Metro (el diagnóstico, paso 6, dice cuál) y vuelve a correr `npm run dev`. |
| Si actualiza o instala Expo Go | **Sí:** actualiza Expo Go desde Play Store (versión para el SDK 58). |
| Que inicies sesión en Expo | En otra terminal, `cd mobile; npx expo login`, y vuelve a correr `npm run dev`. |

**Si Metro no queda listo** en 3 minutos (o la ventana de Expo se cierra), el script **no cierra nada sin
avisar**: muestra las últimas líneas del log y pregunta: `e` esperar 2 minutos más, `r` reiniciar Expo,
`c` continuar igual o `s` salir (y entonces sí cierra la API y Expo). Lo mismo si se cierra una de las dos
ventanas mientras trabajas.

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
7. El log de Expo (`mobile/.expo-dev.log`): si Expo preguntó algo o terminó con un error, y sus últimas
   líneas.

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

Los que pasaron de verdad al correr la app por cable USB, y cómo quedan resueltos.

| # | Qué pasó | Causa | Solución |
|---|---|---|---|
| 1 | La API no arrancaba: `ModuleNotFoundError: No module named 'pydantic_settings'`. | Se corrió el `uvicorn` global (instalado fuera del proyecto) en lugar del de `backend\.venv`, que es el que tiene las dependencias. | `npm run dev` arranca la API con `backend\.venv\Scripts\python.exe -m uvicorn`, nunca el global. El diagnóstico (paso 6) avisa si el uvicorn del puerto 8000 no es el del entorno. |
| 2 | Expo Go no abría la app. | Un Metro viejo seguía ocupando el puerto 8081; Expo se cambió solo al 8082, pero `adb reverse` solo cubría el 8081. | `npm run dev` cierra el Metro (o uvicorn) viejo antes de arrancar y dice cuál era. Si Expo aun así pregunta por otro puerto, el script lo detecta en el log y dice qué contestar: **no** cambiar de puerto. |
| 3 | Expo Go fallaba con «Failed to download remote update». | Expo anunciaba la app por la IP de la red (`exp://19.73.10.212:8081`), que el celular no alcanza por el cable. | Expo se arranca con `--localhost`: anuncia `exp://127.0.0.1:8081`, que llega a la computadora por el túnel. |
| 4 | El navegador del celular decía «conexión rechazada» en `127.0.0.1:8000`, aunque el túnel se había creado. | `expo start --android` borra los `adb reverse` al abrir la app, y con ellos el del puerto 8000. | `npm run dev` crea los dos túneles cuando Metro ya está listo, los confirma con `adb reverse --list` y, mientras corre, los revisa cada 10 s: si falta uno, lo vuelve a crear y lo avisa. |
| 5 | La app se quedaba en «Despertando el servidor…» con `EXPO_PUBLIC_API_URL=http://localhost:8000`. | En el celular `localhost` resuelve a IPv6 (`::1`) y el túnel de adb solo cubre IPv4. Con `http://127.0.0.1:8000` funcionó. | `mobile/.env` siempre con `EXPO_PUBLIC_API_URL=http://127.0.0.1:8000`. `npm run dev` y el diagnóstico avisan si el `.env` usa `localhost`, y en desarrollo la pantalla «Despertando el servidor» muestra la URL que usa la app. |
| 6 | Al desconectar el cable, todo dejaba de funcionar. | Al desconectar el celular se borran los dos `adb reverse`. | El vigilante de `npm run dev` espera la reconexión (`adb wait-for-device`), recrea los dos túneles y vuelve a abrir la app. |
| 7 | `npm run dev` y el diagnóstico se quedaban quietos después de «adb». | El servicio de adb de la computadora (`adb.exe`, puerto 5037) estaba colgado: escuchaba pero no contestaba. | Los scripts le dan 15 s: `npm run dev` lo reinicia solo y el diagnóstico lo indica. A mano: `adb kill-server` (o cerrar `adb.exe` en el Administrador de tareas). |
| 8 | `npm run dev` decía «Metro no quedó listo en 3 minutos» y cerraba la API, aunque la app sí se abría. | PowerShell 5.1 recibía la respuesta de `/status` de Metro como bytes (Metro no manda un tipo de texto), y la comparación con `packager-status:running` nunca coincidía. | Corregido: la respuesta se decodifica. Además la salida de Expo queda en `mobile/.expo-dev.log` y, si Metro no queda listo, el script muestra el log y pregunta antes de cerrar nada. |
| 9 | Después de suspender la laptop con `npm run dev` corriendo, nada respondía. | Al suspenderse, la API, Metro y los túneles quedan rotos. | Cerrar con **Ctrl+C** y volver a correr `npm run dev`. El vigilante detecta que la computadora estuvo suspendida y lo recuerda. |

## Problemas posibles

No pasaron, pero `npm run dev` y el diagnóstico los reconocen:

| Síntoma | Causa | Solución |
|---|---|---|
| `adb devices` no muestra el celular, o dice `unauthorized` (celular no autorizado). | Depuración USB apagada, cable solo de carga o el aviso «¿Permitir la depuración por USB?» sin aceptar. | Desbloquear el celular y aceptar el aviso (marca «Permitir siempre»). Si no aparece: en Opciones de desarrollador, «Revocar autorizaciones de depuración USB», y desconectar y reconectar el cable. |
| Expo pide actualizar Expo Go o iniciar sesión. | Expo Go no es la versión del SDK 58, o Expo pide una cuenta. | El script lo detecta en el log: actualizar Expo Go desde Play Store, o `cd mobile; npx expo login`. |

Además: si cambias `mobile/.env`, **reinicia Expo** (Ctrl+C y `npm run dev` otra vez); Expo solo lo lee al
arrancar.

Alternativa sin computadora: desplegar la API en Render (ver [Despliegue en Render](despliegue.md)) y poner
su URL en `EXPO_PUBLIC_API_URL`.
