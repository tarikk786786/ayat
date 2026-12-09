# -*- mode: python ; coding: utf-8 -*-
# AYAT Windows packaging scaffold (PyInstaller).
# Build on Windows 10/11 with WebView2 runtime installed:
#   pyinstaller packaging/ayat.spec
# Output: dist/AYAT/AYAT.exe (onedir) — launches the Qt shell which hosts /os/.

block_cipher = None

a = Analysis(
    ['../main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('../dashboard/static', 'dashboard/static'),
        ('../config', 'config'),
        ('../agents', 'agents'),
        ('../plugins', 'plugins'),
        ('../actions', 'actions'),
        ('../skills', 'skills'),
        ('../core', 'core'),
        ('../gui', 'gui'),
        ('../memory', 'memory'),
        ('../providers', 'providers'),
        ('../docs', 'docs'),
    ],
    hiddenimports=[
        'PyQt6',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        'PyQt6.QtMultimedia',
        'uvicorn',
        'fastapi',
        'edge_tts',
        'mcp',
        'httpx',
        'websockets',
        'pydantic',
        'yaml',
        'numpy',
        'psutil',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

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
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AYAT',
)
