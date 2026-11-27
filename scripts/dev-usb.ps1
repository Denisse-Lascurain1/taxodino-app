# Flujo de desarrollo de un solo comando con el celular por cable USB.
#
# Uso:  cd mobile; npm run dev        (o, desde la raíz: .\scripts\dev-usb.ps1)
#
#   1. Verifica adb y que haya un celular autorizado.
#   2. Revisa mobile/.env (EXPO_PUBLIC_API_URL debe ser http://127.0.0.1:8000, nunca localhost).
#   3. Libera los puertos 8000 y 8081 si quedó un uvicorn o un Metro viejo (dice cuál era).
#   4. Abre la API en otra ventana con el Python de backend\.venv y espera a que /v1/health responda.
#   5. Abre Expo en otra ventana (--android --localhost --port 8081) y espera a que Metro esté listo.
#   6. Crea adb reverse tcp:8081 y tcp:8000 y lo confirma.
#   7. Vigila el cable: si lo desconectas y reconectas, recrea los túneles y vuelve a abrir la app.
#   8. Ctrl+C: cierra la API y Metro para que no queden puertos ocupados.
#
# Si algo falla:  npm run diagnostico

# 'Continue': en PowerShell 5.1, con 'Stop', un programa nativo que escribe en stderr (adb lo hace al
# iniciar su servicio) detendría el script aunque se redirija con 2>$null. Los errores se manejan a mano.
$ErrorActionPreference = 'Continue'
. (Join-Path $PSScriptRoot 'comun-android.ps1')

$api = $null
$expo = $null

try {
    # --- 1. adb y celular ------------------------------------------------------------------------
    Escribir-Paso 'Buscando adb y el celular'
    $adb = Buscar-Adb
    if (-not $adb) { Explicar-Adb-Faltante; exit 1 }
    Escribir-Ok $adb
    $dispositivos = Leer-Dispositivos $adb
    if ($dispositivos.Autorizados.Count -eq 0) { Explicar-Dispositivo $dispositivos; exit 1 }
    $serie = $dispositivos.Autorizados[0]
    if ($dispositivos.Autorizados.Count -gt 1) {
        Escribir-Aviso "Hay $($dispositivos.Autorizados.Count) dispositivos; uso $serie."
    }
    $env:ANDROID_SERIAL = $serie  # adb y Expo usan este dispositivo
    Escribir-Ok "Celular autorizado: $serie"

    # --- 2. .env -----------------------------------------------------------------------------------
    Escribir-Paso 'Revisando mobile/.env'
    if (Revisar-UrlEnv (Leer-UrlEnv)) { Escribir-Ok "EXPO_PUBLIC_API_URL=$URL_API_ESPERADA" }
    else { Escribir-Aviso 'Sigo, pero la app probablemente se quede en "Despertando el servidor…".' }

    # --- 3. Puertos ----------------------------------------------------------------------------------
    Escribir-Paso "Revisando los puertos $PUERTO_API y $PUERTO_METRO"
    if (-not (Liberar-Puerto $PUERTO_API 'uvicorn')) { exit 1 }
    if (-not (Liberar-Puerto $PUERTO_METRO 'Metro (Expo)')) { exit 1 }

    # --- 4. API --------------------------------------------------------------------------------------
    Escribir-Paso 'Arrancando la API en otra ventana'
    if (-not (Test-Path $PythonVenv)) {
        Escribir-Error "No existe $PythonVenv"
        Escribir-Info 'Crea el entorno del backend: cd backend; py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -e ".[dev]"'
        exit 1
    }
    $api = Abrir-Ventana 'Taxodino · API' "& '$PythonVenv' -m uvicorn app.main:app --host 127.0.0.1 --port $PUERTO_API" $Backend
    Escribir-Info "Python del entorno: $PythonVenv"
    $listo = $false
    for ($i = 0; $i -lt 60; $i++) {
        if ($api.HasExited) { break }
        if (Api-Responde 2) { $listo = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $listo) {
        Escribir-Error 'La API no respondió en 60 s. Revisa la ventana "Taxodino · API" (¿falta el .env de la raíz o una dependencia?).'
        exit 1
    }
    Escribir-Ok "API lista en http://127.0.0.1:$PUERTO_API/v1/health"

    # --- 5. Expo -------------------------------------------------------------------------------------
    Escribir-Paso 'Arrancando Expo en otra ventana'
    $expo = Abrir-Ventana 'Taxodino · Expo' "npx expo start --android --localhost --port $PUERTO_METRO" $Mobile
    $listo = $false
    for ($i = 0; $i -lt 180; $i++) {
        if ($expo.HasExited) { break }
        if (Metro-Listo 2) { $listo = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $listo) {
        Escribir-Error 'Metro no quedó listo en 3 minutos. Revisa la ventana "Taxodino · Expo".'
        exit 1
    }
    Escribir-Ok "Metro listo en http://127.0.0.1:$PUERTO_METRO"

    # --- 6. Túneles ----------------------------------------------------------------------------------
    Escribir-Paso 'Creando los túneles adb reverse'
    if (-not (Crear-Tuneles $adb $serie)) { Escribir-Error 'No se pudieron crear los túneles.'; exit 1 }
    & $adb -s $serie reverse --list
    $activos = Tuneles-Activos $adb $serie
    if ($activos.Count -ne 2) { Escribir-Error 'Faltan túneles. Corre: npm run diagnostico'; exit 1 }
    Escribir-Ok 'Túneles 8081 (Metro) y 8000 (API) activos.'
    Abrir-App $adb $serie

    # --- 7. Vigilante ---------------------------------------------------------------------------------
    Escribir-Paso 'Listo. Vigilando el cable (Ctrl+C para terminar y cerrar la API y Metro)'
    while ($true) {
        if ($api.HasExited) { Escribir-Error 'Se cerró la ventana de la API.'; break }
        if ($expo.HasExited) { Escribir-Error 'Se cerró la ventana de Expo.'; break }
        $estado = (& $adb -s $serie get-state 2>$null)
        if ("$estado".Trim() -ne 'device') {
            Escribir-Aviso 'Celular desconectado. Esperando a que lo vuelvas a conectar…'
            & $adb -s $serie wait-for-device
            Start-Sleep -Seconds 2
            if (Crear-Tuneles $adb $serie) {
                Escribir-Ok 'Reconectado: túneles recreados.'
                Abrir-App $adb $serie
            } else {
                Escribir-Error 'Reconectado, pero no se pudieron recrear los túneles. Corre: npm run diagnostico'
            }
        }
        Start-Sleep -Seconds 2
    }
}
finally {
    # --- 8. Limpieza (también con Ctrl+C) ------------------------------------------------------------
    Write-Host "`n> Cerrando la API y Metro" -ForegroundColor Cyan
    foreach ($proceso in @($api, $expo)) {
        if ($proceso -and -not $proceso.HasExited) { Detener-Arbol $proceso.Id }
    }
    # Por si Metro o uvicorn quedaron como procesos sueltos fuera de su ventana.
    foreach ($puerto in @($PUERTO_API, $PUERTO_METRO)) {
        foreach ($p in @(Procesos-En-Puerto $puerto)) {
            if ((Es-Uvicorn $p) -or (Es-Metro $p)) { Detener-Arbol $p.Pid }
        }
    }
    Write-Host '  Puertos 8000 y 8081 liberados.' -ForegroundColor Green
}
