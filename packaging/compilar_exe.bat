@echo off
chcp 65001 >nul
title Compilador LuzRitmo.exe (PyInstaller)
cd /d "%~dp0.."

echo ====================================================================
echo   Compilando paquete distribuible de LuzRitmo (LuzRitmo.exe)
echo ====================================================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3 no esta instalado o no esta en el PATH.
    pause
    exit /b 1
)

python -c "import PyInstaller" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Instalando PyInstaller...
    python -m pip install pyinstaller
)

echo [1/2] Limpiando compilaciones previas...
if exist "build" rmdir /s /q "build"
if exist "dist\LuzRitmo" rmdir /s /q "dist\LuzRitmo"

echo [2/2] Ejecutando PyInstaller con packaging\LuzRitmo.spec (--onedir + --uac-admin)...
python -m PyInstaller --clean --noconfirm packaging\LuzRitmo.spec

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Ocurrio un fallo durante la compilacion. Revisa los mensajes anteriores.
    pause
    exit /b 1
)

echo.
echo ====================================================================
echo   [OK] Compilacion finalizada correctamente.
echo   Carpeta lista para comprimir en ZIP y subir a GitHub Releases:
echo   %cd%\dist\LuzRitmo\
echo   Ejecutable principal: dist\LuzRitmo\LuzRitmo.exe
echo ====================================================================
echo.
pause
