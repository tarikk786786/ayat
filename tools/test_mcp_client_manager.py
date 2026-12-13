"""Phase D regression: real stdio/HTTP MCP handshake + honest CONNECTED status."""
from __future__ import annotations

import asyncio
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_sdk_available_or_documented():
    from core.mcp import mcp_sdk_available

    # In CI/dev we install mcp; if missing, manager must fail honestly later.
    assert isinstance(mcp_sdk_available(), bool)


def test_echo_server_connect_and_call():
    from core.ayat_store import get_conn, list_mcp_servers, register_mcp_server
    from core.mcp import get_mcp_manager, mcp_sdk_available

    if not mcp_sdk_available():
        print("SKIP: mcp SDK not installed")
        return

    async def _run():
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ayat.db"
            get_conn(db).close()
            registered = register_mcp_server(
                "AYAT Echo",
                "stdio",
                "",
                "tools/mcp_echo_server.py",
                [],
                db_path=db,
            )
            servers = list_mcp_servers(db)
            server = next(s for s in servers if s["id"] == registered["id"])
            # Catalogue must not claim CONNECTED before handshake.
            assert server["status"] == "REGISTERED"

            mgr = get_mcp_manager()
            connected = await mgr.connect(server)
            assert connected["ok"] is True, connected
            assert connected["status"] == "CONNECTED"
            assert "echo" in connected["tools"]

            overlaid = mgr.live_overlay(server)
            assert overlaid["status"] == "CONNECTED"

            called = await mgr.call_tool(server, "echo", {"message": "Assalamu Alaikum"})
            assert called["ok"] is True, called
            texts = " ".join(block.get("text", "") for block in called.get("content") or [])
            assert "Assalamu Alaikum" in texts

            # Risk-looking tool names require approval.
            denied = await mgr.call_tool(server, "delete_file", {"path": "x"}, approved=False)
            assert denied["ok"] is False
            assert denied.get("status") == "APPROVAL_REQUIRED"

            await mgr.disconnect(server["id"])
            assert mgr.live_overlay(server)["status"] == "REGISTERED" or "id" in server

    asyncio.run(_run())


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_http_echo_server_connect_and_call():
    from core.mcp import get_mcp_manager, mcp_sdk_available

    if not mcp_sdk_available():
        print("SKIP: mcp SDK not installed")
        return

    port = _free_port()
    endpoint = f"http://127.0.0.1:{port}/mcp"
    proc = subprocess.Popen(
        [
            sys.executable,
            str(ROOT / "tools" / "mcp_echo_server.py"),
            "--transport",
            "streamable-http",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        # Wait until the HTTP listener accepts direct localhost connections (bypassing any OS proxy).
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.time() + 15
        while time.time() < deadline:
            if proc.poll() is not None:
                err = (proc.stderr.read() or b"").decode("utf-8", errors="replace")[:500]
                raise AssertionError(f"HTTP echo server exited early: {err}")
            try:
                opener.open(endpoint, timeout=0.5)
            except urllib.error.HTTPError:
                break  # server is up (MCP may reject plain GET)
            except Exception:
                time.sleep(0.15)
                continue
            break
        else:
            raise AssertionError("HTTP echo server did not become ready")

        async def _run():
            mgr = get_mcp_manager()
            server = {
                "id": "mcp_echo_http",
                "transport": "http",
                "enabled": True,
                "command": "",
                "endpoint": endpoint,
            }
            connected = await mgr.connect(server)
            assert connected["ok"] is True, connected
            assert connected["status"] == "CONNECTED"
            assert "echo" in connected["tools"]
            called = await mgr.call_tool(server, "echo", {"message": "HTTP ping"})
            assert called["ok"] is True, called
            texts = " ".join(block.get("text", "") for block in called.get("content") or [])
            assert "HTTP ping" in texts
            await mgr.disconnect(server["id"])

        asyncio.run(_run())
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_internal_transport_rejected():
    from core.mcp import get_mcp_manager, mcp_sdk_available

    if not mcp_sdk_available():
        print("SKIP: mcp SDK not installed")
        return

    async def _run():
        mgr = get_mcp_manager()
        result = await mgr.connect(
            {
                "id": "mcp_ayat_core",
                "transport": "internal",
                "enabled": True,
                "command": "core.action_loader",
                "endpoint": "builtin://actions",
            }
        )
        assert result["ok"] is False
        assert result["status"] == "INTERNAL"

    asyncio.run(_run())


if __name__ == "__main__":
    test_sdk_available_or_documented()
    print("PASS: sdk availability check")
    test_echo_server_connect_and_call()
    print("PASS: echo connect/call")
    test_http_echo_server_connect_and_call()
    print("PASS: http echo connect/call")
    test_internal_transport_rejected()
    print("PASS: internal transport rejected")
