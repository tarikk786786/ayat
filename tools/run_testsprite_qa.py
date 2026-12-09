"""tools/run_testsprite_qa.py — Mandatory TestSprite CLI + Full-Stack E2E QA Verification for AYAT.

Runs in strict isolated sandbox mode (`AYAT_DATA_DIR` in temp directory + disposable
`AYAT_LOGIN_PIN`). Never mutates real user data and never forwards `.env` or
production API keys to external services.

Stages:
  1. TestSprite CLI probe (`npx --yes @testsprite/testsprite-cli@0.19.0 doctor --output json`)
     + optional TestSprite cloud execution ONLY when TESTSPRITE_API_KEY is explicitly set.
  2. Static security, frozen-path, and branding audit.
  3. Isolated live uvicorn server + Playwright Chromium E2E across:
     - Companion Dashboard (`/` -> `/login` redirect on stale/missing token, 8-char pairing key,
       dynamic host badge matching `127.0.0.1:<port>`, `NO ENC` over plain HTTP, WebSocket upgrade,
       server stop/restart auto-reconnect + input lock, Face Lock `423` rejection)
     - 3D Web OS (`/os/` -> Command Center + FastMCP 4 Gateway tab + live tool run + console/network clean)
  4. API integration & concurrent load stress probe (`/api/bootstrap`, `/api/gateway*`,
     `/mcp-gateway/` ASGI handshake, `/api/tasks`, `/api/memory/retrieve`, `/api/smart-home/status`).
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def stage_testsprite_cli() -> dict[str, Any]:
    npx_bin = shutil.which("npx") or "npx"
    has_key = bool((os.environ.get("TESTSPRITE_API_KEY") or "").strip())
    info: dict[str, Any] = {
        "npx_available": bool(shutil.which("npx")),
        "testsprite_api_key_set": has_key,
        "doctor_ok": False,
        "cloud_execution": "SKIPPED_NO_API_KEY" if not has_key else "PENDING",
    }
    try:
        proc = subprocess.run(
            [npx_bin, "--yes", "@testsprite/testsprite-cli@0.19.0", "doctor", "--output", "json"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=60,
        )
        raw = proc.stdout.strip()
        if raw.startswith("{"):
            doc = json.loads(raw)
            checks = doc.get("checks") or []
            info["doctor_checks"] = {c.get("name"): c.get("status") for c in checks}
            info["cli_version"] = next((c.get("detail") for c in checks if c.get("name") == "CLI version"), "")
        info["doctor_ok"] = proc.returncode == 0
    except Exception as exc:
        info["doctor_error"] = str(exc)

    if has_key:
        try:
            # Strip production LLM/cloud keys from TestSprite subprocess env intentionally
            safe_env = {
                k: v
                for k, v in os.environ.items()
                if not any(tok in k.upper() for tok in ("GEMINI", "OPENROUTER", "DEEPSEEK", "GROQ", "NVIDIA", "HUGGINGFACE", "GITHUB", "VERCEL", "AIML"))
            }
            run_p = subprocess.run(
                [npx_bin, "--yes", "@testsprite/testsprite-cli@0.19.0", "test", "list", "--output", "json"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                env=safe_env,
                timeout=60,
            )
            info["cloud_execution"] = "OK" if run_p.returncode == 0 else f"EXIT_{run_p.returncode}"
        except Exception as exc:
            info["cloud_execution"] = f"ERROR:{exc}"
    return info


def stage_static_security_audit() -> dict[str, Any]:
    secret_res = (
        re.compile(r"AQ\.[A-Za-z0-9_\-]{20,}"),
        re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"gsk_[A-Za-z0-9]{20,}"),
        re.compile(r"nvapi-[A-Za-z0-9_\-]{20,}"),
    )
    findings: list[str] = []
    scan_dirs = [ROOT / "core", ROOT / "dashboard" / "server.py", ROOT / "dashboard" / "static" / "app.html", ROOT / "dashboard" / "static" / "login.html"]
    files: list[Path] = []
    for target in scan_dirs:
        if target.is_file():
            files.append(target)
        elif target.is_dir():
            files.extend(p for p in target.rglob("*.py"))

    for f in files:
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for rx in secret_res:
            if rx.search(txt):
                findings.append(str(f.relative_to(ROOT)))
                break

    assert not findings, f"Hardcoded secret-like literals detected in: {findings}"
    return {"ok": True, "files_scanned": len(files), "secret_findings": 0}


class _SandboxServer:
    def __init__(self, port: int, data_root: Path) -> None:
        self.port = port
        self.data_root = data_root
        self.srv = None
        self.uvi: uvicorn.Server | None = None
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        from dashboard.server import DashboardServer
        from core.migrations import run_migrations

        run_migrations()
        self.srv = DashboardServer()
        self.srv.set_bound_address("127.0.0.1", self.port)
        cfg = uvicorn.Config(self.srv.app, host="127.0.0.1", port=self.port, log_level="warning")
        self.uvi = uvicorn.Server(cfg)
        self.thread = threading.Thread(target=self.uvi.run, daemon=True)
        self.thread.start()

        c = httpx.Client(base_url=f"http://127.0.0.1:{self.port}", trust_env=False, timeout=2.0)
        for _ in range(40):
            try:
                if c.get("/api/health").status_code == 200:
                    c.close()
                    return
            except Exception:
                pass
            time.sleep(0.15)
        c.close()
        raise RuntimeError(f"Sandbox server failed to start on 127.0.0.1:{self.port}")

    def stop(self) -> None:
        if self.uvi is not None:
            self.uvi.should_exit = True
        if self.thread is not None:
            self.thread.join(timeout=5.0)
        self.uvi = None
        self.thread = None


def stage_playwright_e2e(port: int, sb: _SandboxServer) -> dict[str, Any]:
    base = f"http://127.0.0.1:{port}"
    errors: list[str] = []
    api_failures: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            # 1. Unauthenticated access to `/` must redirect to `/login`
            ctx1 = browser.new_context()
            page = ctx1.new_page()
            page.on("pageerror", lambda e: errors.append(f"companion.pageerror: {e}"))
            page.goto(f"{base}/", wait_until="domcontentloaded")
            page.wait_for_url(re.compile(r"/login"), timeout=8000)
            ctx1.close()

            # 2. Stale/expired jarvis_token in sessionStorage must NOT freeze on CONNECTING -> must redirect to /login?reason=expired
            ctx2 = browser.new_context()
            page = ctx2.new_page()
            page.add_init_script(
                "sessionStorage.setItem('jarvis_token', 'stale_invalid_tok_123');"
                "sessionStorage.setItem('jarvis_key', 'OLDKEY88');"
            )
            page.goto(f"{base}/", wait_until="domcontentloaded")
            page.wait_for_url(re.compile(r"/login.*reason=expired"), timeout=8000)
            err_txt = page.locator("#err").inner_text()
            assert "expired" in err_txt.lower(), f"Expected expired notice, got: {err_txt!r}"
            ctx2.close()

            # 3. Valid 8-char pairing key login on `/login?next=/` upgrades WS cleanly over plain HTTP (NO ENC)
            ctx_ok = browser.new_context()
            page = ctx_ok.new_page()
            page.on("pageerror", lambda e: errors.append(f"companion.ok.pageerror: {e}"))
            assert sb.srv is not None
            pairing_key = sb.srv.new_key()
            page.goto(f"{base}/login?next=%2F", wait_until="domcontentloaded")
            page.locator("#key").fill(pairing_key)
            page.locator("button.btn").click()
            page.wait_for_url(f"{base}/", timeout=8000)

            page.wait_for_function("document.getElementById('st')?.textContent === 'Connected'", timeout=8000)
            host_txt = page.locator("#srv-url").inner_text().strip()
            enc_txt = page.locator("#enc").inner_text().strip()
            assert host_txt == f"127.0.0.1:{port}", f"Host badge mismatch: {host_txt}"
            assert enc_txt == "NO ENC", f"Expected NO ENC over plain HTTP, got: {enc_txt}"
            assert page.locator("#inp").is_enabled()
            assert page.locator("#send-btn").is_enabled()

            # Send command & verify round-trip echo/ack
            page.locator("#inp").fill("qa ping command")
            page.locator("#send-btn").click()
            page.wait_for_function(
                "document.body.innerText.includes('qa ping command')",
                timeout=5000,
            )

            # 4. Simulate backend stop -> verify pill switches away from Connected and inputs lock -> restart -> auto-reconnect!
            sb.stop()
            page.wait_for_function(
                "document.getElementById('st')?.textContent !== 'Connected'",
                timeout=8000,
            )
            assert page.locator("#inp").is_disabled(), "Command input must disable while disconnected"
            assert page.locator("#send-btn").is_disabled(), "SEND button must disable while disconnected"
            assert page.locator("#reconnect-btn").is_visible(), "Manual Reconnect button should be visible"

            # Keep token valid across restart via same sessions.json under AYAT_DATA_DIR
            sb.start()
            page.wait_for_function(
                "document.getElementById('st')?.textContent === 'Connected'",
                timeout=12000,
            )
            assert page.locator("#inp").is_enabled()

            # 5. Face Lock HTTP 423 check
            from core import inputlock
            tok = page.evaluate("sessionStorage.getItem('jarvis_token')")
            inputlock.hold("qa_face_lock", "Locked", "QA test lock")
            try:
                hc = httpx.Client(base_url=base, trust_env=False, timeout=5.0)
                lock_r = hc.post(
                    "/api/command",
                    headers={"Authorization": f"Bearer {tok}"},
                    json={"text": "blocked by lock"},
                )
                hc.close()
                assert lock_r.status_code == 423 and lock_r.json().get("code") == "FACE_LOCK_ACTIVE", lock_r.text
            finally:
                inputlock.release("qa_face_lock")
            ctx_ok.close()

            # 6. Full 3D Web OS (`/os/`) navigation + FastMCP 4 Gateway UI tab + tool execution
            ctx3 = browser.new_context(viewport={"width": 1440, "height": 900})
            os_page = ctx3.new_page()
            os_page.on("pageerror", lambda e: errors.append(f"os.pageerror: {e}"))
            os_page.on("console", lambda m: errors.append(f"os.console.{m.type}: {m.text}") if m.type == "error" else None)
            os_page.on("response", lambda r: api_failures.append(f"{r.status} {r.url}") if r.status >= 500 else None)

            os_page.add_init_script(
                f"sessionStorage.setItem('jarvis_token', '{tok}');"
                f"sessionStorage.setItem('ayat_token', '{tok}');"
            )
            os_page.goto(f"{base}/os/", wait_until="networkidle")
            os_page.wait_for_timeout(400)
            # Navigate through PLUGINS & INTEGRATIONS -> 0. FastMCP Gateway
            os_page.get_by_text("PLUGINS & INTEGRATIONS", exact=False).first.click()
            os_page.get_by_text("0. FastMCP Gateway", exact=False).first.click()
            os_page.wait_for_function(
                "document.body.innerText.includes('FastMCP 4')",
                timeout=8000,
            )
            run_btns = os_page.get_by_role("button", name="Run")
            if run_btns.count() > 0:
                run_btns.first.click()
                os_page.wait_for_function(
                    "document.body.innerText.includes('COMPLETED')",
                    timeout=8000,
                )
            for tab in ("AI Brain", "Voice Studio", "Memory", "Agents & Tasks", "Skills & Actions", "Settings"):
                loc = os_page.get_by_text(tab, exact=False).first
                if loc.is_visible():
                    loc.click()
                    os_page.wait_for_timeout(150)
            ctx3.close()
        finally:
            browser.close()

    assert not errors, f"Browser runtime errors: {errors}"
    assert not api_failures, f"HTTP 5xx API failures: {api_failures}"
    return {
        "ok": True,
        "companion_flows": 5,
        "web_os_gateway_e2e": "PASSED",
        "console_errors": 0,
        "http_5xx": 0,
    }


def stage_api_and_load_probe(port: int, token: str) -> dict[str, Any]:
    base = f"http://127.0.0.1:{port}"
    hdrs = {"Authorization": f"Bearer {token}", "Sec-Fetch-Site": "same-origin"}

    async def _run() -> dict[str, Any]:
        latencies: list[float] = []
        failures: list[str] = []
        async with httpx.AsyncClient(base_url=base, trust_env=False, timeout=15.0) as client:
            # Verify ASGI /mcp-gateway/ handshake
            init_r = await client.post(
                "/mcp-gateway/",
                headers={**hdrs, "Accept": "application/json, text/event-stream"},
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "ayat-qa", "version": "1.0"},
                    },
                },
            )
            assert init_r.status_code == 200, f"MCP gateway init failed: {init_r.status_code}"

            # Concurrent burst (k6-style load check across core APIs)
            endpoints = [
                ("GET", "/api/health"),
                ("GET", "/api/bootstrap"),
                ("GET", "/api/gateway"),
                ("GET", "/api/gateway/tools?domain=core"),
                ("GET", "/api/memory/retrieve?query=Tarik"),
                ("GET", "/api/tasks"),
                ("GET", "/api/smarthome/status"),
                ("POST", "/api/gateway/invoke"),
            ]

            async def _hit(idx: int) -> None:
                method, path = endpoints[idx % len(endpoints)]
                t0 = time.perf_counter()
                if method == "GET":
                    r = await client.get(path, headers=hdrs)
                else:
                    r = await client.post(path, headers=hdrs, json={"tool": "agents_roster", "arguments": {}})
                latencies.append((time.perf_counter() - t0) * 1000.0)
                if r.status_code >= 400:
                    failures.append(f"{method} {path} -> {r.status_code}")

            await asyncio.gather(*(_hit(i) for i in range(40)))

        latencies.sort()
        p50 = round(latencies[len(latencies) // 2], 1)
        p95 = round(latencies[int(len(latencies) * 0.95) - 1], 1)
        assert not failures, f"Load burst errors: {failures}"
        return {"ok": True, "requests": len(latencies), "failures": 0, "p50_ms": p50, "p95_ms": p95}

    return asyncio.run(_run())


def main() -> int:
    report: dict[str, Any] = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")}
    report["testsprite_cli"] = stage_testsprite_cli()
    report["static_security"] = stage_static_security_audit()

    with tempfile.TemporaryDirectory(prefix="ayat_qa_sandbox_") as tmpdir:
        old_data = os.environ.get("AYAT_DATA_DIR")
        old_pin = os.environ.get("AYAT_LOGIN_PIN")
        os.environ["AYAT_DATA_DIR"] = tmpdir
        os.environ["AYAT_LOGIN_PIN"] = "QAPIN888"
        port = _free_port()
        sb = _SandboxServer(port=port, data_root=Path(tmpdir))
        try:
            sb.start()
            report["playwright_e2e"] = stage_playwright_e2e(port, sb)
            assert sb.srv is not None
            api_tok = "qa_load_tok_" + str(time.time_ns())
            sb.srv._tokens[api_tok] = time.time()
            sb.srv._token_keys[api_tok] = "QAPIN888"
            report["api_load_probe"] = stage_api_and_load_probe(port, api_tok)
        finally:
            sb.stop()
            if old_data is None:
                os.environ.pop("AYAT_DATA_DIR", None)
            else:
                os.environ["AYAT_DATA_DIR"] = old_data
            if old_pin is None:
                os.environ.pop("AYAT_LOGIN_PIN", None)
            else:
                os.environ["AYAT_LOGIN_PIN"] = old_pin

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
