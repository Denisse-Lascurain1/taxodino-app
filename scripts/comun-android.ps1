# Funciones compartidas por dev-usb.ps1 y diagnostico-usb.ps1 (se cargan con ". .\comun-android.ps1").
# Compatible con Windows PowerShell 5.1.

$script:Raiz = Split-Path $PSScriptRoot -Parent
$script:Backend = Join-Path $script:Raiz 'backend'
$script:Mobile = Join-Path $script:Raiz 'mobile'
$script:PythonVenv = Join-Path $script:Backend '.venv\Scripts\python.exe'
$script:PUERTO_API = 8000
$script:PUERTO_METRO = 8081
$script:URL_API_ESPERADA = "http://127.0.0.1:$($script:PUERTO_API)"

function Escribir-Paso([string]$texto) { Write-Host "`n> $texto" -ForegroundColor Cyan }
function Escribir-Ok([string]$texto) { Write-Host "  OK $texto" -ForegroundColor Green }
function Escribir-Aviso([string]$texto) { Write-Host "  !  $texto" -ForegroundColor Yellow }
function Escribir-Error([string]$texto) { Write-Host "  x  $texto" -ForegroundColor Red }
function Escribir-Info([string]$texto) { Write-Host "     $texto" }

# --- adb y dispositivo ---------------------------------------------------------------------------

function Buscar-Adb {
    $enSdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
    if (Test-Path $enSdk) { return $enSdk }
    $enPath = Get-Command adb -ErrorAction SilentlyContinue
    if ($enPath) { return $enPath.Source }
    return $null
}

function Explicar-Adb-Faltante {
    Escribir-Error 'No se encontró adb (Android SDK Platform-Tools).'
    Escribir-Info 'Instálalo desde Android Studio: SDK Manager > SDK Tools > "Android SDK Platform-Tools",'
    Escribir-Info 'o descárgalo de https://developer.android.com/tools/releases/platform-tools'
    Escribir-Info "Se busca en $env:LOCALAPPDATA\Android\Sdk\platform-tools y en el PATH."
}

# Devuelve un objeto con Autorizados (series), SinAutorizar, Desconectados (offline) y Colgado.
# A veces el servicio de adb (adb.exe en el puerto 5037) se cuelga: escucha pero no contesta, y
# "adb devices" se queda esperando para siempre. Por eso se corre con un límite de tiempo.
function Leer-Dispositivos([string]$adb, [int]$segundos = 15) {
    $tarea = Start-Job -ScriptBlock { param($a) & $a start-server 2>$null | Out-Null; & $a devices 2>$null } -ArgumentList $adb
    $colgado = -not (Wait-Job $tarea -Timeout $segundos)
    $lineas = if ($colgado) { @() } else { @(Receive-Job $tarea | Select-Object -Skip 1 | Where-Object { "$_".Trim() -ne '' }) }
    Remove-Job $tarea -Force -ErrorAction SilentlyContinue
    [pscustomobject]@{
        Colgado      = $colgado
        Autorizados  = @($lineas | Where-Object { $_ -match '\tdevice$' } | ForEach-Object { ($_ -split '\t')[0] })
        SinAutorizar = @($lineas | Where-Object { $_ -match '\tunauthorized$' } | ForEach-Object { ($_ -split '\t')[0] })
        Desconectados = @($lineas | Where-Object { $_ -match '\toffline$' } | ForEach-Object { ($_ -split '\t')[0] })
    }
}

# Cierra todos los adb.exe (el servicio colgado y los clientes que esperan) y arranca uno nuevo.
function Reiniciar-Adb([string]$adb) {
    Get-Process adb -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
    return (Leer-Dispositivos $adb)
}

function Explicar-AdbColgado {
    Escribir-Error 'adb no responde: su servicio (adb.exe, puerto 5037) se colgó.'
    Escribir-Info 'Pasa a veces tras cerrar Expo o desconectar el cable. npm run dev lo reinicia solo;'
    Escribir-Info 'a mano: adb kill-server (o cierra "adb.exe" en el Administrador de tareas) y vuelve a intentar.'
}

