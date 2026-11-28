# Guia de Contribucion — LuzRitmo

Las contribuciones al proyecto son bienvenidas siempre que respeten la arquitectura modular, las convenciones de codigo y el estandar tecnico del repositorio.

## Convenciones del proyecto

1. **Idioma y nomenclatura:**
   - La estructura de directorios debe mantenerse en ingles (`backend/`, `frontend/`, `data/`, `libs/`).
   - Los nombres de modulos, clases, funciones, metodos y variables deben redactarse en espanol claro y descriptivo.
2. **Estilo de interfaz y documentacion:**
   - Documentacion tecnica en espanol con tono profesional y sin emojis.
   - Interfaz web de diseno plano (sin degradados) y adaptable a dispositivos de escritorio, tablet y movil.
3. **Privacidad y seguridad:**
   - No incluir datos personales, correos privados, rutas locales del sistema ni direcciones IP especificas en el codigo, configuraciones o mensajes de commit.
4. **Gestion de binarios:**
   - No subir ejecutables compilados (`.exe`), paquetes `.zip` ni carpetas generadas (`build/`, `dist/`, `__pycache__/`, `.venv/`) al arbol de codigo. Los binarios se distribuyen exclusivamente mediante GitHub Releases.

## Flujo de trabajo

1. Crea una rama a partir de `main`:
   ```bash
   git checkout -b feat/descripcion-breve
   ```
2. Realiza cambios enfocados y verifica la sintaxis antes de confirmar:
   ```powershell
   python -m py_compile app.py backend/dmx/interfaz_udmx.py backend/dmx/motor_dmx.py backend/audio/captura_sistema.py backend/server/servidor_web.py
   node --check frontend/js/motor_audio.js
   node --check frontend/js/aplicacion.js
   ```
3. Utiliza mensajes de commit siguiendo el formato Conventional Commits:
   - `feat: descripcion de nueva funcionalidad`
   - `fix: descripcion de correccion`
   - `docs: actualizacion de documentacion`
   - `chore: tareas de mantenimiento o configuracion`
4. Abre un Pull Request hacia `main` completando la plantilla del repositorio.
