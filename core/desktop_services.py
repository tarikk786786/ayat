"""core/desktop_services.py — AYAT Desktop Services: Terminal, News, Logs & Multi-Device Hub.

Provides:
1. Authorised local PowerShell execution with secret redaction and destructive-command gate.
2. Live RSS News Center (World, India, Odisha, Tech, AI, Cybersecurity, Science, etc.).
3. SQLite-backed Universal Observability & Activity Ledger (memory/ayat_logs.db).
4. Multi-Device Registration, Revocation & Notification Sharing Hub.
Created by Tarik Islam.
"""
from __future__ import annotations

import json
import platform
import re
import sqlite3
import subprocess
import time
import uuid
try:
    import defusedxml.ElementTree as ET
except ImportError:
    import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import httpx

from core.paths import data_dir

BASE_DIR = data_dir()

LOGS_DB = BASE_DIR / "memory" / "ayat_logs.db"

_SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_\-]{10,}|ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}|"
    r"gsk_[A-Za-z0-9]{10,}|nvapi-[A-Za-z0-9_\-]{10,}|hf_[A-Za-z0-9]{10,}|"
    r"AQ\.[A-Za-z0-9_\-]{10,}|Bearer\s+[A-Za-z0-9_\-\.]{10,})"
)

_DESTRUCTIVE_RE = re.compile(
    r"\b(remove-item|format-volume|stop-computer|restart-computer|del\s+/s|rmdir\s+/s|rm\s+-rf|reg\s+delete)\b",
    re.IGNORECASE,
)


def redact_secrets(text: str) -> str:
    return _SECRET_RE.sub("[REDACTED]", text or "")