function Explicar-Dispositivo($dispositivos) {
    if ($dispositivos.SinAutorizar.Count -gt 0) {
        Escribir-Error 'El celular está conectado pero no autorizó esta computadora.'
        Escribir-Info 'Desbloquéalo y acepta el aviso "¿Permitir la depuración por USB?"'
        Escribir-Info '(marca "Permitir siempre desde esta computadora"). Si no aparece: en Opciones de'
        Escribir-Info 'desarrollador toca "Revocar autorizaciones de depuración USB" y desconecta y reconecta el cable.'
    } elseif ($dispositivos.Desconectados.Count -gt 0) {
        Escribir-Error 'adb ve el celular como "offline".'
        Escribir-Info 'Desconecta y reconecta el cable. Si sigue igual: adb kill-server y vuelve a intentar.'
    } else {
        Escribir-Error 'No hay ningún celular con depuración USB conectado.'
        Escribir-Info '1. Ajustes > Acerca del teléfono > toca 7 veces "Número de compilación".'
        Escribir-Info '2. Ajustes > Sistema > Opciones de desarrollador > activa "Depuración por USB".'
        Escribir-Info '3. Conecta un cable de DATOS (no solo de carga) y elige "Transferencia de archivos".'
        Escribir-Info '4. Acepta el aviso "¿Permitir la depuración por USB?" en el celular.'
    }
}

# --- .env de la app ------------------------------------------------------------------------------

function Leer-UrlEnv {
    $archivo = Join-Path $script:Mobile '.env'
    if (-not (Test-Path $archivo)) { return $null }
    $linea = Get-Content $archivo | Where-Object { $_ -match '^\s*EXPO_PUBLIC_API_URL\s*=' } | Select-Object -First 1
    if (-not $linea) { return $null }
    return ($linea -split '=', 2)[1].Trim().Trim('"').Trim("'")
}

# Devuelve $true si la URL es la correcta para el cable USB; si no, explica el problema.
function Revisar-UrlEnv([string]$url) {
    if (-not $url) {
        Escribir-Error 'mobile/.env no existe o no tiene EXPO_PUBLIC_API_URL.'
        Escribir-Info "Créalo (o copia mobile/.env.example) con: EXPO_PUBLIC_API_URL=$($script:URL_API_ESPERADA)"
        return $false
    }
    if ($url -match 'localhost') {
        Escribir-Error "mobile/.env usa '$url'."
        Escribir-Info "En el celular 'localhost' puede resolver a IPv6 (::1), y el túnel de adb solo cubre IPv4."
        Escribir-Info "Cámbialo a: EXPO_PUBLIC_API_URL=$($script:URL_API_ESPERADA)"
        return $false
    }
    if ($url.TrimEnd('/') -match '/v1$') {
        Escribir-Error "mobile/.env termina en /v1 ('$url'); la app ya lo agrega."
        Escribir-Info "Cámbialo a: EXPO_PUBLIC_API_URL=$($script:URL_API_ESPERADA)"
        return $false
    }
    if ($url.TrimEnd('/') -ne $script:URL_API_ESPERADA) {
        Escribir-Aviso "mobile/.env usa '$url'; con cable USB debe ser $($script:URL_API_ESPERADA)."
        Escribir-Info '(Otras URL solo sirven para el emulador o para Wi-Fi.)'
        return $false
    }
    return $true
}

# --- Puertos -------------------------------------------------------------------------------------

# Procesos que escuchan en un puerto: PID, nombre y línea de comandos.
function Procesos-En-Puerto([int]$puerto) {
    $conexiones = Get-NetTCPConnection -LocalPort $puerto -State Listen -ErrorAction SilentlyContinue
    $ids = @($conexiones | Select-Object -ExpandProperty OwningProcess -Unique | Where-Object { $_ -gt 0 })
    foreach ($id in $ids) {
        $info = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
        $padre = if ($info) { Get-CimInstance Win32_Process -Filter "ProcessId=$($info.ParentProcessId)" -ErrorAction SilentlyContinue } else { $null }
        [pscustomobject]@{
            Pid      = $id
            RutaPadre = if ($padre) { $padre.ExecutablePath } else { '' }
            Nombre   = if ($info) { $info.Name } else { '(desconocido)' }
            Comando  = if ($info) { $info.CommandLine } else { '' }
            Ruta     = if ($info) { $info.ExecutablePath } else { '' }
            Direcciones = (@($conexiones | Where-Object { $_.OwningProcess -eq $id } | ForEach-Object { $_.LocalAddress }) -join ', ')
        }
    }
}

function Es-Uvicorn($p) { return ($p.Nombre -match '^python' -and $p.Comando -match 'uvicorn') }
function Es-Metro($p) { return ($p.Nombre -match '^node' -and $p.Comando -match 'expo|metro|react-native') }
# En Windows, backend\.venv\Scripts\python.exe (y uvicorn.exe) son lanzadores que ejecutan el Python
# de la instalación base: el proceso que escucha aparece como el Python global. Se reconoce el del
# entorno por su línea de comandos o por su proceso padre.
function Es-UvicornDelVenv($p) {
    if (-not (Es-Uvicorn $p)) { return $false }
    $carpetaVenv = Join-Path $script:Backend '.venv'
    return ($p.Comando -like "*$carpetaVenv*") -or ($p.RutaPadre -and $p.RutaPadre.StartsWith($carpetaVenv, [StringComparison]::OrdinalIgnoreCase)) -or ($p.Ruta -and $p.Ruta.StartsWith($carpetaVenv, [StringComparison]::OrdinalIgnoreCase))
}

