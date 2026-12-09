#!/usr/bin/env python3
"""verify_push_ready.py — Gate AYAT commits before push.

Checks:
1. Working tree is either clean or only intentional paths are staged (caller decides).
2. No secret-like paths are staged or unstaged for commit.
3. Python compile of core/tools/providers/dashboard server entry.
4. Main suite (includes honesty + voice transcription).
5. Optional web build when dashboard/web files changed vs base.

Exit 0 only when all required gates pass. Never force-pushes or mutates git state.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET_PATTERNS = (
    "api_keys.json",
    ".env",
    "id_rsa",
    "id_ed25519",
    "credentials.json",
    "service-account",
    ".pem",
    ".p12",
    "token.json",
)


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        text=True,
        capture_output=True,
        timeout=timeout,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
    )


def git_output(*args: str) -> str:
    p = run(["git", *args])
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip() or f"git {' '.join(args)} failed")
    return p.stdout


def changed_paths(base: str) -> set[str]:
    paths: set[str] = set()
    for mode in (
        ["diff", "--name-only", "--cached"],
        ["diff", "--name-only"],
        ["ls-files", "--others", "--exclude-standard"],
        ["diff", "--name-only", f"{base}...HEAD"],
    ):
        out = git_output(*mode)
        paths.update(line.strip().replace("\\", "/") for line in out.splitlines() if line.strip())
    return paths


def looks_secret(path: str) -> bool:
    lower = path.lower()
    return any(tok in lower for tok in SECRET_PATTERNS)


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify AYAT tip is safe to push")
    ap.add_argument("--base", default="origin/main", help="Base ref for change detection")
    ap.add_argument("--skip-web", action="store_true", help="Skip npm build even if web changed")
    ap.add_argument("--web-only-if-changed", action="store_true", default=True)
    args = ap.parse_args()

    print("== AYAT push gate ==")
    print(f"repo: {ROOT}")
    branch = git_output("rev-parse", "--abbrev-ref", "HEAD").strip()
    tip = git_output("rev-parse", "HEAD").strip()
    print(f"branch: {branch}")
    print(f"tip: {tip}")

    paths = changed_paths(args.base)
    secrets = sorted(p for p in paths if looks_secret(p))
    if secrets:
        print("FAIL: secret-like paths present in change set:")
        for s in secrets:
            print(f"  - {s}")
        return 1
    print("PASS: no secret-like paths in change set")

    compile_targets = [
        "core",
        "tools",
        "providers",
        "dashboard/server.py",
    ]
    existing = [t for t in compile_targets if (ROOT / t).exists()]
    p = run([sys.executable, "-m", "compileall", "-q", *existing], timeout=180)
    if p.returncode != 0:
        print("FAIL: compileall")
        sys.stdout.write(p.stdout)
        sys.stderr.write(p.stderr)
        return 1
    print("PASS: compileall")

    suite = run([sys.executable, "tools/test_ayat_suite.py"], timeout=900)
    sys.stdout.write(suite.stdout)
    if suite.stderr:
        sys.stderr.write(suite.stderr)
    if suite.returncode != 0:
        print("FAIL: test_ayat_suite.py")
        return 1
    print("PASS: test_ayat_suite.py")

    web_changed = any(p.startswith("dashboard/web/") for p in paths)
    if web_changed and not args.skip_web:
        web = ROOT / "dashboard" / "web"
        npm_bin = shutil.which("npm") or "npm"
        if not (web / "node_modules").exists():
            inst = run([npm_bin, "ci"], cwd=web, timeout=600)
            if inst.returncode != 0:
                inst = run([npm_bin, "install"], cwd=web, timeout=600)
            if inst.returncode != 0:
                print("FAIL: npm install")
                sys.stdout.write(inst.stdout)
                sys.stderr.write(inst.stderr)
                return 1
        build = run([npm_bin, "run", "build"], cwd=web, timeout=600)
        sys.stdout.write(build.stdout[-4000:] if build.stdout else "")
        if build.returncode != 0:
            print("FAIL: npm run build")
            sys.stderr.write(build.stderr)
            return 1
        print("PASS: npm run build")
    else:
        print("SKIP: web build (no dashboard/web changes or --skip-web)")

    # Confirm we are not about to force-push by policy reminder
    print("POLICY: push with `git push -u origin <branch>` only — never --force")
    print("READY: verified for push")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001 — gate must never crash silently
        print(f"FAIL: {exc}")
        raise SystemExit(1)
