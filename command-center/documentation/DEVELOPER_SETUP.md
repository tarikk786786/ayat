# AYAT Command Center — Developer Setup & Known Limitations

## Developer Setup
1. Start the AYAT Backend:
   ```powershell
   cd c:\Users\tarik\Desktop\BIRIYANI\Mark-LVIII
   .\.venv\Scripts\python.exe main.py
   ```
2. Build Frontend:
   ```powershell
   cd c:\Users\tarik\Desktop\BIRIYANI\Mark-LVIII\command-center\frontend
   npm install
   npm run build
   ```
3. Build Tauri 2 Desktop App / Windows Installer:
   ```powershell
   cd c:\Users\tarik\Desktop\BIRIYANI\Mark-LVIII\command-center\desktop
   cargo tauri build
   ```

## Known Limitations
- **Global OS Shortcut (`Ctrl+Shift+Space`)**: Works inside the focused Command Center window; system-wide global hotkey registration when unfocused requires Tauri `global-shortcut` plugin configuration and OS shortcut availability.
- **VEXYL-TTS / Faster-Whisper**: Offline Windows SAPI WAV synthesis and browser Web Speech API work out of the box; VEXYL-TTS (`indic-parler-tts`) and `faster-whisper` require downloading their respective model weights and starting the VEXYL server on port `8092`.
- **WSL / Git Bash**: Available in Terminal Center only when `wsl.exe` or Git Bash (`C:\Program Files\Git\bin\bash.exe`) is installed on the host.
