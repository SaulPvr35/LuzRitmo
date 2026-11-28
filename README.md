# LuzRitmo

Sistema de control de iluminacion DMX512 de 24 canales (6 salidas RGBW) y sincronizacion musical en tiempo real para interfaces USB `uDMX` en Windows, con consola web accesible desde computadora y dispositivos moviles en la misma red local.

## Capacidades principales

- **Control DMX512 continuo:** Transmision configurable entre 15 y 44 Hz sobre controlador nativo WinUSB mediante `libusb-1.0.dll`, con reconexion automatica, atenuador maestro, blackout, curva Gamma 2.2 y reordenamiento de canales (`RGBW`, `GRBW`, `BRGW`, `RBGW`, `GBRW`, `BGRW`) por salida.
- **Audio reactivo nativo (Windows WASAPI Loopback):** Captura directa del audio digital de salida del sistema (Spotify, YouTube, reproductores locales y aplicaciones de escritorio) mediante `pyaudiowpatch` y analisis espectral FFT con `NumPy`, sin requerir microfono ni captura de pantalla. Incluye tambien reproductor local (`MP3`, `WAV`, `OGG`, `FLAC`) y entrada de microfono aislada sin retroalimentacion acustica.
- **Control individual y por conjuntos (6 salidas):** Configuracion independiente para `OUT 1` a `OUT 6` (color fijo con variacion exclusiva de intensidad, cambio por golpe, espectro, banda de frecuencia dedicada, grupos `A`/`B`/`C`, reaccion invertida/sidechain, estrobo y combinaciones predefinidas).
- **Consola integral:** Control directo RGBW, escenas persistentes, 16 efectos automaticos, secuenciador (Chaser) con crossfade y sincronizacion BPM (Tap Tempo), pads momentaneos en vivo y consola completa de 24 faders.

## Arquitectura general

```text
LuzRitmo/
├── app.py                              # Punto de entrada (.py y PyInstaller .exe)
├── iniciar_sistema.bat                 # Lanzador automatizado para entorno de desarrollo
├── compilar_exe.bat                    # Script de empaquetado local con PyInstaller
├── LuzRitmo.spec                       # Especificacion PyInstaller (--onedir + --uac-admin)
├── requirements.txt                    # Dependencias Python
├── LICENSE                             # Licencia MIT
├── THIRD_PARTY_LICENSES.md             # Licencias de componentes de terceros
├── CONTRIBUTING.md                     # Pautas de contribucion
├── MANUAL_USUARIO.md                   # Guia paso a paso para usuarios finales
├── .github/
│   ├── ISSUE_TEMPLATE/                 # Plantillas de reporte de errores y mejoras
│   ├── PULL_REQUEST_TEMPLATE.md        # Plantilla de Pull Request
│   └── workflows/release-windows.yml   # Flujo automatico de compilacion y Release en GitHub
├── libs/
│   └── libusb-1.0.dll                  # Biblioteca dinamica USB (LGPL-2.1)
├── data/
│   ├── configuracion.json              # Configuracion general y reglas por salida
│   ├── escenas.json                    # Escenas guardadas
│   └── secuencias.json                 # Secuencias (Chaser) guardadas
├── backend/
│   ├── dmx/
│   │   ├── interfaz_udmx.py            # Comunicacion USB de bajo nivel con uDMX
│   │   └── motor_dmx.py                # Motor de 24 canales, efectos, chaser, gamma y mapeo
│   ├── audio/
│   │   └── captura_sistema.py          # Captura WASAPI Loopback y motor FFT en NumPy
│   └── server/
│       └── servidor_web.py             # Servidor HTTP y WebSocket Tornado (/ws/dmx)
└── frontend/
    ├── index.html                      # Consola web de 6 pestanas
    ├── css/estilos.css                 # Hoja de estilos plana y responsiva
    └── js/
        ├── motor_audio.js              # Procesamiento Web Audio API (MP3 y microfono)
        └── aplicacion.js               # Controlador de interfaz y WebSocket
```

## Requisitos de hardware y software

