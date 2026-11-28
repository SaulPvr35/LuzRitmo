# -*- mode: python ; coding: utf-8 -*-
"""
Especificacion de empaquetado PyInstaller (--onedir + --uac-admin) para LuzRitmo.exe.
Genera la carpeta distribuible dist/LuzRitmo/ lista para comprimir en ZIP.
"""

import os
from PyInstaller.utils.hooks import collect_all

RAIZ = os.path.abspath(os.path.join(SPECPATH, ".."))

datas_extra = [
    (os.path.join(RAIZ, "frontend"), "frontend"),
    (os.path.join(RAIZ, "data"), "data"),
    (os.path.join(RAIZ, "libs"), "libs"),
    (os.path.join(RAIZ, "LICENSE"), "."),
    (os.path.join(RAIZ, "THIRD_PARTY_LICENSES.md"), "."),
    (os.path.join(RAIZ, "MANUAL_USUARIO.md"), "."),
    (os.path.join(RAIZ, "README.md"), "."),
]

binaries_extra = []
hiddenimports_extra = [
    "backend",
    "backend.dmx",
    "backend.dmx.interfaz_udmx",
    "backend.dmx.motor_dmx",
    "backend.audio",
    "backend.audio.captura_sistema",
    "backend.server",
    "backend.server.servidor_web",
    "tornado",
    "tornado.web",
    "tornado.websocket",
    "tornado.ioloop",
    "numpy",
    "pyaudiowpatch",
]

for paquete in ("pyaudiowpatch",):
    d, b, h = collect_all(paquete)
    datas_extra += d
    binaries_extra += b
    hiddenimports_extra += h

a = Analysis(
    [os.path.join(RAIZ, "app.py")],
    pathex=[RAIZ],
    binaries=binaries_extra,
    datas=datas_extra,
    hiddenimports=hiddenimports_extra,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pandas", "scipy", "notebook", "jupyter"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LuzRitmo",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LuzRitmo",
)
