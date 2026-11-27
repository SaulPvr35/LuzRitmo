# Licencias de Terceros (Third-Party Licenses)

**LuzRitmo** utiliza y/o redistribuye los siguientes componentes de software libre y de código abierto. A continuación se detalla cada librería, su licencia, derechos de autor y enlace oficial para garantizar el cumplimiento legal en su redistribución (incluyendo el paquete compilado `LuzRitmo.exe`).

---

## 1. libusb (`libs/libusb-1.0.dll`)
* **Propósito:** Comunicación USB de bajo nivel con la interfaz DMX512 (`uDMX`, VID `0x16C0` / PID `0x05DC`) sobre el controlador nativo WinUSB de Windows.
* **Licencia:** GNU Lesser General Public License v2.1 o posterior (**LGPL-2.1-or-later**).
* **Copyright:** Copyright (c) libusb contributors.
* **Sitio oficial y código fuente:** https://libusb.info / https://github.com/libusb/libusb
* **Nota de cumplimiento LGPL-2.1:** `libusb-1.0.dll` se enlaza dinámicamente en tiempo de ejecución mediante `ctypes` sin modificaciones a la biblioteca. El usuario es libre de reemplazar `libs/libusb-1.0.dll` por cualquier versión binaria compatible de libusb 1.0 y puede obtener el código fuente íntegro desde el repositorio oficial indicado.

---

## 2. Tornado
* **Propósito:** Servidor web HTTP asíncrono y canal WebSocket de baja latencia (`/ws/dmx`) para la consola local y el control desde celular por Wi-Fi.
* **Licencia:** **Apache License 2.0** (`Apache-2.0`).
* **Copyright:** Copyright (c) The Tornado Authors / Facebook, Inc.
* **Sitio oficial:** https://www.tornadoweb.org / https://github.com/tornadoweb/tornado

---

## 3. NumPy
* **Propósito:** Procesamiento digital de señales (DSP) y Transformada Rápida de Fourier (`numpy.fft.rfft`) para el analizador de espectro y detección de beats en tiempo real.
* **Licencia:** **BSD 3-Clause License** (`BSD-3-Clause`).
* **Copyright:** Copyright (c) 2005-2026, NumPy Developers.
* **Sitio oficial:** https://numpy.org / https://github.com/numpy/numpy

---

## 4. PyAudioWPatch y PortAudio
* **Propósito:** Captura nativa de audio del sistema en Windows 11 mediante **WASAPI Loopback** (Spotify, YouTube, Apple Music, VLC y cualquier aplicación de audio de Windows).
* **Licencia:** **MIT License** (`MIT`).
* **Copyright:**
  * PyAudioWPatch: Copyright (c) s0d3s / Hubert Pham (PyAudio).
  * PortAudio: Copyright (c) 1999-2026 Ross Bencina and Phil Burk.
* **Sitios oficiales:** https://github.com/s0d3s/PyAudioWPatch / http://www.portaudio.com

---

## 5. PyInstaller *(Herramienta de empaquetado)*
* **Propósito:** Empaquetado opcional del proyecto Python en un ejecutable independiente para Windows (`LuzRitmo.exe`).
* **Licencia:** **GNU General Public License v2.0 con Bootloader Exception** (permite distribuir binarios compilados bajo licencia MIT sin restringir el código del usuario).
* **Copyright:** Copyright (c) PyInstaller Development Team.
* **Sitio oficial:** https://pyinstaller.org / https://github.com/pyinstaller/pyinstaller

---

## 6. Recursos de Interfaz Web (`frontend/`)
* La interfaz de usuario de LuzRitmo está construida con **HTML5, CSS3 y JavaScript estándar (Vanilla ES6)** y la **Web Audio API** nativa del navegador. No incluye frameworks externos, librerías de terceros ni dependencias descargadas por CDN.
