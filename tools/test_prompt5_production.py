"""Prompt 5 Acceptance Suite — Fresh init, DB backup/restore, 24/7 watchdog,
log rotation, HAL honesty, update check, performance profiles & diagnostic export.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_backup_validate_restore_and_prune() -> None:
    from core.ayat_store import add_message, create_backup, create_conversation, get_messages, prune_backups, restore_backup, validate_backup

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        db = td / "ayat_os.db"
        bdir = td / "backups"

        cid = create_conversation("Backup Restore Probe", db_path=db)["id"]
        add_message(cid, "user", "Before backup message", db_path=db)

        bak = create_backup(db_path=db, backup_dir=bdir)
        assert bak["ok"] is True and bak["integrity"] == "ok"
        bfile = bdir / bak["file"]
        assert validate_backup(bfile)["ok"] is True

        # Mutate DB after backup, then restore back
        add_message(cid, "user", "After backup message", db_path=db)
        assert len(get_messages(cid, db_path=db)) == 2

        restored = restore_backup(bfile, db_path=db, backup_dir=bdir)
        assert restored["ok"] is True and restored["status"] == "RESTORED"
        assert len(get_messages(cid, db_path=db)) == 1

        # Corrupt backup file must fail validation and refuse restore
        corrupt = bdir / "ayat_os_corrupt.db"
        corrupt.write_bytes(b"NOT_SQLITE_DATA")
        bad = restore_backup(corrupt, db_path=db, backup_dir=bdir)
        assert bad["ok"] is False and bad["status"] == "CORRUPT_BACKUP"

        # Prune old backups safely
        (bdir / "ayat_os_20250101_000001.db").write_bytes(bfile.read_bytes())
        (bdir / "ayat_os_20250101_000002.db").write_bytes(bfile.read_bytes())
        pr = prune_backups(keep=2, backup_dir=bdir)
        assert pr["ok"] is True and len(pr["removed"]) >= 1
    print("PASS  Database backup, PRAGMA integrity_check, safe restore & prune")


def test_watchdog_lock_and_log_rotation() -> None:
    from core.production_ops import ServiceWatchdog, SingleInstanceGuard, rotate_logs

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        guard = SingleInstanceGuard(lock_path=td / "ayat.pid")
        assert guard.acquire()["ok"] is True
        guard.release()

        ldir = td / "logs"
        ldir.mkdir()
        big_log = ldir / "runtime.log"
        big_log.write_text("X" * 5000, encoding="utf-8")
        rot = rotate_logs(log_dir=ldir, max_bytes=1024, keep=2)
        assert "runtime.log" in rot["rotated"]
        assert (ldir / "runtime.log.1").is_file()
        assert big_log.stat().st_size == 0

        wd = ServiceWatchdog(max_restarts_per_hour=2)
        assert wd.record_restart(now=1000.0)["allowed"] is True
        assert wd.record_restart(now=1010.0)["allowed"] is True
        assert wd.record_restart(now=1020.0)["allowed"] is False  # Bounded backoff protection
        tick = wd.tick(db_path=td / "wd.db")
        assert tick["ok"] is True
    print("PASS  24/7 ServiceWatchdog bounded restarts, PID lock & log rotation")


def test_hal_profiles_updater_and_ops_endpoints() -> None:
    from fastapi.testclient import TestClient
    from core.hardware_hal import probe_hardware_hal
    from core.production_ops import PERFORMANCE_PROFILES, build_diagnostic_bundle
    from core.updater import check_for_updates
    from dashboard.server import DashboardServer

    hal = probe_hardware_hal()
    assert hal["ok"] is True
    assert hal["interfaces"]["physical_buttons"]["status"] == "FUTURE_PORTABLE_ADAPTER"
    assert hal["interfaces"]["led_indicators"]["status"] == "FUTURE_PORTABLE_ADAPTER"

    upd = check_for_updates(root=ROOT)
    assert upd["ok"] is True and upd["schema_version"] >= 11

    bundle = build_diagnostic_bundle()
    assert bundle["ok"] is True and bundle["bundle_sha256"]
    raw = json.dumps(bundle)
    assert "sk-" not in raw and "ghp_" not in raw

    srv = DashboardServer()
    app = srv._build_app()
    client = TestClient(app)
    # Fail closed unauthenticated
    assert client.get("/api/ops/health").status_code == 401
    assert client.get("/api/ops/diagnostic-bundle").status_code == 401

    tok = "ops-tok"
    srv._tokens[tok] = time.time()
    h = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/ops/health", headers=h).status_code == 200
    assert client.get("/api/ops/diagnostic-bundle", headers=h).status_code == 200
    assert client.get("/api/ops/update-check", headers=h).status_code == 200
    gp = client.get("/api/ops/profile", headers=h)
    assert gp.status_code == 200 and gp.json()["profile"] in PERFORMANCE_PROFILES
    print("PASS  HAL honesty, updater check, privacy-safe diagnostic bundle & authenticated /api/ops/*")


if __name__ == "__main__":
    test_backup_validate_restore_and_prune()
    test_watchdog_lock_and_log_rotation()
    test_hal_profiles_updater_and_ops_endpoints()
    print("\nALL PROMPT 5 PRODUCTION & RELIABILITY TESTS PASSED")