function Detener-Arbol([int]$processId) {
    & taskkill.exe /PID $processId /T /F 2>$null | Out-Null
}

# --- Túneles adb reverse -------------------------------------------------------------------------

function Crear-Tuneles([string]$adb, [string]$serie) {
    foreach ($puerto in @($script:PUERTO_METRO, $script:PUERTO_API)) {
        & $adb -s $serie reverse "tcp:$puerto" "tcp:$puerto" 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) { return $false }
    }
    return $true
}

function Tuneles-Activos([string]$adb, [string]$serie) {
    $lista = & $adb -s $serie reverse --list 2>$null
    $activos = @()
    foreach ($puerto in @($script:PUERTO_METRO, $script:PUERTO_API)) {
        if ($lista -match "tcp:$puerto\s+tcp:$puerto") { $activos += $puerto }
    }
    return , $activos
}

# --- Comprobaciones HTTP -------------------------------------------------------------------------

function Api-Responde([int]$segundos = 3) {
    try {
        $r = Invoke-RestMethod "http://127.0.0.1:$($script:PUERTO_API)/v1/health" -TimeoutSec $segundos
        return ($r.estado -eq 'ok')
    } catch { return $false }
}

# GET /status responde "packager-status:running" en cuanto Metro escucha (no espera al primer bundle).
# Ojo: Metro no manda Content-Type de texto, así que en PowerShell 5.1 Invoke-WebRequest entrega
# .Content como bytes; hay que decodificarlo antes de comparar.
function Metro-Listo([int]$segundos = 3) {
    try {
        $r = Invoke-WebRequest "http://127.0.0.1:$($script:PUERTO_METRO)/status" -TimeoutSec $segundos -UseBasicParsing
        $texto = if ($r.Content -is [byte[]]) { [Text.Encoding]::UTF8.GetString($r.Content) } else { [string]$r.Content }
        return ($texto -match 'packager-status:running')
    } catch { return $false }
}

# Pide a Metro que recargue la app en el celular (lo mismo que la tecla r de Expo).
function Recargar-App {
    try {
        Invoke-WebRequest "http://127.0.0.1:$($script:PUERTO_METRO)/reload" -Method Post -TimeoutSec 3 -UseBasicParsing | Out-Null
        return $true
    } catch { return $false }
}

# --- Log de Expo ---------------------------------------------------------------------------------
# dev-usb.ps1 guarda la salida de la ventana de Expo aquí (Git lo ignora). Como la salida va a un
# archivo, Expo corre en modo no interactivo: en vez de quedarse esperando una respuesta, termina con
# un "CommandError" que explica qué necesitaba. Buscar-ProblemaExpo lo traduce a qué hacer.

$script:LogExpo = Join-Path $script:Mobile '.expo-dev.log'

function Leer-LogExpo([int]$lineas = 25) {
    if (-not (Test-Path $script:LogExpo)) { return @() }
    # Se filtra el ruido (avisos de color de Node, envoltorio de errores de PowerShell) antes de recortar.
    return @(Get-Content $script:LogExpo -Tail ($lineas * 4 + 40) -ErrorAction SilentlyContinue |
        Where-Object { $_ -notmatch "NO_COLOR|trace-warnings|^\s*\+ |CategoryInfo|FullyQualifiedErrorId|npx\.ps1|^\s*~+\s*$" } |
        Select-Object -Last $lineas)
}

function Mostrar-LogExpo([int]$lineas = 25) {
    Write-Host "  --- Últimas líneas de $($script:LogExpo) ---" -ForegroundColor DarkGray
    $texto = Leer-LogExpo $lineas
    if ($texto.Count -eq 0) { Escribir-Info '(el log está vacío)' }
    foreach ($l in $texto) { Write-Host "  | $l" -ForegroundColor DarkGray }
    Write-Host '  ---' -ForegroundColor DarkGray
}

