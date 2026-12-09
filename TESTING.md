# TESTING — AYAT × Mark-LVIII

Reproducible verification commands on Windows (`powershell`). Full latest matrix & results: [docs/TEST_AND_VERIFICATION_MATRIX.md](docs/TEST_AND_VERIFICATION_MATRIX.md).

## Quick Quality & Push Gate

```powershell
.\.venv\Scripts\python.exe tools\verify_push_ready.py
```

Runs: secret-path scan, Python `compileall`, `tools/test_ayat_suite.py` (18 core integration checks), and `npm --prefix dashboard/web run build` (`tsc --noEmit && vite build`).

## Subsystem Suites

- **Headless Desktop Startup & Perf**: `.\.venv\Scripts\python.exe tools\test_desktop_startup.py`
- **Self-Engineering, Security Audit & Research**: `.\.venv\Scripts\python.exe tools\test_self_engineering_and_research.py`
- **Brain & Cooperative Cancellation**: `.\.venv\Scripts\python.exe tools\test_brain_and_factory.py` ; `tools\test_conversation_cancellation.py`
- **Voice Language Contract & Barge-In**: `.\.venv\Scripts\python.exe tools\test_voice_language_contract.py` ; `tools\test_voice_pipeline.py` ; `tools\test_voice_always_listening.py`
- **9-Layer Memory Facade**: `.\.venv\Scripts\python.exe tools\test_memory_facade.py`
- **FastMCP & Plugins**: `.\.venv\Scripts\python.exe tools\test_fastmcp_gateway.py` ; `tools\test_mcp_client_manager.py` ; `tools\test_plugin_catalog.py`
- **Integrations Hub**: `.\.venv\Scripts\python.exe tools\test_activepieces_gateway.py` ; `tools\test_integration_providers.py`
- **Runtime Unification & WebSocket Event Sync**: `.\.venv\Scripts\python.exe tools\test_runtime_unification.py`
- **Autonomous Workflows A–F**: `.\.venv\Scripts\python.exe tools\test_prompt4_workflows.py`
- **Full Playwright Web OS E2E**: `.\.venv\Scripts\python.exe tools\test_web_3d_os.py` ; `tools\test_ayat_complete_os.py` ; `tools\test_desktop_command_center.py`
