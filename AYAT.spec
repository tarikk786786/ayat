# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

_ROOT = str(Path('.').resolve())
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

hiddenimports = ['uvicorn.logging', 'uvicorn.loops.auto', 'uvicorn.protocols.http.auto', 'uvicorn.protocols.websockets.auto', 'uvicorn.lifespan.on']
hiddenimports += collect_submodules('core')
hiddenimports += collect_submodules('dashboard')
hiddenimports += collect_submodules('providers')
hiddenimports += collect_submodules('memory')
hiddenimports += collect_submodules('gui')
hiddenimports += collect_submodules('actions')
hiddenimports += collect_submodules('plugins')
hiddenimports += collect_submodules('fastmcp', on_error='ignore')
hiddenimports += collect_submodules('mcp', filter=lambda m: not m.startswith('mcp.cli'), on_error='ignore')

datas = [
    ('dashboard/static', 'dashboard/static'),
    ('core/prompt.txt', 'core'),
    ('agents', 'agents'),
]
datas += collect_data_files('fastmcp')
datas += collect_data_files('mcp')
binaries = []

a = Analysis(
    ['ayat_launcher.py'],
    pathex=[_ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AYAT',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['config/ayat.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AYAT',
)
