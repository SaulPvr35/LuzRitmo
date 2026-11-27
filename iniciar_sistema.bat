@echo off
chcp 65001 >nul
title LuzRitmo — Consola DMX512 y Musica

:: =====================================================================
:: 1. Auto-elevacion a Administrador (UAC)
:: =====================================================================
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Solicitando permisos de Administrador para configurar Firewall y USB...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -WorkingDirectory '%~dp0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"
cls
echo ====================================================================
echo   LuzRitmo — Sistema de Control DMX512 y Musica en Tiempo Real
echo ====================================================================
echo.

:: =====================================================================
:: 2. Verificar estructura local del paquete (evita ejecutar solo el .bat)
:: =====================================================================
if not exist "app.py" (
    echo [ERROR] No se encontro 'app.py' en esta carpeta.
    echo         Asegurate de descargar el paquete COMPLETO del proyecto y no solo el archivo .bat.
    pause
    exit /b 1
)

if not exist "libs\libusb-1.0.dll" (
    echo [AVISO] No se encontro 'libs\libusb-1.0.dll'. El adaptador uDMX podria no detectarse.
) else (
    echo [OK]    Biblioteca local USB detectada: libs\libusb-1.0.dll
)

:: =====================================================================
:: 3. Verificar Python y dependencias instaladas
:: =====================================================================
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3 no esta instalado o no esta en el PATH del sistema.
    echo         Si no deseas instalar Python, descarga la version compilada LuzRitmo.exe en Releases.
    pause
    exit /b 1
)

python -c "import tornado, numpy, pyaudiowpatch" >nul 2>&1
if %errorlevel% neq 0 (
    echo [AVISO] Faltan dependencias de Python. Instalando desde requirements.txt...
    if exist "requirements.txt" (
        python -m pip install -r requirements.txt
    ) else (
        python -m pip install tornado numpy pyaudiowpatch
    )
) else (
    echo [OK]    Entorno Python y dependencias verificadas (tornado, numpy, pyaudiowpatch).
)

:: =====================================================================
:: 4. Verificar estado del adaptador USB uDMX (VID 16C0 / PID 05DC)
:: =====================================================================
powershell -NoProfile -Command "$d = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like '*VID_16C0*PID_05DC*' } | Select-Object -First 1; if (-not $d) { Write-Host '[AVISO] Adaptador uDMX (VID_16C0 / PID_05DC) no detectado. Conectalo al puerto USB.' } elseif ($d.Status -eq 'OK') { Write-Host ('[OK]    Adaptador uDMX listo (' + $d.FriendlyName + ' - Servicio: ' + $d.Service + ')') } else { Write-Host ('[AVISO] Adaptador uDMX detectado con advertencia (' + $d.Status + '). Verifica driver WinUSB.') }"

:: =====================================================================
:: 5. Configurar regla del Firewall de Windows para puerto 8090 TCP
:: =====================================================================
netsh advfirewall firewall show rule name="LuzRitmo DMX 8090" >nul 2>&1
if %errorlevel% neq 0 (
    netsh advfirewall firewall add rule name="LuzRitmo DMX 8090" dir=in action=allow protocol=TCP localport=8090 >nul 2>&1
    echo [OK]    Regla de Firewall creada para puerto 8090 TCP (acceso desde celular en Wi-Fi).
) else (
    echo [OK]    Regla de Firewall activa para puerto 8090 TCP.
)

:: =====================================================================
:: 6. Detectar IPv4 local para acceso desde celular o tablet
:: =====================================================================
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "try { $s = New-Object System.Net.Sockets.UdpClient; $s.Connect('8.8.8.8', 80); $ip = $s.Client.LocalEndPoint.Address.IPAddressToString; $s.Close(); Write-Output $ip } catch { Write-Output '127.0.0.1' }"`) do set IP_LOCAL=%%i

echo.
echo --------------------------------------------------------------------
echo   URL en esta PC:       http://127.0.0.1:8090
echo   URL en tu celular:    http://%IP_LOCAL%:8090
echo   (Conecta tu celular a la misma red Wi-Fi que esta computadora)
echo --------------------------------------------------------------------
echo.

:: =====================================================================
:: 7. Iniciar servidor LuzRitmo
:: =====================================================================
python app.py
pause
