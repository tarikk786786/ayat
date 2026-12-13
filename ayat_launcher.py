"""ayat_launcher.py — Windows Executable Launcher for AYAT OS.

Starts DB migrations + FastAPI/WebSocket DashboardServer on 127.0.0.1:8765
(or attaches to an already-running instance) and opens http://127.0.0.1:8765/os/.
"""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def _port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.6):
            return True
    except OSError:
        return False


def main() -> None:
    if getattr(sys, "frozen", False):
        base_dir = Path(sys.executable).resolve().parent
        os.chdir(base_dir)
    else:
        base_dir = Path(__file__).resolve().parent
        os.chdir(base_dir)

    if str(base_dir) not in sys.path:
        sys.path.insert(0, str(base_dir))

    from core.paths import configure_console, data_dir, ensure_data_dirs

    configure_console()

    data_root = ensure_data_dirs()

    # PyInstaller --windowed builds set sys.stdout/sys.stderr to None;
    # uvicorn's default log formatter calls sys.stderr.isatty(), so redirect to a log file.
    if sys.stdout is None or sys.stderr is None:
        log_dir = data_root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = open(log_dir / "ayat_launcher.log", "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file

    # Load .env if present (prefer writable data_root, fall back to install base_dir)
    for env_path in (data_root / ".env", base_dir / ".env"):
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

    host = os.environ.get("AYAT_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = int(os.environ.get("AYAT_PORT", "8765"))
    url = f"http://{host}:{port}/os/"

    if _port_open(host, port):
        print(f"[Launcher] Reusing existing AYAT instance on http://{host}:{port}/")
        webbrowser.open(url)
        return

    # Verify exclusive bind before handing off to uvicorn so conflicts log cleanly
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind((host, port))
    except OSError as exc:
        print(f"[Launcher] Port {host}:{port} unavailable ({exc}) — attempting reuse or fallback.")
        probe.close()
        if _port_open(host, port):
            webbrowser.open(url)
            return
        raise
    finally:
        try:
            probe.close()
        except Exception:
            pass

    from core.migrations import run_migrations
    from dashboard.server import DashboardServer
    import uvicorn

    run_migrations()
    srv = DashboardServer()
    srv.set_bound_address(host, port)
    print(f"[Launcher] Binding AYAT Dashboard: http://{host}:{port}/ (https={srv._ssl_enabled()})")

    def _open_when_ready() -> None:
        for _ in range(40):
            if _port_open(host, port):
                webbrowser.open(url)
                return
            time.sleep(0.25)

    threading.Thread(target=_open_when_ready, daemon=True).start()
    uvicorn.run(srv.app, host=host, port=port, log_level="warning", use_colors=False)


if __name__ == "__main__":
    main()
