# Diagnóstico paso por paso del desarrollo por cable USB. No cambia nada: solo revisa y explica.
#
# Uso:  cd mobile; npm run diagnostico     (o, desde la raíz: .\scripts\diagnostico-usb.ps1)

$ErrorActionPreference = 'Continue'
. (Join-Path $PSScriptRoot 'comun-android.ps1')

$problemas = New-Object System.Collections.Generic.List[string]
function Anotar([string]$problema, [string]$solucion) {
    $problemas.Add("$problema`n     Solución: $solucion")
}

# Pide una URL desde el celular con curl. Devuelve el cuerpo, o $null si falla.
# Nota: muchos teléfonos no traen curl, y el nc de toybox no sirve para esto (conecta, pero no
# devuelve la respuesta), así que sin curl la comprobación desde el celular no es posible.
function Tiene-Curl([string]$adb, [string]$serie) {
    $ruta = & $adb -s $serie shell 'command -v curl' 2>$null
    return [bool]("$ruta".Trim())
}
function Desde-Celular([string]$adb, [string]$serie, [string]$url) {
    $cuerpo = & $adb -s $serie shell "curl -s -m 5 $url" 2>$null
    if ($LASTEXITCODE -eq 0 -and $cuerpo) { return ($cuerpo -join "`n") }
    return $null
}
Write-Host 'Diagnóstico de Taxodino por cable USB' -ForegroundColor White

# --- 1. adb y dispositivo ------------------------------------------------------------------------
Escribir-Paso '1. adb y celular'
$adb = Buscar-Adb
$serie = $null
if (-not $adb) {
    Explicar-Adb-Faltante
    Anotar 'adb no está instalado.' 'Instala Android SDK Platform-Tools (ver arriba).'
} else {
    Escribir-Ok "adb: $adb"
    $version = (& $adb version 2>$null | Select-Object -First 1)
    Escribir-Info $version
    $dispositivos = Leer-Dispositivos $adb
    if ($dispositivos.Colgado) {
        Explicar-AdbColgado
        Anotar 'El servicio de adb está colgado (adb devices no contesta).' 'Corre npm run dev (lo reinicia solo) o adb kill-server, y vuelve a correr el diagnóstico.'
    } elseif ($dispositivos.Autorizados.Count -gt 0) {
        $serie = $dispositivos.Autorizados[0]
        Escribir-Ok "Celular autorizado: $serie"
        if ($dispositivos.Autorizados.Count -gt 1) { Escribir-Aviso "Hay varios; reviso $serie." }
    } else {
        Explicar-Dispositivo $dispositivos
        Anotar 'No hay un celular autorizado.' 'Activa la depuración USB y acepta el aviso en el celular.'
    }
}

# --- 2. Túneles ----------------------------------------------------------------------------------
Escribir-Paso '2. Túneles adb reverse'
if ($serie) {
    & $adb -s $serie reverse --list
    $activos = Tuneles-Activos $adb $serie
    foreach ($puerto in @($PUERTO_METRO, $PUERTO_API)) {
        if ($activos -contains $puerto) { Escribir-Ok "tcp:$puerto -> tcp:$puerto" }
        else {
            Escribir-Error "Falta el túnel tcp:$puerto."
            Anotar "Falta el túnel del puerto $puerto (se pierde al desconectar el cable)." "npm run dev lo crea solo; a mano: adb reverse tcp:$puerto tcp:$puerto"
        }
    }
} else { Escribir-Aviso 'Se omite: no hay celular autorizado.' }

# --- 3. API desde la PC ----------------------------------------------------------------------------
Escribir-Paso '3. API desde la computadora'
if (Api-Responde 3) { Escribir-Ok "http://127.0.0.1:$PUERTO_API/v1/health responde." }
else {
    Escribir-Error "La API no responde en http://127.0.0.1:$PUERTO_API/v1/health"
    Anotar 'La API no está corriendo (o no en 127.0.0.1:8000).' 'npm run dev la arranca; a mano: cd backend; .\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000'
}