# ── 1. Universal Observability & Activity Ledger ──────────────────────────────
def _logs_conn(db_path: Path = LOGS_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            ts TEXT NOT NULL,
            source TEXT NOT NULL,
            component TEXT NOT NULL,
            severity TEXT NOT NULL,
            status TEXT NOT NULL,
            duration_ms REAL NOT NULL,
            detail TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            device_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            kind TEXT NOT NULL,
            subscriptions TEXT NOT NULL,
            status TEXT NOT NULL,
            last_seen REAL NOT NULL
        )
    """)
    conn.commit()
    return conn


def log_event(
    source: str,
    component: str,
    status: str,
    detail: str = "",
    *,
    severity: str = "INFO",
    duration_ms: float = 0.0,
    db_path: Path = LOGS_DB,
) -> dict[str, Any]:
    eid = f"evt_{uuid.uuid4().hex[:10]}"
    ts = time.strftime("%Y-%m-%dT%H:%M:%S")
    safe_detail = redact_secrets(detail)[:800]
    conn = _logs_conn(db_path)
    try:
        conn.execute(
            "INSERT INTO events (id, ts, source, component, severity, status, duration_ms, detail) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (eid, ts, source, component, severity.upper(), status, round(float(duration_ms), 2), safe_detail),
        )
        conn.commit()
    finally:
        conn.close()
    return {"id": eid, "ts": ts, "source": source, "component": component, "severity": severity.upper(), "status": status, "duration_ms": duration_ms, "detail": safe_detail}


def list_events(limit: int = 50, severity: str = "", component: str = "", db_path: Path = LOGS_DB) -> list[dict[str, Any]]:
    conn = _logs_conn(db_path)
    try:
        q = "SELECT id, ts, source, component, severity, status, duration_ms, detail FROM events"
        clauses, params = [], []
        if severity:
            clauses.append("severity = ?")
            params.append(severity.upper())
        if component:
            clauses.append("component LIKE ?")
            params.append(f"%{component}%")
        if clauses:
            q += " WHERE " + " AND ".join(clauses)
        q += " ORDER BY ts DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(q, params).fetchall()
        return [
            {"id": r[0], "ts": r[1], "source": r[2], "component": r[3], "severity": r[4], "status": r[5], "duration_ms": r[6], "detail": r[7]}
            for r in rows
        ]
    finally:
        conn.close()


# ── 2. Authorised Local PowerShell Terminal ───────────────────────────────────
def execute_terminal(
    command: str,
    *,
    cwd: str | None = None,
    approved: bool = False,
    timeout_sec: float = 15.0,
) -> dict[str, Any]:
    cmd = (command or "").strip()
    if not cmd:
        return {"ok": False, "status": "EMPTY", "exit_code": 1, "stdout": "", "stderr": "Empty command"}

    if _DESTRUCTIVE_RE.search(cmd) and not approved:
        log_event("terminal", "powershell", "BLOCKED", f"Approval required for: {cmd}", severity="WARN")
        try:
            from core import event_bus
            event_bus.publish("terminal.blocked", "desktop_services", {"cmd": redact_secrets(cmd)[:80]}, action="execute_terminal", status="BLOCKED", approval_state="approval_required", summary=f"Approval required for terminal command")
        except Exception:
            pass
        return {
            "ok": False,
            "status": "APPROVAL_REQUIRED",
            "exit_code": 403,
            "stdout": "",
            "stderr": "Destructive/privileged command blocked pending explicit approval.",
        }

    try:
        from core import event_bus, permission_broker
        if permission_broker.check_access("terminal").get("state") == "denied":
            event_bus.publish("terminal.blocked", "desktop_services", {"cmd": redact_secrets(cmd)[:80]}, action="execute_terminal", status="BLOCKED", approval_state="denied", summary="Terminal permission denied")
            return {
                "ok": False,
                "status": "PERMISSION_DENIED",
                "exit_code": 403,
                "stdout": "",
                "stderr": "Terminal execution denied in permission_broker.",
            }
    except Exception:
        pass

    work_dir = Path(cwd) if cwd else BASE_DIR
    if not work_dir.exists():
        work_dir = BASE_DIR

    t0 = time.time()
    shell_cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd] if platform.system() == "Windows" else ["sh", "-c", cmd]
    kwargs: dict[str, Any] = {"cwd": str(work_dir), "capture_output": True, "text": True, "timeout": timeout_sec}
    if platform.system() == "Windows":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        proc = subprocess.run(shell_cmd, **kwargs)
        dur = (time.time() - t0) * 1000.0
        out = redact_secrets(proc.stdout)
        err = redact_secrets(proc.stderr)
        ok = proc.returncode == 0
        log_event("terminal", "powershell", "COMPLETED" if ok else "FAILED", f"cmd={cmd[:80]} rc={proc.returncode}", severity="INFO" if ok else "ERROR", duration_ms=dur)
        try:
            from core import event_bus
            event_bus.publish("terminal.execute", "desktop_services", {"rc": proc.returncode}, action="execute_terminal", status="COMPLETED" if ok else "FAILED", duration_ms=dur, summary=redact_secrets(cmd)[:160])
        except Exception:
            pass
        return {"ok": ok, "status": "COMPLETED" if ok else "FAILED", "exit_code": proc.returncode, "duration_ms": round(dur, 1), "stdout": out, "stderr": err, "cwd": str(work_dir)}
    except subprocess.TimeoutExpired:
        dur = (time.time() - t0) * 1000.0
        log_event("terminal", "powershell", "TIMEOUT", f"Timed out: {cmd[:80]}", severity="ERROR", duration_ms=dur)
        return {"ok": False, "status": "TIMEOUT", "exit_code": -1, "duration_ms": round(dur, 1), "stdout": "", "stderr": f"Command timed out after {timeout_sec}s"}
    except Exception as e:
        return {"ok": False, "status": "ERROR", "exit_code": -1, "stdout": "", "stderr": redact_secrets(str(e))}


# ── 3. Live RSS News Center ───────────────────────────────────────────────────
NEWS_FEEDS: dict[str, tuple[str, str]] = {
    "World": ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    "India": ("BBC India", "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml"),
    "Odisha": ("Google News Odisha", "https://news.google.com/rss/search?q=Odisha&hl=en-IN&gl=IN&ceid=IN:en"),
    "Technology": ("BBC Tech", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    "Artificial Intelligence": ("Google News AI", "https://news.google.com/rss/search?q=Artificial+Intelligence&hl=en-IN&gl=IN&ceid=IN:en"),
    "Cybersecurity": ("Krebs on Security", "https://krebsonsecurity.com/feed/"),
    "Science": ("BBC Science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
    "Business": ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    "Developer news": ("Hacker News", "https://hnrss.org/frontpage"),
}


def fetch_news(category: str = "World", query: str = "", limit: int = 12, timeout: float = 8.0) -> dict[str, Any]:
    src_name, url = NEWS_FEEDS.get(category, NEWS_FEEDS["World"])
    try:
        r = httpx.get(url, timeout=timeout, follow_redirects=True, headers={"User-Agent": "AYAT-NewsCenter/1.0"})
        if r.status_code != 200:
            return {"ok": False, "category": category, "source": src_name, "error": f"HTTP {r.status_code}", "articles": []}
        root = ET.fromstring(r.text)
        articles = []
        ql = (query or "").strip().lower()
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()
            desc = re.sub(r"<[^>]+>", "", (item.findtext("description") or "")).strip()[:240]
            if ql and ql not in f"{title} {desc}".lower():
                continue
            articles.append({
                "title": title,
                "link": link,
                "published_at": pub or "Unknown",
                "source": src_name,
                "category": category,
                "summary": desc,
            })
            if len(articles) >= limit:
                break
        log_event("news", category, "OK", f"Fetched {len(articles)} articles from {src_name}")
        return {"ok": True, "category": category, "source": src_name, "articles": articles}
    except Exception as e:
        log_event("news", category, "ERROR", str(e), severity="WARN")
        return {"ok": False, "category": category, "source": src_name, "error": str(e), "articles": []}


# ── 4. Multi-Device Registration & Notification Sharing Hub ───────────────────
def register_device(name: str, kind: str = "Android", subscriptions: list[str] | None = None, db_path: Path = LOGS_DB) -> dict[str, Any]:
    did = f"dev_{uuid.uuid4().hex[:8]}"
    subs = subscriptions or ["tasks", "errors", "security"]
    conn = _logs_conn(db_path)
    try:
        conn.execute(
            "INSERT INTO devices (device_id, name, kind, subscriptions, status, last_seen) VALUES (?, ?, ?, ?, ?, ?)",
            (did, name.strip() or "Unnamed Device", kind, json.dumps(subs), "CONNECTED", time.time()),
        )
        conn.commit()
    finally:
        conn.close()
    log_event("devices", kind, "REGISTERED", f"Paired device {name} ({did})")
    return {"ok": True, "device_id": did, "name": name, "kind": kind, "subscriptions": subs, "status": "CONNECTED"}


def list_devices(db_path: Path = LOGS_DB) -> list[dict[str, Any]]:
    conn = _logs_conn(db_path)
    try:
        rows = conn.execute("SELECT device_id, name, kind, subscriptions, status, last_seen FROM devices ORDER BY last_seen DESC").fetchall()
        return [
            {"device_id": r[0], "name": r[1], "kind": r[2], "subscriptions": json.loads(r[3]), "status": r[4], "last_seen": r[5]}
            for r in rows
        ]
    finally:
        conn.close()


def revoke_device(device_id: str, db_path: Path = LOGS_DB) -> dict[str, Any]:
    conn = _logs_conn(db_path)
    try:
        cur = conn.execute("UPDATE devices SET status = 'REVOKED' WHERE device_id = ?", (device_id,))
        conn.commit()
        ok = cur.rowcount > 0
    finally:
        conn.close()
    if ok:
        log_event("devices", "security", "REVOKED", f"Revoked device {device_id}", severity="WARN")
    return {"ok": ok, "device_id": device_id}
