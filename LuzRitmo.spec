# -*- mode: python ; coding: utf-8 -*-
"""
Especificación de empaquetado PyInstaller (--onedir + --uac-admin) para LuzRitmo.exe.
Genera la carpeta distribuible dist/LuzRitmo/ lista para comprimir en ZIP.
"""

from PyInstaller.utils.hooks import collect_all

datas_extra = [
    ("frontend", "frontend"),
    ("data", "data"),
    ("libs", "libs"),
    ("LICENSE", "."),
    ("THIRD_PARTY_LICENSES.md", "."),
    ("MANUAL_USUARIO.md", "."),
    ("README.md", "."),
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
    ["app.py"],
    pathex=["."],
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
