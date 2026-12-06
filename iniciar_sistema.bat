@echo off
title LuzRitmo - Consola DMX512 y Musica
cd /d "%~dp0"

REM =====================================================================
REM 1. Verificar estructura local del paquete
REM =====================================================================
if not exist "app.py" (
    echo [ERROR] No se encontro app.py en esta carpeta.
    echo         Descarga el paquete completo del proyecto y no solo el archivo .bat.
    pause
    exit /b 1
)

REM =====================================================================
REM 2. Elevacion segura (UNA SOLA VEZ y solo si falta la regla de Firewall)
REM =====================================================================
if /i "%~1"=="--elevado" goto :inicio_sistema

netsh advfirewall firewall show rule name="LuzRitmo DMX 8090" >nul 2>&1
if %errorlevel% equ 0 goto :inicio_sistema

fltmc >nul 2>&1
if %errorlevel% equ 0 goto :inicio_sistema

echo Solicitando permisos de Administrador para configurar el Firewall...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Start-Process -FilePath '%~f0' -ArgumentList '--elevado' -WorkingDirectory '%~dp0' -Verb RunAs } catch { exit 1 }"
if %errorlevel% equ 0 exit /b

echo [AVISO] Sin permisos de Administrador. Continuando en modo local...

:inicio_sistema
cls
echo ====================================================================
echo   LuzRitmo - Sistema de Control DMX512 y Musica en Tiempo Real
echo ====================================================================
echo.

if not exist "libs\libusb-1.0.dll" (
    echo [AVISO] No se encontro libs\libusb-1.0.dll.
) else (
    echo [OK]    Biblioteca local USB detectada: libs\libusb-1.0.dll
)

REM =====================================================================
REM 3. Verificar Python y dependencias
REM =====================================================================
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3 no esta instalado o no esta en el PATH.
    echo         Puedes descargar LuzRitmo.exe en Releases sin instalar Python.
    pause
    exit /b 1
)

python -c "import tornado, numpy, pyaudiowpatch" >nul 2>&1
if %errorlevel% neq 0 (
    echo [AVISO] Faltan dependencias de Python. Intentando instalar...
    if exist "requirements.txt" (
        python -m pip install -r requirements.txt
    ) else (
        python -m pip install tornado numpy pyaudiowpatch
    )
    python -c "import tornado, numpy" >nul 2>&1
    if %errorlevel% neq 0 (
        echo [ERROR] No se pudieron instalar las dependencias. Verifica tu conexion.
        pause
        exit /b 1
    )
) else (
    echo [OK]    Entorno Python y dependencias verificadas.
)

REM =====================================================================
REM 4. Verificar adaptador uDMX (no bloquea el arranque si esta desconectado)
REM =====================================================================
powershell -NoProfile -Command "$d = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like '*VID_16C0*PID_05DC*' } | Select-Object -First 1; if (-not $d) { Write-Host '[AVISO] Adaptador uDMX no detectado. El sistema abrira igual y podras reconectar desde la pagina.' } elseif ($d.Status -eq 'OK') { Write-Host ('[OK]    Adaptador uDMX listo (' + $d.FriendlyName + ' - Servicio: ' + $d.Service + ')') } else { Write-Host ('[AVISO] Adaptador uDMX con advertencia (' + $d.Status + '). Puedes reintentar desde la pagina.') }"

REM =====================================================================
REM 5. Configurar regla de Firewall si se dispone de permisos de Administrador
REM =====================================================================
netsh advfirewall firewall show rule name="LuzRitmo DMX 8090" >nul 2>&1
if %errorlevel% neq 0 (
    fltmc >nul 2>&1
    if %errorlevel% equ 0 (
        netsh advfirewall firewall add rule name="LuzRitmo DMX 8090" dir=in action=allow protocol=TCP localport=8090 >nul 2>&1
        echo [OK]    Regla de Firewall creada para puerto 8090 TCP.
    ) else (
        echo [AVISO] Sin permisos de Administrador para Firewall. Modo local activo.
    )
) else (
    echo [OK]    Regla de Firewall activa para puerto 8090 TCP.
)

REM =====================================================================
REM 6. Detectar IPv4 local sin depender de conexion a internet
REM =====================================================================
set IP_LOCAL=127.0.0.1
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and $_.PrefixOrigin -ne 'WellKnown' } | Select-Object -First 1 -ExpandProperty IPAddress); if ($ip) { Write-Output $ip } else { Write-Output '127.0.0.1' }"`) do set IP_LOCAL=%%i

echo.
echo --------------------------------------------------------------------
echo   URL en esta PC:       http://127.0.0.1:8090
if not "%IP_LOCAL%"=="127.0.0.1" (
    echo   URL en tu celular:    http://%IP_LOCAL%:8090
) else (
    echo   Red Wi-Fi/LAN:        Sin red local detectada (modo solo PC local)
)
echo --------------------------------------------------------------------
echo.

REM =====================================================================
REM 7. Limpiar cache de Python (__pycache__) e iniciar servidor sin .pyc
REM =====================================================================
for /d /r %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d" >nul 2>&1
echo [OK]    Cache interna limpiada automaticamente.
python -B app.py
echo.
echo El servidor se ha detenido.
pause