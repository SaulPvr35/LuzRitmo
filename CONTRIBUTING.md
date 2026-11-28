# Guia de Contribucion — LuzRitmo

## Convenciones de codigo

- Mantener la estructura de directorios en ingles (`backend/`, `frontend/`, `data/`, `libs/`).
- Escribir nombres de modulos, clases, funciones, metodos y variables en espanol.
- Mantener la separacion de responsabilidades entre hardware (`backend/dmx/`), audio (`backend/audio/`), servidor (`backend/server/`) e interfaz (`frontend/`).
- No incluir binarios compilados (`.exe`, `.zip`) ni directorios generados (`build/`, `dist/`, `__pycache__/`, `.venv/`) en los commits.

## Flujo de trabajo

1. Crear una rama desde `main`:
   ```bash
   git checkout -b feat/nombre-del-cambio
   ```
2. Verificar la sintaxis antes de confirmar los cambios:
   ```powershell
   python -m py_compile app.py backend/dmx/interfaz_udmx.py backend/dmx/motor_dmx.py backend/audio/captura_sistema.py backend/server/servidor_web.py
   node --check frontend/js/motor_audio.js
   node --check frontend/js/aplicacion.js
   ```
3. Confirmar con mensajes descriptivos (`feat:`, `fix:`, `docs:`, `chore:`) y abrir un Pull Request hacia `main`.