# Devuelve @{ Problema; QueHacer; Linea } si el log muestra que Expo necesitaba una respuesta o falló.
function Buscar-ProblemaExpo {
    $texto = Leer-LogExpo 200
    $reglas = @(
        @{ Patron = 'Port \d+ is (unavailable|being used|running)'
           Problema = "Expo dice que el puerto $($script:PUERTO_METRO) está ocupado y pregunta si usa otro."
           QueHacer = "Contesta NO: la app espera Metro en $($script:PUERTO_METRO). Cierra el otro Metro/Expo (npm run diagnostico, paso 6, dice cuál es) y vuelve a correr npm run dev." },
        @{ Patron = '(?i)expo go.*(outdated|upgrade|update|newer|install|not compatible|incompatible)|(outdated|upgrade|newer|incompatible).*expo go'
           Problema = 'Expo pregunta si actualiza (o instala) Expo Go en el celular.'
           QueHacer = 'Contesta SÍ: actualiza Expo Go desde Play Store (debe ser la versión para el SDK 58) y vuelve a correr npm run dev.' },
        @{ Patron = '(?i)(log ?in|sign ?in|logged in|account).*(expo|required|cuenta)|expo login'
           Problema = 'Expo pide iniciar sesión con una cuenta de Expo.'
           QueHacer = 'Contesta iniciando sesión: en otra terminal, cd mobile; npx expo login. Luego vuelve a correr npm run dev.' },
        @{ Patron = '(?i)no android connected device|device unauthorized|device offline|no devices/emulators'
           Problema = 'Expo no encuentra el celular por adb.'
           QueHacer = 'Revisa el cable y que el celular esté desbloqueado con la depuración USB autorizada (npm run diagnostico, paso 1).' },
        @{ Patron = "(?i)non-interactive mode|can't prompt|input is required"
           Problema = 'Expo necesitaba una respuesta.'
           QueHacer = 'Lee la línea de abajo: dice qué preguntaba. Resuélvelo y vuelve a correr npm run dev.' },
        @{ Patron = 'CommandError|Error: '
           Problema = 'Expo terminó con un error.'
           QueHacer = 'Lee la línea de abajo y las últimas del log. Si no queda claro, corre npm run diagnostico.' }
    )
    foreach ($regla in $reglas) {
        $linea = $texto | Where-Object { $_ -match $regla.Patron } | Select-Object -Last 1
        if ($linea) { return [pscustomobject]@{ Problema = $regla.Problema; QueHacer = $regla.QueHacer; Linea = "$linea".Trim() } }
    }
    return $null
}

function Explicar-ProblemaExpo($p) {
    Escribir-Error $p.Problema
    Escribir-Info "Qué hacer: $($p.QueHacer)"
    Escribir-Info "Expo dijo: $($p.Linea)"
}

# Abre el proyecto en Expo Go (exp://127.0.0.1:8081 llega a Metro por el túnel).
function Abrir-App([string]$adb, [string]$serie) {
    & $adb -s $serie shell am start -a android.intent.action.VIEW -d "exp://127.0.0.1:$($script:PUERTO_METRO)" 2>$null | Out-Null
}

# --- Ventanas y puertos (dev-usb.ps1) ----------------------------------------------------------

function Abrir-Ventana([string]$titulo, [string]$comando, [string]$carpeta) {
    $script = "`$host.UI.RawUI.WindowTitle = '$titulo'; Set-Location '$carpeta'; $comando"
    return Start-Process powershell.exe -ArgumentList '-NoProfile', '-NoExit', '-Command', $script -PassThru
}

function Liberar-Puerto([int]$puerto, [string]$descripcion) {
    $procesos = @(Procesos-En-Puerto $puerto)
    if ($procesos.Count -eq 0) { Escribir-Ok "Puerto $puerto libre."; return $true }
    foreach ($p in $procesos) {
        $viejo = if ($puerto -eq $script:PUERTO_API) { Es-Uvicorn $p } else { Es-Metro $p }
        if ($viejo) {
            Escribir-Aviso "Puerto ${puerto}: había un $descripcion viejo (PID $($p.Pid), $($p.Nombre)). Lo cierro."
            Escribir-Info $p.Comando
            Detener-Arbol $p.Pid
        } else {
            Escribir-Error "El puerto $puerto lo usa otro programa: $($p.Nombre) (PID $($p.Pid))."
            Escribir-Info $p.Comando
            Escribir-Info "No lo cierro porque no es un $descripcion. Ciérralo tú y vuelve a intentar."
            return $false
        }
    }
    Start-Sleep -Seconds 1
    if (@(Procesos-En-Puerto $puerto).Count -gt 0) {
        Escribir-Error "El puerto $puerto sigue ocupado. Ciérralo desde el Administrador de tareas."
        return $false
    }
    Escribir-Ok "Puerto $puerto liberado."
    return $true
}
