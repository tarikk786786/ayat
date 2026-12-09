# TROUBLESHOOTING — AYAT × Mark-LVIII

| Symptom | Root Cause | Exact Check / Resolution |
|---|---|---|
| `NO_TTS_ENGINE` on Hinglish/Urdu speech | No `hi-IN`/`ur-IN` female SAPI pack, `edge-tts`, or running `VEXYL-TTS` | Install `edge-tts` (`pip install edge-tts`), run `VEXYL-TTS`, or install Windows `hi-IN`/`ur-IN` female speech voices. Never falls back silently to `en-US` Zira. |
| `429 RESOURCE_EXHAUSTED` from Gemini | Free-tier API quota exceeded | Configure backup key or enable local runtime (`Ollama` / `LM Studio` / `llama.cpp` / `vLLM`) via `config/api_keys.json` or env vars. |
| Web OS shows `API ONLINE · AUTH REQUIRED` | Session token missing or expired | Enter PIN in header banner or sign in at `/login` (localhost dev preview requires explicit `AYAT_DEV_AUTH=1`). |
| Desktop `window_control focus` fails in background | Windows foreground lock (`SetForegroundWindow`) | Run interactively from an active foreground desktop session. |
| `qtwebview2` reports `PACKAGE_MISSING` | Optional Windows in-Qt WebView2 package not installed | Install Microsoft Edge WebView2 Evergreen Runtime + `qtwebview2` or use `OPEN EXTERNAL`. |
| Phone dashboard cannot reach local server | Windows Firewall blocking `python.exe` / `pythonw.exe` or Public network profile | Switch network to Private or allow port `8765` in Windows Firewall (`blocking_firewall_rules()` diagnostics). |
| Git fetch TLS error (`SEC_E_UNTRUSTED_ROOT`) on Windows | Schannel root mismatch | Run `git -c http.sslBackend=openssl fetch ...`. |
