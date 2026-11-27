# LuzRitmo — Control DMX512 y Sincronización Musical

Sistema completo y gratuito de control de iluminación **DMX512 (24 canales / 6 salidas RGBW)** y **sincronización musical en tiempo real** para interfaces USB **uDMX** en Windows 11, con control desde PC y celular por Wi-Fi.

> **Importante:** Descarga siempre el **paquete completo** (el archivo `.zip` de Releases o el repositorio completo con `git clone`). **Nunca descargues únicamente el archivo `iniciar_sistema.bat` suelto**, ya que necesita las carpetas `backend/`, `frontend/`, `data/`, `libs/` y `app.py` para funcionar.

---

## Características Principales
* **Audio Reactivo Nativo (Windows WASAPI Loopback):** Sincroniza tus luces con **Spotify, YouTube, Apple Music, VLC o cualquier app de Windows** con 1 solo clic, además de reproductor local MP3/WAV y micrófono con puerta de ruido y calibración automática de 2 s.
* **Personalización Individual y por Conjuntos (6 Tiras / 24 Canales):** Configura cada salida (`OUT 1`–`OUT 6`) con 1 color fijo (solo intensidad) o cambio por golpe, banda de frecuencia independiente (*Sub-Bajos, Bajos, Medios, Agudos*), grupos (`A/B/C`) y 7 combinaciones de 1 clic.
* **Consola Completa:** Control RGBW directo, escenas guardables, 16 efectos automáticos, secuenciador (Chaser) con crossfade y BPM, pads en vivo (*Flash*, *Estrobo*, *Tap Tempo*) y consola de 24 faders.
* **Control desde Celular / Tablet:** Interfaz plana (sin degradados) y adaptable a cualquier pantalla accesible por Wi-Fi (`http://<IP-local>:8090`).

---

## Opción A: Descarga rápida para usuarios (`LuzRitmo.exe` en Releases)
*Recomendada si solo quieres conectar tus luces y usar el programa sin instalar Python ni Git.*

1. Ve a la sección **Releases** de este repositorio en GitHub y descarga el archivo **`LuzRitmo-Windows.zip`** más reciente.
2. Descomprime la carpeta completa en tu PC (clic derecho → *Extraer todo*).
3. Ejecuta **`LuzRitmo.exe`** y acepta el permiso de Administrador (si aparece Windows SmartScreen, haz clic en *Más información → Ejecutar de todas formas*).
4. Se abrirá automáticamente la consola en tu navegador y verás la URL para conectarte desde tu celular.

Consulta la guía paso a paso (incluyendo conexiones eléctricas seguras de 5V y modo `A001`) en **[MANUAL_USUARIO.md](MANUAL_USUARIO.md)**.

---

## Opción B: Instalación para desarrolladores (Python / `.bat`)
*Para modificar el código fuente o compilar tu propio ejecutable `LuzRitmo.exe`.*

### Requisitos
* Windows 10 / 11 (64 bits) con controlador **WinUSB** para el adaptador `uDMX` (`VID 0x16C0 / PID 0x05DC`).
* **Python 3.11+** en el `PATH`.

### Ejecución desde código fuente
1. Clona o descarga el repositorio completo:
   ```powershell
   git clone https://github.com/SaulPvr35/LuzRitmo.git
   cd LuzRitmo
   ```
2. Ejecuta **`iniciar_sistema.bat`** (se auto-elevará a Administrador, verificará dependencias Python, comprobará el adaptador `uDMX`, abrirá el puerto `8090` en el Firewall y mostrará la URL local y Wi-Fi).

### Compilar el ejecutable distribuible (`LuzRitmo.exe`)
Ejecuta **`compilar_exe.bat`** para empaquetar con PyInstaller (`--onedir` + `--uac-admin`) usando `LuzRitmo.spec`. La carpeta lista para comprimir en ZIP se generará en `dist\LuzRitmo\`.

---

## Estructura del Proyecto

```text
LuzRitmo/
├── app.py                     # Punto de entrada (.py y PyInstaller .exe)
├── iniciar_sistema.bat        # Lanzador automatizado con UAC, Firewall y detección IP
├── compilar_exe.bat           # Compilador automático a dist/LuzRitmo/LuzRitmo.exe
├── LuzRitmo.spec              # Configuración PyInstaller (--onedir + --uac-admin)
├── requirements.txt           # Dependencias Python
├── LICENSE                    # Licencia MIT (Saúl Palomino, 2026)
├── THIRD_PARTY_LICENSES.md    # Atribuciones y licencias de terceros
├── MANUAL_USUARIO.md          # Guía ilustrada para usuarios principiantes
├── libs/libusb-1.0.dll        # Biblioteca USB local (LGPL-2.1)
├── data/                      # Configuración, escenas y secuencias en JSON
├── backend/                   # Motor DMX, interfaz uDMX, WASAPI Loopback y servidor Tornado
└── frontend/                  # Consola web HTML/CSS/JS plano y responsivo
```

---

## Licencias y Autoría
* **Autor:** Saúl Palomino (Johan Saul Palomino Mut) — © 2026.
* **Licencia del proyecto:** MIT (ver [LICENSE](LICENSE)).
* **Librerías de terceros:** Consulta [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) para detalles de `libusb` (LGPL-2.1), `Tornado` (Apache-2.0), `NumPy` (BSD-3-Clause) y `PyAudioWPatch`/`PortAudio` (MIT).
