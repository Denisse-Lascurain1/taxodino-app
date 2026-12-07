# Flujo de desarrollo de un solo comando con el celular por cable USB.
#
# Uso:  cd mobile; npm run dev        (o, desde la raíz: .\scripts\dev-usb.ps1)
#
#   1. Verifica adb y que haya un celular autorizado.
#   2. Revisa mobile/.env (EXPO_PUBLIC_API_URL debe ser http://127.0.0.1:8000, nunca localhost).
#   3. Libera los puertos 8000 y 8081 si quedó un uvicorn o un Metro viejo (dice cuál era).
#   4. Abre la API en otra ventana con el Python de backend\.venv y espera a que /v1/health responda.
#   5. Abre Expo en otra ventana (--android --localhost --port 8081), guarda su salida en
#      mobile/.expo-dev.log y espera a que GET /status diga "packager-status:running".
#      Si Expo necesita una respuesta (puerto, Expo Go, sesión), lo detecta y dice qué contestar.
#   6. Crea adb reverse tcp:8081 y tcp:8000 y lo confirma.
#   7. Vigila el cable: si lo desconectas y reconectas, recrea los túneles y vuelve a abrir la app.
#      Teclas: r recargar la app · l ver el log de Expo · Ctrl+C terminar.
#   8. Ctrl+C: cierra la API y Metro para que no queden puertos ocupados.
#   Si algo falla después de arrancar la API, muestra el log y pregunta antes de cerrar nada.
#
# Si algo falla:  npm run diagnostico

# 'Continue': en PowerShell 5.1, con 'Stop', un programa nativo que escribe en stderr (adb lo hace al
# iniciar su servicio) detendría el script aunque se redirija con 2>$null. Los errores se manejan a mano.
$ErrorActionPreference = 'Continue'
. (Join-Path $PSScriptRoot 'comun-android.ps1')

$ESPERA_METRO_SEG = 180
$api = $null
$expo = $null

# La salida va a la ventana y a mobile/.expo-dev.log. Sin terminal interactiva, Expo no se queda
# esperando una respuesta: termina con un mensaje que Buscar-ProblemaExpo reconoce.
function Abrir-Expo {
    Remove-Item $LogExpo -ErrorAction SilentlyContinue
    $comando = "[Console]::OutputEncoding = [Text.Encoding]::UTF8; " +
        "Remove-Item Env:FORCE_COLOR, Env:NO_COLOR -ErrorAction SilentlyContinue; " +
        "npx.cmd expo start --android --localhost --port $PUERTO_METRO 2>&1 | Tee-Object -FilePath '$LogExpo'"
    return Abrir-Ventana 'Taxodino · Expo' $comando $Mobile
}

function Abrir-Api {
    return Abrir-Ventana 'Taxodino · API' "& '$PythonVenv' -m uvicorn app.main:app --host 127.0.0.1 --port $PUERTO_API" $Backend
}

# Espera a Metro. Devuelve 'listo', 'problema' (Expo pidió algo o falló), 'cerrado' o 'tiempo'.
function Esperar-Metro([int]$segundos) {
    $reloj = [Diagnostics.Stopwatch]::StartNew()
    $siguienteAviso = 20
    while ($reloj.Elapsed.TotalSeconds -lt $segundos) {
        if (Metro-Listo 2) { return 'listo' }
        $problema = Buscar-ProblemaExpo
        if ($problema) { Explicar-ProblemaExpo $problema; return 'problema' }
        if ($expo.HasExited) { return 'cerrado' }
        if ($reloj.Elapsed.TotalSeconds -ge $siguienteAviso) {
            $ultima = Leer-LogExpo 1 | Select-Object -Last 1
            Escribir-Info ("Esperando a Metro… {0} s. Expo: {1}" -f [int]$reloj.Elapsed.TotalSeconds, $ultima)
            $siguienteAviso += 20
        }
        Start-Sleep -Seconds 1
    }
    return 'tiempo'
}

# Pregunta qué hacer en vez de cerrar todo sin avisar. Devuelve la letra elegida.
function Preguntar([string]$pregunta, [string[]]$letras) {
    Write-Host ''
    Escribir-Info 'La API sigue corriendo en la ventana "Taxodino · API".'
    while ($true) {
        $r = (Read-Host "  $pregunta").Trim().ToLower()
        if ($letras -contains $r) { return $r }
        Escribir-Aviso "Escribe una de: $($letras -join ', ')"
    }
}

