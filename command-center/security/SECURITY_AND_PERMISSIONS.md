# AYAT Command Center — Security & Permissions

## Principle of Least Privilege
1. **Tauri 2 Capabilities (`desktop/capabilities/default.json`)**: Grants only window management (`minimize`, `maximize`, `set-always-on-top`, `show`, `hide`, `set-focus`) to the `main` window. Arbitrary shell/filesystem access is never exposed directly to the WebView.
2. **Isolated Terminal Service (`/api/cc/terminal`)**: All shell commands (PowerShell, CMD, WSL, Git Bash) execute through `core/command_center_api.py` with workspace scoping, secret redaction, and explicit approval required (`403 APPROVAL_REQUIRED`) for destructive commands.
3. **Scoped File Operations (`/api/cc/files/*`)**: Path traversal outside `Mark-LVIII` is blocked, `api_keys.json` and `.env` writes are forbidden, and deletions require explicit confirmation.
4. **Bearer Token Auth & Rate Limiting**: All `/api/*` and `/api/cc/*` endpoints require a valid session bearer token.
5. **Opt-In Vision & Voice**: Camera (`getUserMedia`) and microphone streams are never started automatically; both display visible active indicators and can be toggled off immediately.
