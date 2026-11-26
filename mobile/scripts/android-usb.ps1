# Abre la app en un celular Android conectado por cable USB (método principal de pruebas).
#
# Uso (desde mobile/):  npm run android:usb
#
# Qué hace:
#   1. Busca adb en el SDK de Android (%LOCALAPPDATA%\Android\Sdk\platform-tools) o en el PATH.
#   2. Verifica que haya un dispositivo autorizado (si no, explica cómo activar la depuración USB).
#   3. adb reverse de los puertos 8000 (API) y 8081 (Metro): el celular ve "localhost" como tu computadora.
#   4. Comprueba la API y EXPO_PUBLIC_API_URL, y arranca `npx expo start --android`.
#
# La API debe estar corriendo en otra terminal:
#   cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --host 127.0.0.1 --port 8000

$ErrorActionPreference = 'Stop'
$PUERTO_API = 8000
$PUERTO_METRO = 8081

function Escribir-Paso([string]$texto) { Write-Host "`n> $texto" -ForegroundColor Cyan }
function Escribir-Aviso([string]$texto) { Write-Host "  ! $texto" -ForegroundColor Yellow }
function Escribir-Error([string]$texto) { Write-Host "  x $texto" -ForegroundColor Red }

# --- 1. adb ------------------------------------------------------------------------------------
Escribir-Paso 'Buscando adb'
$adb = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
if (-not (Test-Path $adb)) {
    $enPath = Get-Command adb -ErrorAction SilentlyContinue
    if ($enPath) {
        $adb = $enPath.Source
    } else {
        Escribir-Error "No se encontró adb en $adb ni en el PATH."
        Write-Host '  Instala "Android SDK Platform-Tools" desde Android Studio (SDK Manager > SDK Tools)'
        Write-Host '  o descárgalo de https://developer.android.com/tools/releases/platform-tools'
        exit 1
    }
}
Write-Host "  $adb"
& $adb start-server 2>$null | Out-Null

# --- 2. Dispositivo autorizado -----------------------------------------------------------------
Escribir-Paso 'Buscando un celular conectado'
$lineas = & $adb devices | Select-Object -Skip 1 | Where-Object { $_.Trim() -ne '' }
$autorizados = @($lineas | Where-Object { $_ -match '\tdevice$' } | ForEach-Object { ($_ -split '\t')[0] })
$sinAutorizar = @($lineas | Where-Object { $_ -match '\tunauthorized$' })

if ($autorizados.Count -eq 0) {
    if ($sinAutorizar.Count -gt 0) {
        Escribir-Error 'El celular está conectado pero no autorizó esta computadora.'
        Write-Host '  Desbloquéalo y acepta el aviso "¿Permitir la depuración por USB?"'
        Write-Host '  (marca "Permitir siempre desde esta computadora") y vuelve a correr el script.'
    } else {
        Escribir-Error 'No hay ningún celular con depuración USB conectado.'
        Write-Host '  1. En el celular: Ajustes > Acerca del teléfono > toca 7 veces "Número de compilación"'
        Write-Host '     para activar las Opciones de desarrollador.'
        Write-Host '  2. Ajustes > Sistema > Opciones de desarrollador > activa "Depuración por USB".'
        Write-Host '  3. Conecta el cable (que sea de datos, no solo de carga) y elige "Transferencia de archivos".'
        Write-Host '  4. Acepta el aviso "¿Permitir la depuración por USB?" en el celular.'
        Write-Host '  Para comprobarlo: adb devices  (debe decir "device", no "unauthorized").'
    }
    exit 1
}
$serie = $autorizados[0]
if ($autorizados.Count -gt 1) {
    Escribir-Aviso "Hay $($autorizados.Count) dispositivos; se usa $serie. Desconecta los demás si no es el correcto."
}
$env:ANDROID_SERIAL = $serie  # Expo y adb usan este dispositivo
Write-Host "  Dispositivo: $serie"

# --- 3. adb reverse ----------------------------------------------------------------------------
Escribir-Paso "Redirigiendo los puertos $PUERTO_API (API) y $PUERTO_METRO (Metro)"
foreach ($puerto in @($PUERTO_API, $PUERTO_METRO)) {
    & $adb -s $serie reverse "tcp:$puerto" "tcp:$puerto" | Out-Null
    if ($LASTEXITCODE -ne 0) { Escribir-Error "No se pudo redirigir el puerto $puerto."; exit 1 }
}
& $adb -s $serie reverse --list

# --- 4. Comprobaciones y arranque --------------------------------------------------------------
Escribir-Paso 'Comprobando la API'
try {
    $salud = Invoke-RestMethod "http://127.0.0.1:$PUERTO_API/v1/health" -TimeoutSec 3
    Write-Host "  API lista (versión $($salud.version))."
} catch {
    Escribir-Aviso "La API no responde en http://127.0.0.1:$PUERTO_API. Arráncala en otra terminal:"
    Write-Host "    cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --host 127.0.0.1 --port $PUERTO_API"
    Write-Host '  La app mostrará "Despertando el servidor…" hasta que responda.'
}

$archivoEnv = Join-Path $PSScriptRoot '..\.env'
$esperada = "http://localhost:$PUERTO_API"
$actual = $null
if (Test-Path $archivoEnv) {
    $linea = Get-Content $archivoEnv | Where-Object { $_ -match '^\s*EXPO_PUBLIC_API_URL\s*=' } | Select-Object -First 1
    if ($linea) { $actual = ($linea -split '=', 2)[1].Trim().Trim('"').Trim("'") }
}
if ($actual -ne $esperada) {
    Escribir-Aviso "mobile/.env tiene EXPO_PUBLIC_API_URL=$actual; con cable USB debe ser $esperada"
    Write-Host '  Corrígelo y vuelve a correr el script (Expo lee .env al arrancar).'
}

Escribir-Paso 'Arrancando Expo en el celular (Ctrl+C para salir)'
Set-Location (Join-Path $PSScriptRoot '..')
npx expo start --android
