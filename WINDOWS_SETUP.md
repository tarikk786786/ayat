# WINDOWS SETUP GUIDE — AYAT × Mark-LVIII

## 1. Fresh Environment Setup
Run `scripts/setup_windows.ps1` from PowerShell:
```powershell
.\scripts\setup_windows.ps1
```

## 2. Optional Hinglish / Urdu Voice Setup
AYAT enforces **Hinglish & Urdu** for spoken output (`core/voice_router.py`, `core/voice_pipeline.py`):
- Local neural TTS options: configure **VEXYL-TTS** server (`VEXYL_URL`) or install `edge-tts` (`pip install edge-tts`), or install Windows Speech `hi-IN` / `ur-IN` female SAPI language packs.
- Without these, text chat and transcription continue working and TTS honestly reports `NO_TTS_ENGINE` (no silent fallback to English `Zira` or Hindi-only Azure Swara).

## 3. Windows Firewall & Remote Mobile Access
- `dashboard/server.py` serves HTTP on port `8765` (or configured `PORT` / `AYAT_PORT`).
- `blocking_firewall_rules()` inspects inbound Windows Defender firewall rules safely without elevating on startup.
- Mobile pairing uses time-limited keys (`DashboardServer.new_key()`) with PBKDF2-HMAC (`200_000` rounds) + AES-256-GCM command encryption on `/ws`.

## 4. Packaging `AYAT.exe`
```powershell
.\packaging\build_windows.ps1
.\packaging\smoke_windows.ps1 -CiMode
.\install_ayat_exe.ps1
```
