# LuminaDMX Studio

Sistema propio de control de iluminación **DMX512 (24 canales)** y **sincronización musical en tiempo real** para interfaz USB **uDMX** en Windows 11.

## Estructura del Proyecto

```text
C:\Users\palom\Documents\VSC\DMX\
├── app.py                        # Servidor principal y motor DMX a 40 Hz
├── iniciar_sistema.bat           # Lanzador directo con doble clic
├── libs/
│   └── libusb-1.0.dll            # Biblioteca USB autónoma (WinUSB)
├── data/
│   └── escenas.json              # Escenas guardadas por el usuario
├── backend/
│   ├── dmx/
│   │   ├── interfaz_udmx.py      # Comunicación USB uDMX (VID 0x16C0 / PID 0x05DC)
│   │   └── motor_dmx.py          # Hilo continuo 40Hz, mezclador 24CH, efectos y blackout
│   └── server/
│       └── servidor_web.py       # Servidor HTTP + WebSocket (Tornado)
└── frontend/
    ├── index.html                # Consola web profesional modo oscuro
    ├── css/estilos.css           # Estilos de consola y simulador LED
    └── js/
        ├── motor_audio.js        # Analizador FFT Web Audio API + detector de Beats
        └── aplicacion.js         # Controlador UI en tiempo real
```

## Cómo ejecutar

1. Asegúrate de que **QLC+** esté cerrado (WinUSB solo permite un programa conectado al uDMX a la vez).
2. Haz doble clic en `iniciar_sistema.bat` o ejecuta en PowerShell:
   ```powershell
   cd C:\Users\palom\Documents\VSC\DMX
   python app.py
   ```
3. Se abrirá automáticamente `http://127.0.0.1:8090` en tu navegador.

## Modos de Música + Luces

- **Cargar Canciones (MP3/WAV/OGG):** Reproduce música directamente desde la consola con analizador de espectro FFT y detección de golpes (Beat).
- **Audio de PC / Spotify / YouTube:** Haz clic en **"Audio de PC / Spotify / YT"**, selecciona la pestaña o pantalla donde suena tu música y marca la casilla **"Compartir audio"**.
- **Micrófono en Vivo:** Captura el sonido ambiente de la habitación.