try {
    # --- 1. adb y celular ------------------------------------------------------------------------
    Escribir-Paso 'Buscando adb y el celular'
    $adb = Buscar-Adb
    if (-not $adb) { Explicar-Adb-Faltante; exit 1 }
    Escribir-Ok $adb
    $dispositivos = Leer-Dispositivos $adb
    if ($dispositivos.Colgado) {
        Escribir-Aviso 'adb no responde (su servicio se colgó). Lo reinicio…'
        $dispositivos = Reiniciar-Adb $adb
        if ($dispositivos.Colgado) {
            Explicar-AdbColgado
            Escribir-Info 'Si sigue igual, desconecta el cable, espera 5 s y vuelve a conectarlo.'
            exit 1
        }
        Escribir-Ok 'adb reiniciado.'
    }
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
    $api = Abrir-Api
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
    Escribir-Info "Su salida se guarda en $LogExpo"
    $expo = Abrir-Expo
    $resultado = Esperar-Metro $ESPERA_METRO_SEG
    while ($resultado -ne 'listo') {
        switch ($resultado) {
            'tiempo' { Escribir-Error "Metro no respondió en http://127.0.0.1:$PUERTO_METRO/status en $ESPERA_METRO_SEG s." }
            'cerrado' { Escribir-Error 'La ventana de Expo se cerró antes de que Metro quedara listo.' }
        }
        Mostrar-LogExpo 25
        $opcion = Preguntar '[e] esperar 2 min más · [r] reiniciar Expo · [c] continuar igual · [s] salir y cerrar la API' @('e', 'r', 'c', 's')
        if ($opcion -eq 's') { exit 1 }
        if ($opcion -eq 'c') { Escribir-Aviso 'Sigo sin confirmar Metro.'; break }
        if ($opcion -eq 'r' -or $expo.HasExited) {
            if (-not $expo.HasExited) { Detener-Arbol $expo.Id }
            if (-not (Liberar-Puerto $PUERTO_METRO 'Metro (Expo)')) { continue }
            Escribir-Info 'Reiniciando Expo…'
            $expo = Abrir-Expo
        }
        $resultado = Esperar-Metro 120
    }
    if ($resultado -eq 'listo') { Escribir-Ok "Metro listo: http://127.0.0.1:$PUERTO_METRO/status dice packager-status:running" }

    # --- 6. Túneles ----------------------------------------------------------------------------------
    Escribir-Paso 'Creando los túneles adb reverse'
    $tunelesOk = Crear-Tuneles $adb $serie
    & $adb -s $serie reverse --list
    $activos = Tuneles-Activos $adb $serie
    if ($tunelesOk -and $activos.Count -eq 2) {
        Escribir-Ok 'Túneles 8081 (Metro) y 8000 (API) activos.'
        Abrir-App $adb $serie
    } else {
        Escribir-Error 'Faltan túneles (¿se desconectó el cable?). Se recrean solos al reconectar; o corre npm run diagnostico.'
    }

    # --- 7. Vigilante ---------------------------------------------------------------------------------
    Escribir-Paso 'Listo. Vigilando el cable'
    Escribir-Info 'Teclas en esta ventana:  r recargar la app · l ver el log de Expo · Ctrl+C terminar (cierra la API y Metro)'
    $vueltas = 0
    $suspensionAvisada = $false
    $reloj = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        # Si entre dos vueltas pasó mucho más que la pausa de 2 s, la computadora estuvo suspendida:
        # la API, Metro y los túneles suelen quedar rotos (problema conocido 9).
        if ($reloj.Elapsed.TotalSeconds -gt 60 -and -not $suspensionAvisada) {
            Escribir-Aviso "La computadora estuvo suspendida ($([int]$reloj.Elapsed.TotalMinutes) min sin respuesta)."
            Escribir-Info 'La API, Metro y los túneles suelen quedar rotos: cierra con Ctrl+C y vuelve a correr npm run dev.'
            $suspensionAvisada = $true
        }
        $reloj.Restart()
        $vueltas++
        if ($api.HasExited) {
            Escribir-Error 'Se cerró la ventana de la API.'
            if ((Preguntar '[r] reabrir la API · [s] salir y cerrar Expo' @('r', 's')) -eq 's') { break }
            $api = Abrir-Api
            continue
        }
        if ($expo.HasExited) {
            Escribir-Error 'Se cerró la ventana de Expo.'
            $problema = Buscar-ProblemaExpo
            if ($problema) { Explicar-ProblemaExpo $problema }
            Mostrar-LogExpo 25
            if ((Preguntar '[r] reabrir Expo · [s] salir y cerrar la API' @('r', 's')) -eq 's') { break }
            if (Liberar-Puerto $PUERTO_METRO 'Metro (Expo)') { $expo = Abrir-Expo; [void](Esperar-Metro 120) }
            continue
        }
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
        } elseif ($vueltas % 5 -eq 0) {
            # Cada ~10 s: expo start --android borra el túnel del 8000 al abrir la app (problema
            # conocido 4), a veces después de que lo creamos. Si falta alguno, se recrea.
            $activos = Tuneles-Activos $adb $serie
            if ($activos.Count -lt 2) {
                $faltan = @($PUERTO_METRO, $PUERTO_API) | Where-Object { $activos -notcontains $_ }
                if (Crear-Tuneles $adb $serie) { Escribir-Ok "Túnel recreado: tcp:$($faltan -join ', tcp:') (se había borrado)." }
                else { Escribir-Error "Falta el túnel tcp:$($faltan -join ', tcp:') y no se pudo recrear. Corre: npm run diagnostico" }
            }
        }
        # Teclas (si la consola no permite leerlas, se ignoran).
        try {
            while ([Console]::KeyAvailable) {
                $tecla = [Console]::ReadKey($true).KeyChar
                if ($tecla -eq 'r') {
                    if (Recargar-App) { Escribir-Ok 'Recargando la app.' } else { Escribir-Error 'Metro no respondió a la recarga.' }
                } elseif ($tecla -eq 'l') { Mostrar-LogExpo 30 }
            }
        } catch { }
        Start-Sleep -Seconds 2
    }
}
finally {
    # --- 8. Limpieza (también con Ctrl+C) ------------------------------------------------------------
    if ($api -or $expo) {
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
        if (Test-Path $LogExpo) { Write-Host "  El log de Expo queda en $LogExpo" }
    }
}