# --- 4. API y Metro desde el celular -----------------------------------------------------------------
Escribir-Paso '4. API y Metro desde el celular (adb shell)'
if (-not $serie) { Escribir-Aviso 'Se omite: no hay celular autorizado.' }
elseif (-not (Tiene-Curl $adb $serie)) {
    Escribir-Aviso 'Este celular no tiene curl: no se puede pedir la API desde adb shell.'
    Escribir-Info 'Si los pasos 2 (túneles) y 3 (API desde la PC) están bien, la app debería conectar.'
    Escribir-Info 'La pantalla "Despertando el servidor" muestra en desarrollo la URL que usa la app.'
} else {
    $salud = Desde-Celular $adb $serie "http://127.0.0.1:$PUERTO_API/v1/health"
    if ($salud -match '"estado"\s*:\s*"ok"') { Escribir-Ok "El celular llega a la API por 127.0.0.1:$PUERTO_API." }
    else {
        Escribir-Error "El celular no llega a la API en 127.0.0.1:$PUERTO_API."
        Anotar 'El celular no llega a la API.' 'Revisa los pasos 2 (túnel 8000) y 3 (API corriendo).'
    }
    $porNombre = Desde-Celular $adb $serie "http://localhost:$PUERTO_API/v1/health"
    if ($salud -match '"ok"' -and -not ($porNombre -match '"ok"')) {
        Escribir-Aviso "Con 'localhost' el celular NO llega (resuelve a IPv6 ::1): usa siempre 127.0.0.1."
    }
    $metro = Desde-Celular $adb $serie "http://127.0.0.1:$PUERTO_METRO/status"
    if ($metro -match 'packager-status:running') { Escribir-Ok "El celular llega a Metro por 127.0.0.1:$PUERTO_METRO." }
    else {
        Escribir-Error "El celular no llega a Metro en 127.0.0.1:$PUERTO_METRO."
        Anotar 'El celular no llega a Metro.' 'Arranca con npm run dev (Expo con --localhost) y revisa el túnel 8081.'
    }
}
# --- 5. URL del .env -------------------------------------------------------------------------------
Escribir-Paso '5. URL de la API en mobile/.env'
$url = Leer-UrlEnv
if (Revisar-UrlEnv $url) { Escribir-Ok "EXPO_PUBLIC_API_URL=$url" }
else { Anotar "mobile/.env tiene una URL incorrecta ('$url')." "Usa EXPO_PUBLIC_API_URL=$URL_API_ESPERADA y reinicia Expo (lee .env al arrancar)." }

# --- 6. Puertos ocupados ------------------------------------------------------------------------------
Escribir-Paso '6. Quién usa los puertos 8000 y 8081'
foreach ($puerto in @($PUERTO_API, $PUERTO_METRO)) {
    $procesos = @(Procesos-En-Puerto $puerto)
    if ($procesos.Count -eq 0) { Escribir-Info "Puerto ${puerto}: libre."; continue }
    if ($procesos.Count -gt 1) {
        Escribir-Error "Puerto ${puerto}: lo usan $($procesos.Count) procesos a la vez."
        Anotar "Hay procesos duplicados en el puerto $puerto." 'Ciérralos y usa solo npm run dev (cierra los viejos al arrancar).'
    }
    foreach ($p in $procesos) {
        Escribir-Info "Puerto ${puerto}: $($p.Nombre) (PID $($p.Pid)) en $($p.Direcciones)"
        Escribir-Info "  $($p.Comando)"
        if ($puerto -eq $PUERTO_API -and (Es-Uvicorn $p) -and -not (Es-UvicornDelVenv $p)) {
            Escribir-Error 'Es un uvicorn que NO es el del entorno del backend (backend\.venv).'
            Anotar 'La API corre con un Python o uvicorn global.' "Ciérralo y usa npm run dev, que usa $PythonVenv."
        }
        if ($puerto -eq $PUERTO_API -and -not (Es-Uvicorn $p)) {
            Anotar "El puerto 8000 lo usa $($p.Nombre), que no es la API." 'Ciérralo (Administrador de tareas) o cambia de puerto.'
        }
        if ($puerto -eq $PUERTO_METRO -and -not (Es-Metro $p)) {
            Anotar "El puerto 8081 lo usa $($p.Nombre), que no es Metro." 'Ciérralo (Administrador de tareas) y vuelve a correr npm run dev.'
        }
    }
}

# --- 7. Log de Expo -----------------------------------------------------------------------------------
Escribir-Paso "7. Log de Expo ($LogExpo)"
if (-not (Test-Path $LogExpo)) { Escribir-Info 'No hay log todavía (se crea con npm run dev).' }
else {
    Escribir-Info "Última escritura: $((Get-Item $LogExpo).LastWriteTime)"
    $problemaExpo = Buscar-ProblemaExpo
    if ($problemaExpo) {
        Explicar-ProblemaExpo $problemaExpo
        Anotar $problemaExpo.Problema $problemaExpo.QueHacer
    } else { Escribir-Ok 'Sin preguntas ni errores de Expo en el log.' }
    Mostrar-LogExpo 10
}

# --- Resumen -------------------------------------------------------------------------------------
Write-Host ''
if ($problemas.Count -eq 0) {
    Write-Host 'Todo en orden. Si la app sigue sin cargar, recárgala (tecla r en la ventana de Expo).' -ForegroundColor Green
    exit 0
}
Write-Host "Se encontraron $($problemas.Count) problema(s):" -ForegroundColor Red
$n = 1
foreach ($p in $problemas) { Write-Host "  $n. $p"; $n++ }
exit 1