### Hardware
- Interfaz USB a DMX512 compatible con protocolo `uDMX` (`VID 0x16C0 / PID 0x05DC`) utilizando el controlador **WinUSB** de Windows.
- Decodificador DMX512 de hasta 24 canales configurado en direccion base `A001`.
- Fuente de alimentacion DC acorde al voltaje de las tiras LED (por ejemplo, DC 5V estricto para tiras de 5V, respetando polaridad `DC1+`/`DC1-`).

### Software
- **Usuarios finales (Release `.exe`):** Windows 10 u 11 de 64 bits. No requiere instalar Python ni Git.
- **Desarrolladores (codigo fuente):** Windows 10 u 11 de 64 bits y Python 3.11 o superior en el `PATH`.

---

## Opcion A: Descarga rapida para usuarios (`LuzRitmo.exe` en Releases)

Los binarios compilados no se almacenan dentro del arbol de codigo fuente; se distribuyen exclusivamente como artefactos en la seccion **Releases** de GitHub.

1. Accede a la seccion **Releases** del repositorio: `https://github.com/SaulPvr35/LuzRitmo/releases`.
2. Descarga el archivo comprimido completo **`LuzRitmo-Windows-x64.zip`** de la version mas reciente.
3. Extrae todo el contenido del archivo `.zip` en una carpeta local.
4. Ejecuta **`LuzRitmo.exe`** y acepta la solicitud de permisos de Administrador (necesaria para habilitar el puerto `8090` en el Firewall y el acceso USB).
5. La consola se abrira automaticamente en `http://127.0.0.1:8090` y mostrara en consola la URL de red local para dispositivos moviles.

Para instrucciones detalladas de conexion electrica, configuracion `A001` y uso paso a paso, consulta [MANUAL_USUARIO.md](MANUAL_USUARIO.md).

---

## Opcion B: Instalacion para desarrolladores (Python / `.bat`)

> **Nota importante:** Descarga siempre el repositorio completo (`git clone` o paquete `.zip` completo). Nunca descargues ni ejecutes unicamente el archivo `iniciar_sistema.bat` de forma aislada.

1. Clona el repositorio completo:
   ```powershell
   git clone https://github.com/SaulPvr35/LuzRitmo.git
   cd LuzRitmo
   ```
2. Instala las dependencias (o ejecuta directamente `iniciar_sistema.bat`, que las verifica automaticamente):
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. Inicia la aplicacion ejecutando **`iniciar_sistema.bat`** (se eleva a Administrador, verifica dependencias y el adaptador `uDMX`, configura la regla del Firewall en el puerto `8090` TCP y muestra la URL local y LAN).

---

## Generacion y publicacion de Releases (`.exe`)

### Metodo 1: Publicacion automatica con GitHub Actions (recomendado)
El flujo definido en `.github/workflows/release-windows.yml` compila automaticamente `LuzRitmo.exe`, genera `LuzRitmo-Windows-x64.zip` y publica el artefacto en **Releases** al crear una etiqueta de version:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

### Metodo 2: Empaquetado manual local y subida a Releases
1. Ejecuta **`compilar_exe.bat`** (o `python -m PyInstaller --clean --noconfirm LuzRitmo.spec`).
2. Comprime la carpeta resultante `dist\LuzRitmo\` en un archivo `.zip`:
   ```powershell
   Compress-Archive -Path "dist\LuzRitmo\*" -DestinationPath "dist\LuzRitmo-Windows-x64.zip" -Force
   ```
3. Crea un nuevo Release en `https://github.com/SaulPvr35/LuzRitmo/releases/new` con una etiqueta (por ejemplo `v1.0.0`) y adjunta `dist\LuzRitmo-Windows-x64.zip` como artefacto de descarga, o publicalo mediante GitHub CLI:
   ```powershell
   gh release create v1.0.0 dist\LuzRitmo-Windows-x64.zip --title "LuzRitmo v1.0.0" --generate-notes
   ```

---

## Licencias y contribuciones

- Este proyecto se distribuye bajo licencia **MIT**. Consulta [LICENSE](LICENSE).
- Para el detalle legal de las bibliotecas de terceros incluidas (`libusb`, `Tornado`, `NumPy`, `PyAudioWPatch`/`PortAudio`), consulta [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- Para contribuir al proyecto, revisa [CONTRIBUTING.md](CONTRIBUTING.md).
