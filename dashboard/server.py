"""
dashboard/server.py — AYAT Local HTTP & WebSocket OS Backend

HTTPS on port 8001 with a self-signed certificate generated on first run, plus
AES-256-GCM encrypted command support and unified REST/WebSocket APIs for
desktop, web, and Android clients.
"""

import asyncio
import base64
import hashlib
import os
import re
import secrets
import socket
import string
import threading
import time
from pathlib import Path
from typing import Annotated

_DEPS_OK = False
try:
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
    from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse
    import uvicorn
    _DEPS_OK = True
except ImportError:
    pass

# python-multipart is required for file uploads — optional dependency
_UPLOAD_OK = False
try:
    from fastapi import UploadFile, File as FastAPIFile
    _UPLOAD_OK = True
except Exception:
    pass

BASE_DIR    = Path(__file__).resolve().parent.parent
STATIC_DIR  = Path(__file__).parent / "static"
# The port people TYPE, and the port the app actually runs on.
#
# They are not the same, and that is the fix for the most confusing failure
# this dashboard had. A bare `192.168.1.108:8000` typed into a phone browser is
# tried over HTTP; against a TLS listener that means the connection is accepted,
# found to carry no handshake, and closed — which Chrome reports as "refused to
# connect". The server is running perfectly and the user is told it is off.
#
# So the port people reach for answers in the protocol they reach for it with,
# and sends them one hop to the secure one. The QR code carries the secure URL
# directly, so it never takes the hop.
PORT        = 8000      # HTTP, redirects to SECURE_PORT
SECURE_PORT = 8001      # HTTPS, the dashboard itself
MAX_UPLOAD_MB = 500

# Cooperative cancellation for synchronous conversation workers.
_CHAT_TURNS: dict[str, threading.Event] = {}
_CHAT_TURNS_LOCK = threading.Lock()


def _make_uploads_dir() -> Path:
    """Return (and create) the cross-platform uploads folder."""
    for candidate in [
        Path.home() / "Downloads" / "AYAT Uploads",
        Path.home() / "Documents" / "AYAT Uploads",
        BASE_DIR / "uploads",
    ]:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            return candidate
        except Exception:
            pass
    return BASE_DIR / "uploads"


UPLOADS_DIR = _make_uploads_dir()

def _get_gemini_key() -> str | None:
    try:
        import json as _json
        with open(BASE_DIR / "config" / "api_keys.json", "r", encoding="utf-8") as f:
            return _json.load(f).get("gemini_api_key")
    except Exception:
        return None

_KEY_CHARS = [c for c in (string.ascii_uppercase + string.digits)
              if c not in ('O', 'I', 'L', '0', '1')]

# ── AES-256-CBC ───────────────────────────────────────────────────────────────
_AES_SALT = b'JARVIS-DASHBOARD-v1'


# Rounds for the pairing key -> AES key derivation.
#
# WHY THIS IS NOT ONE ROUND OF SHA-256, WHICH IS WHAT IT WAS
#     The pairing key is short because a person has to read it off a screen and
#     type it into a phone. Eight characters from a 31-letter alphabet is about
#     forty bits — fine against someone guessing at the login endpoint, which
#     is rate limited below, and NOT fine against someone who captured one
#     encrypted command and can guess offline as fast as their GPU allows.
#
#     At one round of SHA-256 that offline search is seconds. PBKDF2 at 200k
#     rounds makes each guess about five orders of magnitude more expensive
#     while costing this server ~80 ms once per session, at pairing time, where
#     nobody is waiting on a millisecond.
_KDF_ROUNDS = 200_000


def _derive_key(session_key: str) -> bytes:
    """Pairing key → 32-byte AES-256 key, deliberately slowly. See _KDF_ROUNDS."""
    return hashlib.pbkdf2_hmac(
        "sha256", session_key.encode("utf-8"), _AES_SALT, _KDF_ROUNDS, dklen=32
    )


def _decrypt(aes_key: bytes, enc_b64: str) -> str:
    """Decrypt base64(nonce[12] ‖ ciphertext‖tag) with AES-256-GCM.

    GCM RATHER THAN THE CBC THIS REPLACES
        CBC has no authentication. It hides a message and does nothing to stop
        one being CHANGED: an attacker on the same network can flip bits in the
        ciphertext and the server decrypts whatever falls out, with no way to
        tell. For a channel whose whole purpose is carrying commands to an
        assistant that opens applications and sends messages, "the text was
        secret" is the smaller half of what matters — "the text is the one that
        was sent" is the other half, and CBC never provided it.

        GCM authenticates as it decrypts. A single altered byte raises
        InvalidTag and the request is refused rather than obeyed.

    The old CBC path is not kept as a fallback on purpose. An attacker who can
    choose which format the server accepts can simply choose the weak one, and
    a downgrade left available is a downgrade that will be used.
    """
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    raw = base64.b64decode(enc_b64)
    if len(raw) < 13:
        raise ValueError("ciphertext too short to contain a nonce")
    nonce, payload = raw[:12], raw[12:]
    return AESGCM(aes_key).decrypt(nonce, payload, None).decode("utf-8")


_BLOCK_CACHE = None


def blocking_firewall_rules() -> list:
    """Inbound Windows BLOCK rules aimed at the interpreter running this app.

    Public, read-only and never elevated, so the interface can warn about the
    one failure that is invisible from inside the app: a block rule overrides
    every allow rule, so the server listens correctly and the phone still
    cannot reach it. Empty on every other platform and whenever nothing is
    blocked.

    -> [(rule name, program path), ...]
    """
    import sys
    if sys.platform != "win32":
        return []

    # Cached for the process. Reading every inbound rule costs about a second,
    # and this is called from the Qt thread when the Remote Control panel
    # opens — a second of frozen interface every time, for an answer that only
    # changes when somebody edits their firewall.
    global _BLOCK_CACHE
    if _BLOCK_CACHE is not None:
        return _BLOCK_CACHE
    import os
    import subprocess

    py_exe = sys.executable
    sibling = os.path.join(
        os.path.dirname(py_exe),
        "pythonw.exe" if py_exe.lower().endswith("python.exe") else "python.exe")
    wanted = {py_exe.lower()}
    if os.path.exists(sibling):
        wanted.add(sibling.lower())

    found: list = []
    try:
        r = subprocess.run(
            ["netsh", "advfirewall", "firewall", "show", "rule",
             "name=all", "dir=in", "verbose"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=20,
        )
        name = program = None
        for line in r.stdout.splitlines():
            if line.startswith("Rule Name:"):
                name = line.split(":", 1)[1].strip()
                program = None
            elif line.startswith("Program:"):
                program = line.split(":", 1)[1].strip().lower()
            elif line.startswith("Action:"):
                if (name and program and program in wanted
                        and line.split(":", 1)[1].strip().lower() == "block"
                        and (name, program) not in found):
                    found.append((name, program))
    except Exception as exc:
        print(f"[Dashboard] could not read the firewall rules: {exc}")
    _BLOCK_CACHE = found
    return found


_ACCESS_ASKED = False


def report_network_access(*ports: int) -> bool:
    """Read-only, never elevated: can a phone reach the dashboard? Prints why
    not. Called at startup instead of fixing anything.

    WHY STARTUP NO LONGER FIXES IT
        It used to repair the firewall on every launch, and repairing it needs
        administrator rights — so the app greeted people with Windows' "allow
        this app to make changes to your device?" dialog before it had done
        anything. On a machine where a Windows firewall popup had once been
        cancelled, that block rule came back and so did the dialog, every
        single start. For an open-source app that is the worst first
        impression available: an unexplained request for admin. The repair now
        happens only when somebody opens REMOTE CONTROL — the one feature that
        needs it — where the dialog has an obvious reason.
    """
    import sys
    if sys.platform != "win32":
        return True
    try:
        blocked = blocking_firewall_rules()
    except Exception:
        return True
    if blocked:
        print("[Dashboard] Windows Firewall is blocking this Python from the "
              "network — the phone dashboard will not connect until that is "
              "fixed. Open REMOTE CONTROL to fix it (Windows will ask once).")
        return False
    return True


def fix_network_access(*ports: int) -> None:
    """Make the dashboard reachable from the phone — at most once per run,
    and only because the user asked for the phone dashboard."""
    global _ACCESS_ASKED
    if _ACCESS_ASKED:
        return
    _ACCESS_ASKED = True
    _ensure_network_access(*ports)


def _ensure_network_access(*ports: int) -> None:
    """Cross-platform, best-effort: open port in the OS firewall for LAN access.

    Runs in a background thread. Only ever reached through fix_network_access,
    i.e. from the user opening REMOTE CONTROL — never at startup.

    Windows : writes a .bat file, runs it elevated via Windows ShellExecuteW
              (native UAC dialog, guaranteed to appear). One-time setup.
    macOS   : osascript admin dialog if the Application Firewall is on.
    Linux   : pkexec GUI → sudo -n → prints manual command as fallback.
    """
    import sys, subprocess, os, tempfile, threading

    # ── Windows ──────────────────────────────────────────────────────────────
    if sys.platform == "win32":
        import ctypes, time

        # Every port in one pass. Called once per port, this asked for
        # elevation once per port — two UAC dialogs for one dashboard, and two
        # racing .bat files whose output interleaved into contradictory
        # messages on the console.
        port_rules = {pt: f"JARVIS Dashboard Port {pt}" for pt in ports}
        prog_rule  = "JARVIS Dashboard Python"

        # BOTH interpreters, because the app runs under either one.
        #
        # THIS IS THE BUG THAT MADE THE PHONE UNREACHABLE FROM THE SHORTCUT.
        #     Started from an editor the app runs under `python.exe`. The
        #     desktop shortcut targets `pythonw.exe`, so that there is no
        #     console window — a different executable, and Windows Firewall
        #     rules are per-executable. Allowing one said nothing about the
        #     other, and the symptom was a dashboard that worked when launched
        #     one way and "refused to connect" when launched the other, on the
        #     same machine and the same network.
        py_exe = sys.executable
        _sibling = os.path.join(os.path.dirname(py_exe),
                                "pythonw.exe" if py_exe.lower().endswith("python.exe")
                                else "python.exe")
        py_exes = [py_exe] + ([_sibling] if os.path.exists(_sibling) else [])

        def _netsh_rule_exists(name: str) -> bool:
            try:
                r = subprocess.run(
                    ["netsh", "advfirewall", "firewall", "show", "rule", f"name={name}"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
                )
                return r.returncode == 0 and "No rules match" not in r.stdout
            except Exception:
                return False

        def _network_is_public() -> bool:
            try:
                r = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                     "(Get-NetConnectionProfile | "
                     "Where-Object {$_.NetworkCategory -eq 'Public'} | "
                     "Measure-Object).Count"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=6,
                )
                return r.stdout.strip() not in ("", "0")
            except Exception:
                return False

        # One implementation, at module scope — see blocking_firewall_rules().
        # There were briefly two, and they disagreed about their return type,
        # which surfaced as 'too many values to unpack' in the error path.
        blocked      = blocking_firewall_rules()
        missing_ports = [pt for pt, nm in port_rules.items()
                         if not _netsh_rule_exists(nm)]
        need_prog    = not _netsh_rule_exists(prog_rule)
        if _network_is_public():
            print("[Dashboard] This network is set to Public in Windows, which "
                  "blocks phones on it. If it is your own network, set it to "
                  "Private in Settings > Network & internet. JARVIS will not "
                  "change that for you — on public Wi-Fi it would expose this "
                  "computer.")
        need_private = False

        if blocked:
            print(f"[Dashboard] Windows is BLOCKING inbound connections to "
                  f"{', '.join(sorted(set(os.path.basename(e) for e in py_exes)))} "
                  f"({len(blocked)} block rule(s)). Your phone cannot reach the "
                  f"dashboard until those are removed — asking for permission "
                  f"to do that now.")

        if not missing_ports and not need_prog and not need_private and not blocked:
            return  # already fully configured

        # Build a .bat file — netsh + powershell, runs fast when elevated
        bat_lines = ["@echo off"]
        if need_private:
            bat_lines.append(
                'powershell -NoProfile -NonInteractive -Command "'
                'Get-NetConnectionProfile | '
                "Where-Object {$_.NetworkCategory -eq 'Public'} | "
                'Set-NetConnectionProfile -NetworkCategory Private"'
            )
        for pt in missing_ports:
            bat_lines.append(
                f'netsh advfirewall firewall add rule '
                f'name="{port_rules[pt]}" protocol=TCP dir=in '
                f'localport={pt} action=allow'
            )
        # Remove the blocks FIRST. Adding an allow rule beside a block rule
        # changes nothing at all — Windows resolves the conflict in the block's
        # favour — so this is the line that actually fixes the connection.
        for rule_name in blocked:
            bat_lines.append(
                f'netsh advfirewall firewall delete rule '
                f'name="{rule_name}" dir=in'
            )

        if need_prog or blocked:
            # One allow rule per interpreter. `add rule` with an existing name
            # appends rather than replacing, so deleting first keeps this from
            # accumulating a new copy on every launch.
            bat_lines.append(
                f'netsh advfirewall firewall delete rule name="{prog_rule}" dir=in'
            )
            for exe in py_exes:
                bat_lines.append(
                    f'netsh advfirewall firewall add rule '
                    f'name="{prog_rule}" dir=in action=allow '
                    f'program="{exe}" enable=yes'
                )

        # Say what will be attempted, so a UAC prompt nobody expected has a
        # reason attached to it in the terminal.
        if blocked:
            print("[Dashboard] The Windows prompt about to appear is JARVIS "
                  "removing those block rules. Declining it leaves the phone "
                  "dashboard unreachable, and nothing else is affected.")

        bat_body = "\r\n".join(bat_lines) + "\r\n"
        fd, bat_path = tempfile.mkstemp(suffix=".bat", prefix="jarvis_fw_")
        try:
            os.write(fd, bat_body.encode("mbcs"))   # Windows cmd.exe expects ANSI
            os.close(fd)
        except Exception:
            try:
                os.close(fd)
            except Exception:
                pass
            return

        # ── Try running directly (succeeds when already admin) ────────────────
        try:
            r = subprocess.run(
                [bat_path], capture_output=True, timeout=8, shell=True
            )
            if r.returncode == 0:
                print(f"[Dashboard] Firewall configured for {', '.join(str(pt) for pt in ports)}.")
                try:
                    os.unlink(bat_path)
                except Exception:
                    pass
                return
        except Exception:
            pass

        # ── ShellExecuteW: native UAC elevation (most reliable on Windows) ────
        # ShellExecuteW with verb "runas" always shows the UAC dialog regardless
        # of UAC level settings. Non-blocking — uvicorn is already running.
        print("[Dashboard] One-time network setup required.")
        print("[Dashboard] >>> A Windows security dialog will appear — click 'Yes' <<<")
        try:
            ret = ctypes.windll.shell32.ShellExecuteW(
                None,       # hwnd  (no parent window)
                "runas",    # verb  (request elevation)
                bat_path,   # file  (our .bat)
                None,       # params
                None,       # working dir
                0,          # SW_HIDE (run without a visible cmd window)
            )
            if int(ret) > 32:
                # ShellExecuteW returns immediately; bat finishes in ~1 second.
                # Sleep briefly so the rules are in place before the first retry.
                time.sleep(2)
                # CHECK, DO NOT ASSUME. ShellExecuteW succeeding means the
                # dialog was accepted, not that netsh did what was asked — and
                # the whole point of this release is not to report an outcome
                # nobody looked at.
                still = blocking_firewall_rules()
                if still:
                    print("[Dashboard] ⚠️  Windows is STILL blocking inbound "
                          "connections to this interpreter.")
                    print("[Dashboard] ⚠️  Remove these by hand in Windows "
                          "Defender Firewall > Inbound Rules: "
                          + ", ".join(sorted({n for n, _ in still})))
                else:
                    print(f"[Dashboard] Network setup complete — "
                          f"{', '.join(str(pt) for pt in ports)} open.")
                    print("[Dashboard] Refresh your phone browser to connect.")
            else:
                print("[Dashboard] Setup was not allowed.")
                if blocked:
                    print("[Dashboard] Your phone CANNOT reach the dashboard "
                          "until this is done: Windows has block rules for "
                          + ", ".join(sorted({n for n, _ in blocked}))
                          + " which override every allow rule.")
                    print("[Dashboard] Either restart JARVIS and accept the "
                          "prompt, or delete those rules in Windows Defender "
                          "Firewall > Inbound Rules.")
                else:
                    print("[Dashboard] Phone connections may fail until JARVIS "
                          "is run as Administrator.")
        except Exception as e:
            print(f"[Dashboard] Firewall setup error: {e}")
        finally:
            # Cleanup after the bat has had time to run
            def _cleanup(path: str) -> None:
                time.sleep(5)
                try:
                    os.unlink(path)
                except Exception:
                    pass
            threading.Thread(target=_cleanup, args=(bat_path,), daemon=True).start()
        return

    # ── macOS ─────────────────────────────────────────────────────────────────
    if sys.platform == "darwin":
        fw_ctl = "/usr/libexec/ApplicationFirewall/socketfilterfw"
        try:
            r = subprocess.run(
                [fw_ctl, "--getglobalstate"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
            )
            if "disabled" in r.stdout.lower():
                return  # firewall off — nothing to do

            py = sys.executable
            listed = subprocess.run(
                [fw_ctl, "--listapps"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
            )
            if py in listed.stdout:
                return  # already allowed

            print("[Dashboard] One-time network setup — enter your password in the macOS dialog.")
            subprocess.run(
                ["osascript", "-e",
                 f'do shell script "{fw_ctl} --add {py} && {fw_ctl} --unblockapp {py}"'
                 f' with administrator privileges'],
                timeout=60,
            )
        except Exception:
            pass  # macOS firewall is off by default — silent failure is fine
        return

    # ── Linux ─────────────────────────────────────────────────────────────────
    def _privileged(cmd: list[str]) -> bool:
        for prefix in (["pkexec"], ["sudo", "-n"]):
            try:
                r = subprocess.run(prefix + cmd, capture_output=True, timeout=30)
                if r.returncode == 0:
                    return True
            except Exception:
                pass
        return False

    try:  # ufw
        r = subprocess.run(["ufw", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
        if "active" in r.stdout.lower():
            for port in ports:
                if _privileged(["ufw", "allow", f"{port}/tcp"]):
                    print(f"[Dashboard] ufw: port {port} allowed.")
                else:
                    print(f"[Dashboard] Run manually:  sudo ufw allow {port}/tcp")
            return
    except FileNotFoundError:
        pass

    try:  # firewalld
        r = subprocess.run(
            ["firewall-cmd", "--state"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
        if "running" in r.stdout.lower():
            added_any = False
            for port in ports:
                if _privileged(["firewall-cmd", "--add-port", f"{port}/tcp", "--permanent"]):
                    added_any = True
                    print(f"[Dashboard] firewalld: port {port} allowed.")
                else:
                    print(f"[Dashboard] Run manually:  sudo firewall-cmd --add-port={port}/tcp --permanent && sudo firewall-cmd --reload")
            if added_any:
                _privileged(["firewall-cmd", "--reload"])
            return
    except FileNotFoundError:
        pass

    try:  # iptables (not persistent but works until reboot)
        r = subprocess.run(["iptables", "-L", "INPUT", "-n"], capture_output=True, timeout=5)
        if r.returncode == 0:
            for port in ports:
                if _privileged(["iptables", "-A", "INPUT", "-p", "tcp", "--dport", str(port), "-j", "ACCEPT"]):
                    print(f"[Dashboard] iptables: port {port} opened.")
                else:
                    print(f"[Dashboard] Run manually:  sudo iptables -A INPUT -p tcp --dport {port} -j ACCEPT")
    except FileNotFoundError:
        pass  # no iptables means firewall is probably off — nothing to do




# ── helpers ───────────────────────────────────────────────────────────────────

def _local_ip() -> str:
    """Return the best LAN-facing IPv4 address, no internet required."""
    # Method 1: route trick (fast, works when internet is available)
    for probe in ("8.8.8.8", "1.1.1.1", "192.168.1.1"):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.5)
            s.connect((probe, 80))
            ip = s.getsockname()[0]
            s.close()
            if not ip.startswith("127."):
                return ip
        except Exception:
            pass

    # Method 2: hostname resolution (works offline on most systems)
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if not ip.startswith("127."):
            return ip
    except Exception:
        pass

    # Method 3: enumerate all interfaces (fully offline, no external deps)
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and not ip.startswith("169.254."):
                return ip
    except Exception:
        pass

    return "127.0.0.1"


def _ensure_certs() -> bool:
    """
    Make sure config/certs holds a TLS key pair, generating a self-signed one the
    first time the dashboard runs.

    The pair is deliberately NOT shipped in the repository. A private key that
    every user downloads is the same as having no private key at all: anyone can
    present a certificate that matches it. Generating locally gives each install
    its own key, costs about a second, and happens exactly once.

    Returns True when a usable pair exists afterwards; False leaves the caller on
    plain HTTP, which still works — the QR code simply encodes http:// instead.
    """
    certs = BASE_DIR / "config" / "certs"
    key_p = certs / "jarvis.key"
    crt_p = certs / "jarvis.crt"
    if key_p.exists() and crt_p.exists():
        return True

    try:
        import datetime
        import ipaddress
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
    except ImportError:
        print("[Dashboard] cryptography not installed — serving over plain HTTP.")
        print("[Dashboard] For HTTPS run:  pip install cryptography")
        return False

    try:
        certs.mkdir(parents=True, exist_ok=True)
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

        who = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, "AYAT Dashboard"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "AYAT"),
        ])

        # The SAN has to cover every address the phone might use: the LAN IP the
        # QR code encodes, plus localhost when testing on the machine itself.
        alt = [x509.DNSName("localhost"),
               x509.IPAddress(ipaddress.IPv4Address("127.0.0.1"))]
        try:
            lan = _local_ip()
            if not lan.startswith("127."):
                alt.append(x509.IPAddress(ipaddress.IPv4Address(lan)))
        except Exception:
            pass          # no LAN address resolvable — localhost entries still work

        # Timezone-aware UTC: datetime.utcnow() is deprecated from Python 3.12 on,
        # and the builder normalises aware values to UTC itself.
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(who)
            .issuer_name(who)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=3650))
            .add_extension(x509.SubjectAlternativeName(alt), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .sign(key, hashes.SHA256())
        )

        key_p.write_bytes(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))
        crt_p.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

        try:
            import os as _os
            _os.chmod(key_p, 0o600)   # best effort — largely a no-op on Windows
        except Exception:
            pass

        print(f"[Dashboard] Generated a self-signed certificate for this machine: {certs}")
        return True
    except Exception as e:
        print(f"[Dashboard] Certificate generation failed ({e}) — serving over plain HTTP.")
        return False


def _read(name: str) -> str:
    return (STATIC_DIR / name).read_text(encoding="utf-8")


# ── DashboardServer ───────────────────────────────────────────────────────────

# How long an auth token stays valid, and how many failed logins an address
# gets before it has to wait.
#
# The old code had neither. A token, once issued, worked until the process
# ended — no expiry, no logout — and /login accepted unlimited guesses at the
# pairing key as fast as a script could send them. Eight characters is a large
# space, but "large" is not the same as "let them try forever": the point of a
# limit is that an attacker's cost grows while a person who mistypes their key
# twice never notices it exists.
_TOKEN_TTL_SECONDS = 12 * 3600
_LOGIN_MAX_TRIES   = 6
_LOGIN_WINDOW      = 300.0      # seconds the counter looks back over
_LOGIN_LOCKOUT     = 300.0      # seconds an address waits after using them up


class _Throttle:
    """Failed-attempt counter, per client address.

    Deliberately tiny and in memory: it protects a pairing key that is itself
    only alive for ten minutes, so nothing here needs to survive a restart.
    Successful logins clear the count, which keeps a household on one address
    from locking itself out because somebody fumbled the code once.
    """

    def __init__(self):
        self._fails: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def blocked_for(self, who: str) -> float:
        """Seconds this address must wait, or 0."""
        now = time.time()
        with self._lock:
            tries = [t for t in self._fails.get(who, []) if now - t < _LOGIN_WINDOW]
            self._fails[who] = tries
            if len(tries) < _LOGIN_MAX_TRIES:
                return 0.0
            return max(0.0, _LOGIN_LOCKOUT - (now - tries[-1]))

    def record_failure(self, who: str) -> None:
        with self._lock:
            self._fails.setdefault(who, []).append(time.time())

    def clear(self, who: str) -> None:
        with self._lock:
            self._fails.pop(who, None)


def _dispatch_orin_task(task_record: dict) -> dict:
    """Run an authorized ORIN task through AYAT's existing singleton task engine."""
    from core.orin_control_plane import dispatch_to_task_engine
    return dispatch_to_task_engine(task_record)


class DashboardServer:

    def __init__(self):
        self._ip                          = _local_ip()
        # token -> issued-at. A set had no way to expire anything; this does,
        # and `_auth` sweeps as it reads so nothing has to run a timer.
        self._tokens: dict[str, float]    = {}
        self._token_keys: dict[str, str]  = {}   # auth_token → session_key
        self._aes_cache:  dict[str, bytes]= {}   # session_key → AES bytes
        self._clients: set[WebSocket]     = set()
        self._ws_loop: asyncio.AbstractEventLoop | None = None
        self._eb_subscribed: bool         = False
        self._history: list[dict]         = []
        self._command_queue               = asyncio.Queue()
        self._wake_callback               = None
        self._connect_callback            = None
        self._pending_keys: dict[str, float] = {}
        self._throttle                    = _Throttle()
        self._device_sessions: dict[str, dict] = {}  # device_token → {session_key}
        self._bound_host: str             = ""
        self._bound_port: int             = PORT
        try:
            from core.paths import data_dir as _data_dir
            _cfg_dir = _data_dir() / "config"
        except Exception:
            _cfg_dir = BASE_DIR / "config"
        self._sessions_file: Path         = _cfg_dir / "sessions.json"
        self._load_persisted_sessions()
        self._phone_audio_queue: asyncio.Queue    = asyncio.Queue(maxsize=200)
        self._uploads_dir                 = UPLOADS_DIR
        # Set by serve() when the port could not be taken, so the UI can say
        # why the QR code leads nowhere instead of showing it regardless.
        self._bind_error: str = ""
        self._login_html                  = _read("login.html")
        self._app_html                    = _read("app.html")
        self.app                          = self._build_app()

    def _load_persisted_sessions(self) -> None:
        """Load unexpired tokens and paired devices across server restarts."""
        import json
        try:
            if not self._sessions_file.exists():
                return
            data = json.loads(self._sessions_file.read_text(encoding="utf-8"))
            now = time.time()
            for tok, issued in (data.get("tokens") or {}).items():
                if isinstance(issued, (int, float)) and now - issued <= _TOKEN_TTL_SECONDS:
                    self._tokens[tok] = float(issued)
            for tok, key in (data.get("token_keys") or {}).items():
                if tok in self._tokens and isinstance(key, str):
                    self._token_keys[tok] = key
            for dev_tok, info in (data.get("device_sessions") or {}).items():
                if isinstance(info, dict) and info.get("session_key"):
                    self._device_sessions[dev_tok] = info
        except Exception:
            pass

    def _save_persisted_sessions(self) -> None:
        """Persist active bearer tokens and device sessions to config/sessions.json."""
        import json
        try:
            self._sessions_file.parent.mkdir(parents=True, exist_ok=True)
            now = time.time()
            live_tokens = {
                tok: ts for tok, ts in self._tokens.items()
                if now - ts <= _TOKEN_TTL_SECONDS
            }
            live_keys = {k: v for k, v in self._token_keys.items() if k in live_tokens}
            payload = {
                "tokens": live_tokens,
                "token_keys": live_keys,
                "device_sessions": self._device_sessions,
            }
            self._sessions_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    # ── one-time key management ───────────────────────────────────────────

    def new_key(self, expiry_secs: int = 600) -> str:
        now = time.time()
        self._pending_keys = {k: v for k, v in self._pending_keys.items() if v > now}
        key = ''.join(secrets.choice(_KEY_CHARS) for _ in range(8))
        self._pending_keys[key] = now + expiry_secs
        return key

    @staticmethod
    def _ssl_enabled() -> bool:
        """Is HTTPS switched on? Off unless the user asked for it.

        WHY THE DEFAULT IS PLAIN HTTP, AFTER A RELEASE THAT MADE TLS MANDATORY
            The certificate has to be self-signed — there is no certificate
            authority on earth that will vouch for 192.168.1.108 — and a phone
            treats a self-signed certificate as an attack. Chrome shows a
            full-page interstitial; a QR scanner that opens links in its own
            in-app browser often shows nothing at all and offers no way to
            proceed, because those views deliberately have no "Advanced" button.

            So the practical result of requiring TLS was a dashboard nobody
            could reach, which is not a more secure product than one they can.
            The pairing key, the rate limit, the token expiry and the
            revoke-all-devices fix are all unaffected and all still apply.

            What IS lost over plain HTTP is the AES-GCM layer, because
            `crypto.subtle` does not exist outside a secure context. The page
            says so on its own badge rather than pretending, and commands then
            travel the local network in clear — which is what this dashboard
            did for every release before this one.

            Turn it on with "dashboard_https": true in config/api_keys.json if
            the network is one where that matters; the certificate is generated
            automatically and you will have to accept it once per device.
        """
        try:
            import json as _json
            with open(BASE_DIR / "config" / "api_keys.json", "r",
                      encoding="utf-8") as f:
                if not _json.load(f).get("dashboard_https"):
                    return False
        except Exception:
            return False
        certs = BASE_DIR / "config" / "certs"
        return (certs / "jarvis.key").exists() and (certs / "jarvis.crt").exists()

    def set_bound_address(self, host: str, port: int) -> None:
        self._bound_host = str(host or "").strip()
        self._bound_port = int(port)

    def get_url(self) -> str:
        """The full URL the QR code carries — always with its scheme, so a
        scanner never has to guess."""
        if self._ssl_enabled():
            return f"https://{self._ip}:{SECURE_PORT}"
        p = self._bound_port or PORT
        return f"http://{self._ip}:{p}"

    def get_manual_url(self) -> str:
        """What to type into a phone browser by hand.

        Points at the redirect port when TLS is on, because a bare `ip:port`
        typed into a browser is tried over HTTP — and HTTP against the TLS port
        looks exactly like the server being switched off. The redirector speaks
        HTTP, so it answers, and sends the browser on to the secure page.
        """
        return f"{self._ip}:{self._bound_port or PORT}"

    def _aes_key(self, session_key: str) -> bytes:
        if session_key not in self._aes_cache:
            self._aes_cache[session_key] = _derive_key(session_key)
        return self._aes_cache[session_key]

    def _decrypt(self, token: str, enc_b64: str) -> str | None:
        sk = self._token_keys.get(token)
        if not sk:
            return None
        try:
            return _decrypt(self._aes_key(sk), enc_b64)
        except Exception:
            return None

    # ── callbacks ────────────────────────────────────────────────────────

    def set_wake_callback(self, fn) -> None:
        self._wake_callback = fn

    def set_connect_callback(self, fn) -> None:
        self._connect_callback = fn

    # ── broadcast ────────────────────────────────────────────────────────

    async def broadcast(self, msg: dict) -> None:
        self._history.append(msg)
        if len(self._history) > 300:
            self._history = self._history[-300:]
        dead: set[WebSocket] = set()
        for ws in list(self._clients):
            try:
                await ws.send_json(msg)
            except Exception:
                dead.add(ws)
        self._clients -= dead

    # ── FastAPI app ───────────────────────────────────────────────────────

    def _build_app(self) -> "FastAPI":
        def _valid(tok: str) -> bool:
            """Is this token live? Expired ones are dropped as they are found,
            which keeps the sweep free and needs no background timer."""
            if not tok:
                return False
            issued = self._tokens.get(tok)
            if issued is None:
                return False
            if time.time() - issued > _TOKEN_TTL_SECONDS:
                self._tokens.pop(tok, None)
                self._token_keys.pop(tok, None)
                return False
            return True

        def _auth(req: Request) -> bool:
            return _valid(req.headers.get("authorization", "")
                          .removeprefix("Bearer ").strip())

        _gw_asgi = None
        _gw_lifespan = None
        try:
            from core.mcp.gateway import get_gateway
            _gw = get_gateway()
            _gw_asgi, _gw_lifespan = _gw.create_http_app(auth_verifier=_valid)
        except Exception as _gw_err:
            print(f"[Gateway] FastMCP mount skipped: {_gw_err}")

        app = FastAPI(docs_url=None, redoc_url=None, lifespan=_gw_lifespan)
        if _gw_asgi is not None:
            app.mount("/mcp-gateway", _gw_asgi)

        @app.middleware("http")
        async def _trace_middleware(req: Request, call_next):
            import uuid
            tid = req.headers.get("x-trace-id") or uuid.uuid4().hex[:16]
            t0 = time.time()
            resp = await call_next(req)
            dur = (time.time() - t0) * 1000.0
            try:
                resp.headers["X-Trace-Id"] = tid
                if req.url.path in ("/", "/os", "/os/", "/os/index.html", "/login"):
                    resp.headers["Cache-Control"] = "no-store, max-age=0"
                if req.url.path.startswith("/api/"):
                    from core.backend_intelligence import record_trace
                    record_trace(req.method, req.url.path, resp.status_code, dur, trace_id=tid)
            except Exception:
                pass
            return resp

        def _who(req: Request) -> str:
            """The client address a throttle counts against."""
            return (getattr(getattr(req, "client", None), "host", "") or "unknown")

        @app.get("/login", response_class=HTMLResponse)
        async def login_page():
            return HTMLResponse(self._login_html)

        @app.get("/api/health")
        async def api_health():
            dev_enabled = os.environ.get("AYAT_DEV_AUTH", "").strip().lower() in ("1", "true", "yes", "on")
            return {
                "ok": True,
                "product": "AYAT",
                "creator": "Tarik Islam",
                "dashboard_https": self._ssl_enabled(),
                "bound_port": self._bound_port,
                "dev_auth": dev_enabled,
            }

        @app.get("/api/desktop/status")
        async def api_desktop_status(req: Request):
            """Honest desktop host / WebView2 status — mirrors gui Browser + Web OS pages."""
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.desktop_browser import playwright_automation_status, webview2_status
            from core.paths import app_dir, data_dir, is_compiled

            return {
                "ok": True,
                "dual_surface": True,
                "frozen": is_compiled(),
                "data_dir": str(data_dir()),
                "app_dir": str(app_dir()),
                "browser": webview2_status(),
                "playwright_automation": playwright_automation_status(),
                "note": "Desktop Built-in Browser and Web OS Host pages live in gui/; this API is the web mirror.",
            }

        @app.get("/api/research")
        async def api_research_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            rdir = BASE_DIR / "reports"
            rdir.mkdir(parents=True, exist_ok=True)
            files = sorted(rdir.glob("*.md"), reverse=True)
            return {
                "ok": True,
                "reports": [
                    {"name": f.name, "size": f.stat().st_size, "mtime": f.stat().st_mtime}
                    for f in files[:50]
                ],
            }

        @app.get("/api/research/{name}")
        async def api_research_read(req: Request, name: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            safe = Path(name).name
            if not safe.endswith(".md") or ".." in name or "/" in name or "\\" in name:
                return JSONResponse({"ok": False, "error": "Invalid report name"}, status_code=400)
            path = BASE_DIR / "reports" / safe
            if not path.is_file():
                return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)
            return {"ok": True, "name": safe, "content": path.read_text(encoding="utf-8", errors="replace")}

        @app.post("/api/dev/session")
        async def api_dev_session(req: Request):
            """Localhost-only session mint when AYAT_DEV_AUTH=1 (loopback + explicit env gate)."""
            who = _who(req)
            loopback = who in ("127.0.0.1", "::1", "localhost", "testclient")
            enabled = os.environ.get("AYAT_DEV_AUTH", "").strip().lower() in ("1", "true", "yes", "on")
            if not (loopback and enabled):
                return JSONResponse(
                    {
                        "ok": False,
                        "error": "Dev session disabled. Set AYAT_DEV_AUTH=1 and call from localhost, or use /login.",
                    },
                    status_code=403,
                )
            tok = secrets.token_urlsafe(32)
            self._tokens[tok] = time.time()
            self._token_keys[tok] = "DEV_LOCAL"
            return {"ok": True, "token": tok, "dev": True}

        @app.get("/api/bootstrap")
        async def api_bootstrap(req: Request):
            """Public-safe runtime state for web shells before opening WebSockets."""
            use_ssl = self._ssl_enabled()
            req_host = (req.headers.get("host") or "").strip() or f"{self._bound_host or self._ip}:{self._bound_port or PORT}"
            face_locked = False
            lock_holder = ""
            try:
                from core import inputlock
                face_locked = bool(inputlock.held())
                lock_holder = str(inputlock.holder() or "") if face_locked else ""
            except Exception:
                pass
            return JSONResponse(
                {
                    "ok": True,
                    "product": "AYAT",
                    "creator": "Tarik Islam",
                    "dashboard_https": use_ssl,
                    "encryption_required": use_ssl,
                    "protocol": req.url.scheme or ("https" if use_ssl else "http"),
                    "host": req_host,
                    "port": self._bound_port or PORT,
                    "upstream_os_port": PORT,
                    "authenticated": _auth(req),
                    "face_lock_active": face_locked,
                    "face_lock_holder": lock_holder,
                },
                headers={"Cache-Control": "no-store, max-age=0"},
            )

        @app.get("/api/session/check")
        async def api_session_check(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "reason": "invalid_or_expired"}, status_code=401)
            return {"ok": True, "authenticated": True}

        @app.get("/api/brain/status")
        async def api_brain_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.brain_orchestrator import get_brain_status
            return get_brain_status()

        @app.post("/api/brain/route")
        async def api_brain_route(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.brain_orchestrator import get_orchestrator
            return get_orchestrator().route_task(str(body.get("task_type", "main_conversation")), bool(body.get("has_vision", False)))

        @app.post("/api/brain/test")
        async def api_brain_test(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.brain_orchestrator import test_provider_connection
            return await asyncio.to_thread(test_provider_connection, str(body.get("provider_id", "")))

        @app.post("/api/brain/discover")
        async def api_brain_discover(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.brain_orchestrator import discover_provider_models
            return await asyncio.to_thread(discover_provider_models, str(body.get("provider_id", "")))

        @app.get("/api/desktop/browser")
        async def api_desktop_browser(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.desktop_browser import browser_backend_status
            return browser_backend_status()

        @app.get("/api/brain/policy")
        async def api_brain_policy_get(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from memory.config_manager import load_api_keys
            return {"ok": True, "policy_mode": str(load_api_keys().get("policy_mode", "balanced") or "balanced")}

        @app.post("/api/brain/policy")
        async def api_brain_policy_set(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            mode = str(body.get("policy_mode", "balanced")).strip().lower()
            if mode not in ("strict", "balanced", "flexible"):
                return JSONResponse({"ok": False, "error": "Invalid policy_mode"}, status_code=400)
            from memory.config_manager import update_config
            update_config(policy_mode=mode)
            return {"ok": True, "policy_mode": mode}

        @app.post("/api/emotion/analyze")
        async def api_emotion_analyze(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.emotion_engine import get_emotion_engine
            return get_emotion_engine().analyze(str(body.get("text", ""))).to_dict()

        @app.post("/api/voice/route")
        async def api_voice_route(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.voice_router import route_voice
            return route_voice(str(body.get("text", "")), body.get("preferred_id"))

        @app.get("/api/skills")
        async def api_skills(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.skill_registry import list_builtin_actions, list_skills
            return {"skills": list_skills(), "actions": list_builtin_actions()}

        @app.get("/api/discover")
        async def api_discover(req: Request, q: str = "", remote: bool = True):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.capability_discovery import discover_capabilities
            return discover_capabilities(q, include_remote=remote)

        @app.get("/api/audio/status")
        async def api_audio_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.audio_intelligence import AUDIO_PROFILES, select_best_devices
            sel = select_best_devices()
            # Never expose raw PortAudio indices unnecessarily
            return {
                "ok": sel["ok"],
                "status": sel["status"],
                "input_name": (sel.get("input") or {}).get("name", "UNAVAILABLE"),
                "output_name": (sel.get("output") or {}).get("name", "UNAVAILABLE"),
                "input_count": sel.get("input_count", 0),
                "output_count": sel.get("output_count", 0),
                "profiles": list(AUDIO_PROFILES.keys()),
            }

        @app.get("/api/greeting/context")
        async def api_greeting_context(req: Request, text: str = "", returning: bool = False):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.emotion_engine import detect_greeting_context
            return {"ok": True, **detect_greeting_context(text, returning_session=returning)}

        @app.get("/api/voice/stack")
        async def api_voice_stack(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.voice_router import get_local_voice_stack_status
            return {"ok": True, **get_local_voice_stack_status()}

        @app.get("/api/voice/intelligence")
        async def api_voice_intelligence(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.human_voice import list_capability_map, system_status
            return {**system_status(), "capabilities": list_capability_map()}

        @app.get("/api/voice/specialists")
        async def api_voice_specialists(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.human_voice import specialist_summary
            return specialist_summary()

        @app.get("/api/evolve/status")
        async def api_evolve_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.evolve import system_status
            return system_status()

        @app.get("/api/evolve/candidates")
        async def api_evolve_candidates(req: Request, status: str = "", limit: int = 40):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.evolve import list_candidates
            rows = list_candidates(status=status, limit=limit)
            return {"ok": True, "count": len(rows), "candidates": rows}

        @app.get("/api/evolve/runs")
        async def api_evolve_runs(req: Request, limit: int = 15):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.evolve import list_runs
            rows = list_runs(limit=limit)
            return {"ok": True, "runs": rows}

        @app.post("/api/evolve/run")
        async def api_evolve_run(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = {}
            try:
                body = await req.json()
            except Exception:
                body = {}
            queries = body.get("queries") if isinstance(body.get("queries"), list) else None
            include_remote = bool(body.get("include_remote", True))
            # Level-1 only — never accept client approval to mutate production.
            import asyncio
            from core.evolve import run_level1_cycle
            return await asyncio.to_thread(run_level1_cycle, queries, include_remote=include_remote)

        @app.post("/api/evolve/candidates/{cid}/decide")
        async def api_evolve_decide(cid: str, req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            approve = bool(body.get("approve"))
            note = str(body.get("note") or "")
            from core.evolve import decide_candidate
            return decide_candidate(cid, approve=approve, note=note)

        @app.post("/api/voice/intelligence/analyze")
        async def api_voice_intelligence_analyze(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            text = str(body.get("text") or "")
            from core.human_voice import analyze_emotion_layers, analyze_language
            from core.human_voice.prosody import resolve_prosody
            lang = analyze_language(text)
            emo = analyze_emotion_layers(text, audio_rms=float(body.get("audio_rms") or 0.0))
            pros = resolve_prosody(
                expression_style=str(emo.get("expression_style") or ""),
                voice_style=str(emo.get("voice_style") or ""),
                emotion=str(emo.get("primary_emotion") or ""),
                speed=float(body.get("speed") or 1.0),
            )
            return {"ok": True, "language": lang, "emotion": emo, "prosody": pros}

        @app.post("/api/voice/intelligence/personality")
        async def api_voice_personality(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.human_voice import list_personalities, set_active_personality
            pid = str(body.get("personality") or "").strip()
            if not pid:
                return {"ok": True, "personalities": list_personalities()}
            try:
                profile = set_active_personality(pid)
            except ValueError as exc:
                return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
            return {"ok": True, "active": profile.id, "personalities": list_personalities()}

        @app.get("/api/music/status")
        async def api_music_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.music_studio import get_music_status
            return get_music_status()

        @app.get("/api/music/radio")
        async def api_music_radio(req: Request, tag: str = "", country: str = "IN", limit: int = 12):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            import asyncio
            from core.music_studio import fetch_radio_stations
            return await asyncio.to_thread(fetch_radio_stations, tag=tag, country=country, limit=limit)

        @app.get("/api/music/discover")
        async def api_music_discover(req: Request, q: str = "", mood: str = "peaceful", lang: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            import asyncio
            from core.music_studio import build_smart_playlist, fetch_musicbrainz_recordings, scan_local_library
            mb = await asyncio.to_thread(fetch_musicbrainz_recordings, q, 6) if q else {"ok": True, "recordings": []}
            return {
                "ok": True,
                "local": scan_local_library(limit=30),
                "smart_playlist": await asyncio.to_thread(build_smart_playlist, mood, lang),
                "musicbrainz": mb.get("recordings", []),
            }

        @app.get("/api/music/favorites")
        async def api_music_favorites(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.music_studio import list_favorites
            return {"ok": True, "favorites": list_favorites()}

        @app.post("/api/music/favorite")
        async def api_music_add_favorite(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.music_studio import add_favorite
            return add_favorite(body)

        @app.post("/api/music/command")
        async def api_music_command(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.music_studio import parse_music_voice_command
            return parse_music_voice_command(str(body.get("text", "")))

        @app.get("/api/music/stream/{idx}")
        async def api_music_stream(req: Request, idx: int):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from fastapi.responses import FileResponse
            from core.music_studio import resolve_local_stream_path
            p = resolve_local_stream_path(idx)
            if not p or not p.exists():
                return JSONResponse({"ok": False, "error": "Track not found"}, status_code=404)
            return FileResponse(p)

        @app.get("/api/smarthome/status")
        async def api_smarthome_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.smart_home import get_smarthome_status
            return get_smarthome_status()

        @app.post("/api/smarthome/discover")
        async def api_smarthome_discover(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.smart_home import discover_ha_devices
            return discover_ha_devices()

        @app.post("/api/smarthome/device/pair")
        async def api_smarthome_pair(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.smart_home import pair_device
            return pair_device(
                entity_id=str(body.get("entity_id", "")),
                name=str(body.get("name", "Device")),
                room=str(body.get("room", "Living Room")),
                category=str(body.get("category", "light")),
                protocol=str(body.get("protocol", "home_assistant")),
                initial_state=str(body.get("state", "off")),
            )

        @app.post("/api/smarthome/control")
        async def api_smarthome_control(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.smart_home import control_device, parse_smarthome_voice_command
            if body.get("voice_text"):
                # Never trust a browser-supplied approval flag for physical devices.
                res = parse_smarthome_voice_command(str(body["voice_text"]), approved=False)
            else:
                res = control_device(
                    entity_id=str(body.get("entity_id", "")),
                    service=str(body.get("service", "turn_on")),
                    data=body.get("data"),
                    approved=False,
                )
            if res.get("status") == "APPROVAL_REQUIRED":
                return JSONResponse(res, status_code=403)
            return res

        @app.post("/api/smarthome/automation")
        async def api_smarthome_automation(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.smart_home import create_automation
            res = create_automation(
                auto_id=str(body.get("id", f"auto_{int(time.time())}")),
                name=str(body.get("name", "Custom Routine")),
                trigger_type=str(body.get("trigger_type", "time")),
                trigger_spec=str(body.get("trigger_spec", "")),
                action_spec=str(body.get("action_spec", "")),
                approved=False,
            )
            if res.get("status") == "APPROVAL_REQUIRED":
                return JSONResponse(res, status_code=403)
            return res

        @app.post("/api/smarthome/emergency-stop")
        async def api_smarthome_estop(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.smart_home import emergency_stop
            return emergency_stop()

        @app.get("/api/marketplace/search")
        async def api_marketplace_search(req: Request, q: str = "", category: str = "", pricing: str = "", favorites_only: bool = False):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.api_marketplace import search_marketplace
            return search_marketplace(q=q, category=category, pricing=pricing, favorites_only=favorites_only)

        @app.post("/api/marketplace/verify")
        async def api_marketplace_verify(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.api_marketplace import verify_api_health
            return verify_api_health(str(body.get("api_id", "")))

        @app.post("/api/marketplace/favorite")
        async def api_marketplace_favorite(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.api_marketplace import toggle_favorite
            return toggle_favorite(str(body.get("api_id", "")))

        @app.get("/api/marketplace/templates/{api_id}")
        async def api_marketplace_templates(req: Request, api_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.api_marketplace import generate_templates
            return generate_templates(api_id)

        @app.get("/api/orin/runtime")
        async def api_orin_runtime(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.orin_control_plane import get_runtime_profile
            return {"ok": True, **get_runtime_profile()}

        @app.post("/api/obsidian/sync")
        async def api_obsidian_sync(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.orin_control_plane import sync_obsidian_vault
            return sync_obsidian_vault(str(body.get("title", "AYAT_Note")), str(body.get("content", "")))

        @app.get("/api/capabilities/center")
        async def api_capabilities_center(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.capability_adapter import get_capability_center_state
            return get_capability_center_state()

        @app.post("/api/capabilities/github-discover")
        async def api_capabilities_gh_discover(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            import asyncio
            body = await req.json()
            from core.capability_adapter import discover_github_capabilities
            return await asyncio.to_thread(discover_github_capabilities, str(body.get("query", "")), int(body.get("limit", 8)))

        @app.post("/api/capabilities/adapt")
        async def api_capabilities_adapt(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.capability_adapter import adapt_capability
            res = adapt_capability(
                cap_id=str(body.get("cap_id", "")),
                name=str(body.get("name", "")),
                purpose=str(body.get("purpose", "")),
                cap_type=str(body.get("cap_type", "skill")),
                repo_full_name=str(body.get("repo_full_name", "")),
                dependencies=body.get("dependencies"),
                license_id=str(body.get("license", "MIT")),
                approved=False,
            )
            if res.get("status") == "APPROVAL_REQUIRED":
                return JSONResponse(res, status_code=403)
            return res

        @app.post("/api/capabilities/toggle")
        async def api_capabilities_toggle(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.capability_adapter import toggle_capability
            return toggle_capability(str(body.get("cap_id", "")), bool(body.get("enabled", True)))

        @app.post("/api/capabilities/rollback")
        async def api_capabilities_rollback(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.capability_adapter import rollback_capability
            return rollback_capability(str(body.get("cap_id", "")))

        @app.post("/api/capabilities/test")
        async def api_capabilities_test(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.capability_adapter import run_capability_sandbox_test
            return run_capability_sandbox_test(str(body.get("cap_id", "")))

        @app.get("/api/migrations")
        async def api_migrations(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.migrations import run_migrations
            return run_migrations()

        @app.get("/api/events")
        async def api_events(req: Request, limit: int = 40, topic: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.event_bus import list_events
            return {"ok": True, "events": list_events(limit=limit, topic=topic)}

        @app.get("/api/events/stream")
        async def api_events_stream(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.event_bus import recent_ring_events, subscribe, unsubscribe

            q: asyncio.Queue = asyncio.Queue(maxsize=100)
            loop = asyncio.get_running_loop()

            def _on_ev(ev: dict):
                try:
                    loop.call_soon_threadsafe(lambda: q.put_nowait(ev) if not q.full() else None)
                except Exception:
                    pass

            subscribe(_on_ev)

            async def _gen():
                try:
                    yield f"data: {json.dumps({'type': 'snapshot', 'events': recent_ring_events(15)})}\n\n"
                    while True:
                        if await req.is_disconnected():
                            break
                        try:
                            ev = await asyncio.wait_for(q.get(), timeout=15.0)
                            yield f"data: {json.dumps({'type': 'event', 'event': ev})}\n\n"
                        except asyncio.TimeoutError:
                            yield ": keepalive\n\n"
                finally:
                    unsubscribe(_on_ev)

            return StreamingResponse(_gen(), media_type="text/event-stream")

        @app.get("/api/islamic")
        async def api_islamic(req: Request, q: str = "", category: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.islamic_knowledge import (
                ASMA_AL_HUSNA_SAMPLE,
                ISLAMIC_VALUES,
                VERIFIED_ENTRIES,
                approx_hijri_date,
                approx_prayer_times,
                qibla_bearing,
            )

            ql = (q or "").strip().lower()
            cat = (category or "").strip().lower()
            filtered = []
            for item in VERIFIED_ENTRIES:
                if cat and cat != "all" and item.get("category", "").lower() != cat:
                    continue
                if ql:
                    blob = " ".join(str(v) for v in item.values()).lower()
                    if ql not in blob:
                        continue
                filtered.append(item)

            # Default India reference coordinates (Bhubaneswar / IST) when no GPS granted
            bearing = round(qibla_bearing(20.2961, 85.8245), 1)
            salah = approx_prayer_times(20.2961, 85.8245, tz_offset_hours=5.5)
            return {
                "ok": True,
                "hijri": approx_hijri_date(),
                "qibla": {"bearing_deg": bearing, "city": "India (IST ref)"},
                "salah": salah,
                "values": [{"name": k, "meaning": v} for k, v in ISLAMIC_VALUES],
                "asma_sample": [{"no": n, "name": a, "arabic": ar, "meaning": m} for n, a, ar, m in ASMA_AL_HUSNA_SAMPLE],
                "entries": filtered,
            }

        @app.get("/api/perception/status")
        async def api_perception_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.perception_engine import get_perception_status
            return get_perception_status()

        @app.post("/api/perception/controls")
        async def api_perception_controls(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.perception_engine import set_perception_controls
            return set_perception_controls(
                camera_enabled=body.get("camera_enabled"),
                mic_enabled=body.get("mic_enabled"),
                target_fps=body.get("target_fps"),
                retention_hours=body.get("retention_hours"),
            )

        @app.post("/api/perception/camera/capture")
        async def api_perception_capture(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.perception_engine import capture_camera_observation
            res = await asyncio.to_thread(capture_camera_observation)
            if res.get("status") == "PERMISSION_DENIED":
                return JSONResponse(res, status_code=403)
            return res

        @app.post("/api/perception/speaker/enroll")
        async def api_perception_enroll(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.perception_engine import enroll_speaker
            res = enroll_speaker(str(body.get("speaker_id", "")), str(body.get("display_name", "")), consent=bool(body.get("consent", False)))
            if res.get("status") == "CONSENT_REQUIRED":
                return JSONResponse(res, status_code=403)
            return res

        @app.post("/api/perception/purge")
        async def api_perception_purge(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.perception_engine import purge_perception_history
            return purge_perception_history()

        @app.post("/api/perception/emergency-stop")
        async def api_perception_estop(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.perception_engine import emergency_perception_stop
            return emergency_perception_stop()

        @app.get("/api/permissions/broker")
        async def api_permissions_broker(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.permission_broker import get_broker_inventory
            return get_broker_inventory()

        @app.post("/api/permissions/state")
        async def api_permissions_set(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.permission_broker import set_permission_state
            return set_permission_state(str(body.get("capability", "")), str(body.get("state", "")), str(body.get("scope", "")))

        @app.get("/api/connectors/center")
        async def api_connectors_center(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.connector_ecosystem import get_connector_center_state
            return get_connector_center_state()

        @app.post("/api/connectors/openapi")
        async def api_connectors_openapi(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import import_openapi_connector
            return import_openapi_connector(str(body.get("name", "OpenAPI")), body.get("spec") or {}, str(body.get("category", "Custom Integrations")))

        @app.post("/api/connectors/mcp")
        async def api_connectors_mcp(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import import_mcp_connector
            return import_mcp_connector(str(body.get("name", "MCP Server")), str(body.get("endpoint", "")), str(body.get("transport", "stdio")), body.get("scopes"))

        @app.post("/api/connectors/build")
        async def api_connectors_build(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.connector_ecosystem import build_my_own_connector
            res = build_my_own_connector(str(body.get("description", "")), approved=False)
            if res.get("status") == "APPROVAL_REQUIRED":
                return JSONResponse(res, status_code=403)
            return res

        _pending_connector_builds: dict[str, dict[str, Any]] = {}

        @app.post("/api/connectors/build/prepare")
        async def api_connectors_build_prepare(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            desc = str(body.get("description", "")).strip()
            if not desc:
                return JSONResponse({"ok": False, "error": "Description is required"}, status_code=400)
            aid = f"cbuild_{secrets.token_urlsafe(12)}"
            _pending_connector_builds[aid] = {"description": desc, "created_at": time.time()}
            return {"ok": True, "status": "PENDING_APPROVAL", "approval_id": aid, "description": desc}

        @app.post("/api/connectors/build/{approval_id}/approve")
        async def api_connectors_build_approve(req: Request, approval_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            pending = _pending_connector_builds.pop(approval_id, None)
            if not pending or time.time() - pending["created_at"] > 600:
                return JSONResponse({"ok": False, "error": "Unknown or expired build approval_id"}, status_code=404)
            from core.connector_ecosystem import build_my_own_connector
            return build_my_own_connector(pending["description"], approved=True)

        @app.post("/api/connectors/execute")
        async def api_connectors_execute(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.connector_ecosystem import execute_connector_tool
            res = execute_connector_tool(str(body.get("tool_id", "")), body.get("payload"), approved=False)
            if res.get("status") in ("APPROVAL_REQUIRED", "DISABLED", "QUARANTINED"):
                return JSONResponse(res, status_code=403)
            return res

        @app.post("/api/connectors/secret")
        async def api_connectors_secret(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import store_connector_secret
            return store_connector_secret(str(body.get("connector_id", "")), str(body.get("key_name", "")), str(body.get("value", "")))

        @app.post("/api/connectors/secret/revoke")
        async def api_connectors_secret_revoke(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import revoke_connector_secret
            return revoke_connector_secret(str(body.get("connector_id", "")), str(body.get("key_name", "")))

        @app.post("/api/connectors/toggle")
        async def api_connectors_toggle(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import toggle_connector
            return toggle_connector(str(body.get("connector_id", "")), bool(body.get("enabled", True)))

        @app.post("/api/connectors/diagnose")
        async def api_connectors_diagnose(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import diagnose_connector_health
            return await asyncio.to_thread(diagnose_connector_health, str(body.get("connector_id", "")))

        @app.post("/api/connectors/rollback")
        async def api_connectors_rollback(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.connector_ecosystem import rollback_connector
            return rollback_connector(str(body.get("connector_id", "")))

        # ── Integrations Gateway (Activepieces primary + modular providers) ───
        @app.get("/api/integrations")
        async def api_integrations_dashboard(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.integrations.providers.registry import dashboard_bundle
            return dashboard_bundle()

        @app.get("/api/integrations/providers")
        async def api_integrations_providers(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.integrations.providers.registry import list_provider_meta, probe_all
            return {"registry": list_provider_meta(), **probe_all()}

        @app.get("/api/integrations/status")
        async def api_integrations_status(req: Request, provider: str = "activepieces"):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.integrations.providers.registry import probe_one
            try:
                return probe_one(provider or "activepieces")
            except KeyError as e:
                return JSONResponse({"ok": False, "error": str(e)}, status_code=404)

        @app.post("/api/integrations/config")
        async def api_integrations_config(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            provider = str(body.get("provider") or "activepieces").strip().lower()
            if provider == "activepieces":
                from core.integrations import gateway as integ
                kwargs = {}
                if "enabled" in body:
                    kwargs["enabled"] = bool(body.get("enabled"))
                if "base_url" in body:
                    kwargs["base_url"] = str(body.get("base_url") or "")
                if "mcp_path" in body:
                    kwargs["mcp_path"] = str(body.get("mcp_path") or "")
                if "project_id" in body:
                    kwargs["project_id"] = str(body.get("project_id") or "")
                if "api_key" in body and str(body.get("api_key") or "").strip():
                    kwargs["api_key"] = str(body.get("api_key"))
                if "webhook_secret" in body and str(body.get("webhook_secret") or "").strip():
                    kwargs["webhook_secret"] = str(body.get("webhook_secret"))
                if "allowed_pieces" in body and isinstance(body.get("allowed_pieces"), list):
                    kwargs["allowed_pieces"] = body.get("allowed_pieces")
                return integ.save_gateway_config(**kwargs)
            from core.integrations.providers.registry import save_provider_config
            kwargs = {}
            for key in ("enabled", "base_url", "mcp_path", "mcp_url", "runtime_token", "secret_key", "api_key", "project_id"):
                if key not in body:
                    continue
                if key == "enabled":
                    kwargs["enabled"] = bool(body.get("enabled"))
                elif key in ("api_key", "secret_key", "runtime_token"):
                    if str(body.get(key) or "").strip():
                        kwargs[key] = str(body.get(key))
                else:
                    kwargs[key] = str(body.get(key) or "")
            try:
                return save_provider_config(provider, **kwargs)
            except KeyError as e:
                return JSONResponse({"ok": False, "error": str(e)}, status_code=404)
            except TypeError as e:
                return JSONResponse({"ok": False, "error": f"bad_config_fields: {e}"}, status_code=400)

        @app.post("/api/integrations/probe")
        async def api_integrations_probe(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = {}
            try:
                body = await req.json()
            except Exception:
                body = {}
            provider = str((body or {}).get("provider") or "").strip().lower()
            from core.integrations.providers.registry import probe_all, probe_one
            if provider:
                try:
                    return probe_one(provider)
                except KeyError as e:
                    return JSONResponse({"ok": False, "error": str(e)}, status_code=404)
            return probe_all()

        @app.post("/api/integrations/invoke")
        async def api_integrations_invoke(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.integrations import gateway as integ
            # Never trust a browser-supplied approval flag for sensitive dispatch.
            result = integ.invoke_integration(
                str(body.get("piece_id") or ""),
                str(body.get("action") or ""),
                body.get("payload") if isinstance(body.get("payload"), dict) else {},
                webhook_url=str(body.get("webhook_url") or ""),
                approved=False,
            )
            if result.get("status") == "WAITING_APPROVAL":
                return JSONResponse(result, status_code=202)
            if not result.get("ok"):
                return JSONResponse(result, status_code=400)
            return result

        @app.get("/api/integrations/approvals")
        async def api_integrations_approvals(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.integrations import gateway as integ
            return {"approvals": integ.list_pending_approvals()}

        @app.post("/api/integrations/approvals/{approval_id}")
        async def api_integrations_resolve_approval(req: Request, approval_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.integrations import gateway as integ
            approve = bool(body.get("approve"))
            execute = bool(body.get("execute", True)) if approve else False
            result = integ.resolve_approval(approval_id, approve=approve, execute=execute)
            if not result.get("ok"):
                return JSONResponse(result, status_code=400)
            return result

        @app.post("/api/integrations/webhook")
        async def api_integrations_webhook(req: Request):
            # Shared-secret auth (not session token) — for Activepieces → AYAT callbacks.
            from core.integrations import gateway as integ
            body = {}
            try:
                body = await req.json()
            except Exception:
                body = {}
            secret = (
                req.headers.get("x-ayat-webhook-secret")
                or req.query_params.get("secret")
                or ""
            )
            result = integ.receive_webhook(
                body if isinstance(body, dict) else {},
                provided_secret=str(secret),
                headers={k: v for k, v in req.headers.items()},
            )
            if not result.get("ok"):
                return JSONResponse(result, status_code=401)
            return result

        @app.post("/api/terminal/run")
        async def api_terminal_run(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            import asyncio
            body = await req.json()
            from core.desktop_services import execute_terminal
            approved = bool(body.get("approved", False))
            res = await asyncio.to_thread(
                execute_terminal,
                str(body.get("command", "")),
                cwd=body.get("cwd"),
                approved=approved,
            )
            if res.get("status") == "APPROVAL_REQUIRED":
                return JSONResponse(res, status_code=403)
            return res

        @app.get("/api/news")
        async def api_news(req: Request, category: str = "World", q: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.desktop_services import NEWS_FEEDS, fetch_news
            res = fetch_news(category=category, query=q)
            res["categories"] = list(NEWS_FEEDS.keys())
            return res

        @app.get("/api/logs")
        async def api_logs(req: Request, limit: int = 40, severity: str = "", component: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.desktop_services import list_events as _desktop_logs
            from core.event_bus import list_events as _bus_events

            unified: list[dict] = []
            for ev in _bus_events(limit=limit):
                comp = str(ev.get("component") or ev.get("source") or "runtime")
                if component and component.lower() not in comp.lower():
                    continue
                sev = "ERROR" if ev.get("error") else "INFO"
                if severity and severity.upper() != sev:
                    continue
                unified.append({
                    "id": ev.get("event_id") or ev.get("id") or "",
                    "ts": str(ev.get("ts") or ""),
                    "source": ev.get("source") or "event_bus",
                    "component": comp,
                    "action": ev.get("action") or ev.get("topic") or "",
                    "severity": sev,
                    "status": ev.get("status") or "RECORDED",
                    "duration_ms": float(ev.get("duration_ms") or 0.0),
                    "detail": str(ev.get("summary") or ev.get("error") or ev.get("topic") or ""),
                })
            for row in _desktop_logs(limit=limit, severity=severity, component=component):
                unified.append(row)
            unified.sort(key=lambda x: str(x.get("ts") or ""), reverse=True)
            return {"events": unified[:limit]}

        @app.get("/api/devices")
        async def api_devices(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.desktop_services import list_devices
            return {"devices": list_devices()}

        @app.post("/api/devices/register")
        async def api_device_register(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.desktop_services import register_device
            return register_device(str(body.get("name", "Android Device")), str(body.get("kind", "Android")), body.get("subscriptions"))

        @app.post("/api/devices/revoke")
        async def api_device_revoke(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.desktop_services import revoke_device
            return revoke_device(str(body.get("device_id", "")))

        @app.get("/api/observability/architecture")
        async def api_obs_arch(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.backend_intelligence import get_architecture_graph
            return get_architecture_graph()

        @app.get("/api/observability/traces")
        async def api_obs_traces(req: Request, limit: int = 50, component: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.backend_intelligence import list_traces
            return {"traces": list_traces(limit=limit, component=component)}

        @app.get("/api/observability/databases")
        async def api_obs_dbs(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.backend_intelligence import inspect_databases
            return inspect_databases()

        @app.get("/api/observability/routes")
        async def api_obs_routes(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            routes = [
                {"path": getattr(r, "path", ""), "methods": sorted(list(getattr(r, "methods", []) or []))}
                for r in app.routes if getattr(r, "path", "").startswith("/api/")
            ]
            return {"count": len(routes), "routes": routes}

        @app.get("/api/observability/system")
        async def api_obs_sys(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.backend_intelligence import get_system_snapshot
            return get_system_snapshot()

        @app.get("/api/observability/export")
        async def api_obs_export(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.backend_intelligence import export_diagnostics
            routes = [
                {"path": getattr(r, "path", ""), "methods": sorted(list(getattr(r, "methods", []) or []))}
                for r in app.routes if getattr(r, "path", "").startswith("/api/")
            ]
            return export_diagnostics(routes)

        # ── AYAT Unified OS APIs (Chat, Voice, Memory, Agents, MCP, Files, Settings) ──
        _rate_buckets: dict[str, list[float]] = {}

        def _check_rate(req: Request, bucket: str, limit: int = 30, window: float = 60.0) -> bool:
            key = f"{_who(req)}:{bucket}"
            now = time.time()
            hist = [t for t in _rate_buckets.get(key, []) if now - t < window]
            if len(hist) >= limit:
                _rate_buckets[key] = hist
                return False
            hist.append(now)
            _rate_buckets[key] = hist
            return True

        @app.post("/api/chat/cancel")
        async def api_chat_cancel(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            turn_id = str(body.get("turn_id", ""))
            if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", turn_id):
                return JSONResponse({"ok": False, "error": "Invalid turn_id"}, status_code=400)
            with _CHAT_TURNS_LOCK:
                cancel_event = _CHAT_TURNS.get(turn_id)
                if cancel_event is not None:
                    cancel_event.set()
            return {"ok": True, "cancel_requested": cancel_event is not None}

        @app.post("/api/chat")
        async def api_chat(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            if not _check_rate(req, "chat", limit=40, window=60.0):
                return JSONResponse({"ok": False, "error": "Rate limit exceeded"}, status_code=429)
            body = await req.json()
            raw_turn_id = str(body.get("turn_id") or "").strip()
            if raw_turn_id:
                if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", raw_turn_id):
                    return JSONResponse({"ok": False, "error": "Invalid turn_id"}, status_code=400)
                turn_id = raw_turn_id
            else:
                turn_id = f"ayat_{secrets.token_hex(8)}"
            cancel_event = threading.Event()
            with _CHAT_TURNS_LOCK:
                _CHAT_TURNS[turn_id] = cancel_event
            from core.conversation_engine import chat_turn
            try:
                res = await asyncio.to_thread(
                    chat_turn,
                    str(body.get("message", "")),
                    conversation_id=str(body.get("conversation_id", "default")),
                    task_type=str(body.get("task_type", "main_conversation")),
                    cancel_event=cancel_event,
                )
                if isinstance(res, dict):
                    res.setdefault("turn_id", turn_id)
                return res
            finally:
                with _CHAT_TURNS_LOCK:
                    _CHAT_TURNS.pop(turn_id, None)

        @app.get("/api/conversations")
        async def api_conversations_list(req: Request, q: str = "", limit: int = 30):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_conversations
            return {"conversations": list_conversations(query=q, limit=limit)}

        @app.post("/api/conversations")
        async def api_conversations_create(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.ayat_store import create_conversation
            return create_conversation(str(body.get("title", "New Conversation")), str(body.get("language", "Hinglish")))

        @app.get("/api/conversations/{conv_id}")
        async def api_conversation_messages(req: Request, conv_id: str, limit: int = 100):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import get_messages
            return {"conversation_id": conv_id, "messages": get_messages(conv_id, limit=limit)}

        @app.delete("/api/conversations/{conv_id}")
        async def api_conversation_delete(req: Request, conv_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import delete_conversation
            return {"ok": delete_conversation(conv_id), "conversation_id": conv_id}

        @app.post("/api/voice/synthesize")
        async def api_voice_synthesize(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            if not _check_rate(req, "tts", limit=30, window=60.0):
                return JSONResponse({"ok": False, "error": "Rate limit exceeded"}, status_code=429)
            body = await req.json()
            from core.voice_pipeline import synthesize_speech
            return await asyncio.to_thread(
                synthesize_speech,
                str(body.get("text", "")),
                preferred_voice=str(body.get("preferred_voice", "")),
                style=str(body.get("style", "warm")),
                emotion=str(body.get("emotion", "calm")),
                speed=float(body.get("speed", 1.0)),
            )

        @app.post("/api/voice/transcribe")
        async def api_voice_transcribe(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            import asyncio
            from core.voice_pipeline import transcribe_audio
            # Whisper is CPU-bound — keep it off the FastAPI event loop.
            return await asyncio.to_thread(
                transcribe_audio,
                str(body.get("audio_b64", "")),
                language_hint=str(body.get("language", "auto")),
            )

        @app.get("/api/voice/diagnostics")
        async def api_voice_diagnostics(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.voice_pipeline import voice_diagnostics
            return voice_diagnostics()

        @app.get("/api/wake/status")
        async def api_wake_status(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.wake_word import (
                _custom_model_candidates,
                active_wake_model,
                is_installed,
                is_ready,
                wake_phrase_label,
            )
            return {
                "ok": True,
                "installed": is_installed(),
                "ready": is_ready(),
                "model": active_wake_model(),
                "label": wake_phrase_label(),
                "custom_model_present": any(p.is_file() for p in _custom_model_candidates()),
                "note": "Desktop openWakeWord shares one native mic stream in main.py; do not open competing browser+native streams simultaneously.",
            }

        @app.get("/api/memory")
        async def api_memory_list(req: Request, q: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from memory.memory_manager import load_memory, search_memory
            from core.memory_facade import status as memory_status
            mem = load_memory()
            if q.strip():
                return {"query": q, "matches": search_memory(q.strip()), "memory": mem, "facade": memory_status()}
            return {"memory": mem, "facade": memory_status()}

        @app.get("/api/memory/retrieve")
        async def api_memory_retrieve(req: Request, q: str = "", limit: int = 8, domains: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.memory_facade import retrieve
            domain_list = [d.strip() for d in domains.split(",") if d.strip()] or None
            hits = retrieve(q, domains=domain_list, limit=max(1, min(int(limit or 8), 40)))
            return {"ok": True, "query": q, "hits": hits, "count": len(hits)}

        @app.post("/api/memory")
        async def api_memory_save(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            # Prefer façade when caller asks for domain-aware write with approval.
            if body.get("use_facade") or body.get("domain"):
                from core.memory_facade import write as memory_write
                return memory_write(
                    str(body.get("value") or body.get("text") or ""),
                    domain=str(body.get("domain") or "personal"),
                    key=(str(body.get("key")).strip() if body.get("key") else None),
                    category=str(body.get("category") or "notes"),
                    approved=bool(body.get("approved", False)),
                )
            from memory.memory_manager import load_memory, save_memory
            cat = str(body.get("category", "notes")).strip()
            key = str(body.get("key", "")).strip()
            val = str(body.get("value", "")).strip()
            if not key or not val:
                return JSONResponse({"ok": False, "error": "key and value required"}, status_code=400)
            mem = load_memory()
            mem.setdefault(cat, {})[key] = {"value": val[:380], "updated": time.strftime("%Y-%m-%d")}
            save_memory(mem)
            return {"ok": True, "category": cat, "key": key, "value": val[:380]}

        @app.delete("/api/memory/{category}/{key}")
        async def api_memory_delete(req: Request, category: str, key: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from memory.memory_manager import load_memory, save_memory
            mem = load_memory()
            if category in mem and key in mem[category]:
                del mem[category][key]
                save_memory(mem)
                return {"ok": True}
            return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)

        @app.get("/api/context/shared")
        async def api_shared_context(req: Request, text: str = "", agent_id: str = "ORIN"):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.prompt_context import build_shared_context
            return build_shared_context(user_text=text, agent_id=agent_id)

        @app.get("/api/agents")
        async def api_agents_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.orin_control_plane import (
                SPECIALIST_AGENTS,
                agent_presence_board,
                list_recent_tasks,
                list_specialist_profile_map,
            )
            return {
                "profile_map": list_specialist_profile_map(),
                "presence": agent_presence_board(),
                "agents": [
                    {
                        "id": a.id,
                        "name": a.name,
                        "role": a.role,
                        "access": a.access,
                        "max_autonomy_level": a.max_autonomy_level,
                    }
                    for a in SPECIALIST_AGENTS
                ],
                "recent_tasks": list_recent_tasks(limit=25),
            }

        @app.get("/api/tasks")
        async def api_tasks_list(req: Request, limit: int = 25):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.orin_control_plane import list_recent_tasks, sync_task_runtime_status
            tasks = list_recent_tasks(limit=limit)
            runtime_ids = [item for item in tasks if item.get("runtime_task_id")]
            if runtime_ids:
                from core.tasks.desktop import ensure
                task_engine = ensure()
                for item in runtime_ids:
                    runtime_task = task_engine.get(item["runtime_task_id"])
                    if runtime_task:
                        sync_task_runtime_status(item["id"], runtime_task)
                tasks = list_recent_tasks(limit=limit)
            return {"tasks": tasks}

        @app.post("/api/tasks")
        async def api_tasks_create(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.orin_control_plane import create_task
            # A request payload is never an approval signal.
            task_record = create_task(
                str(body.get("title", "Untitled Task")),
                agent_id=str(body.get("agent_id", "ORIN")),
                action=str(body.get("action", "plan")),
                approved=False,
            )
            if task_record.get("status") == "QUEUED":
                task_record.update(_dispatch_orin_task(task_record))
            return task_record

        @app.post("/api/tasks/{task_id}/approve")
        async def api_task_approve(req: Request, task_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.orin_control_plane import approve_task
            task_record = approve_task(task_id)
            if task_record is None:
                return JSONResponse({"ok": False, "error": "Task not found"}, status_code=404)
            if not task_record.get("ok"):
                return JSONResponse(task_record, status_code=409)
            dispatch = _dispatch_orin_task(task_record)
            return {"ok": True, "task_id": task_id, "status": "APPROVED", **dispatch}

        def _reject_cross_site(req: Request) -> JSONResponse | None:
            """Block cross-site state changes when Sec-Fetch-Site is present."""
            site = (req.headers.get("sec-fetch-site") or "").strip().lower()
            if site and site not in ("same-origin", "none"):
                return JSONResponse(
                    {"ok": False, "error": "Cross-site state-changing requests are blocked"},
                    status_code=403,
                )
            return None

        @app.post("/api/skills/create")
        async def api_skills_create(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.capability_factory import create_skill
            from core.capability_lifecycle import ensure_capability
            result = create_skill(
                str(body.get("name", "")),
                str(body.get("purpose", "")),
                category=str(body.get("category", "Custom")),
                permissions=body.get("permissions") or ["read"],
                instructions=str(body.get("instructions", "")),
            )
            if result.get("ok") and result.get("slug"):
                ensure_capability(result["slug"], kind="skill", initial_state="INSTALLED")
            return result

        @app.post("/api/skills/{slug}/toggle")
        async def api_skills_toggle(req: Request, slug: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.capability_factory import set_skill_enabled
            from core.capability_lifecycle import ensure_capability, get_capability, transition
            result = set_skill_enabled(slug, bool(body.get("enabled", True)))
            if result.get("ok"):
                ensure_capability(slug, kind="skill", initial_state="INSTALLED")
                current = get_capability(slug)
                enabled = bool(result.get("enabled", True))
                target = "ENABLED" if enabled else "DISABLED"
                if current and current["state"] != target:
                    # Prefer HEALTH_CHECKED → ENABLED; otherwise record best-effort.
                    if enabled and current["state"] == "INSTALLED":
                        life = {"ok": False, "error": "Enable requires HEALTH_CHECKED first (run /test)"}
                    else:
                        life = transition(
                            slug,
                            target,
                            evidence={"ui_toggle": True, "enabled": enabled},
                        )
                    result["lifecycle"] = life
            return result

        @app.post("/api/skills/{slug}/rollback")
        async def api_skills_rollback(req: Request, slug: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            from core.capability_factory import rollback_skill
            return rollback_skill(slug)

        @app.delete("/api/skills/{slug}")
        async def api_skills_delete(req: Request, slug: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            from core.capability_factory import delete_skill
            from core.capability_lifecycle import get_capability, transition
            result = delete_skill(slug)
            if result.get("ok") and get_capability(slug) is not None:
                transition(slug, "UNINSTALLED", evidence={"deleted": True})
            return result

        @app.post("/api/skills/{slug}/test")
        async def api_skills_test(req: Request, slug: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            from core.skill_registry import smoke_test_skill
            result = smoke_test_skill(slug)
            if result.get("status") == "NOT_FOUND":
                return JSONResponse(result, status_code=404)
            return result

        @app.get("/api/capabilities/lifecycle")
        async def api_capabilities_lifecycle(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.capability_lifecycle import STATES, list_capabilities
            return {"capabilities": list_capabilities(), "states": list(STATES)}

        @app.post("/api/capabilities/{slug}/transition")
        async def api_capabilities_transition(req: Request, slug: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.capability_lifecycle import ensure_capability, transition
            ensure_capability(slug, kind=str(body.get("kind") or "skill"))
            return transition(
                slug,
                str(body.get("state") or body.get("to") or ""),
                evidence=body.get("evidence") if isinstance(body.get("evidence"), dict) else {},
            )

        @app.get("/api/mcp")
        async def api_mcp_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_mcp_servers, normalize_mcp_statuses
            from core.mcp import get_mcp_manager, mcp_sdk_available
            normalize_mcp_statuses()
            mgr = get_mcp_manager()
            servers = [mgr.live_overlay(s) for s in list_mcp_servers()]
            return {
                "servers": servers,
                "sdk_installed": mcp_sdk_available(),
                "note": "REGISTERED/INTERNAL are catalogue labels. CONNECTED appears only after a successful initialize + tools/list handshake in this process.",
            }

        @app.post("/api/mcp")
        async def api_mcp_register(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.ayat_store import register_mcp_server
            return register_mcp_server(
                str(body.get("name", "Custom MCP")),
                str(body.get("transport", "http")),
                str(body.get("endpoint", "")),
                str(body.get("command", "")),
                body.get("tools") or [],
            )

        @app.post("/api/mcp/{server_id}/toggle")
        async def api_mcp_toggle(req: Request, server_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.ayat_store import toggle_mcp_server
            from core.mcp import get_mcp_manager
            result = toggle_mcp_server(server_id, bool(body.get("enabled", True)))
            if result.get("ok") and not result.get("enabled", True):
                await get_mcp_manager().disconnect(server_id)
            return result

        @app.post("/api/mcp/{server_id}/connect")
        async def api_mcp_connect(req: Request, server_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            from core.ayat_store import list_mcp_servers
            from core.mcp import get_gateway, get_mcp_manager
            server = next((s for s in list_mcp_servers() if s["id"] == server_id), None)
            if server is None:
                return JSONResponse({"ok": False, "error": "Server not found"}, status_code=404)
            res = await get_mcp_manager().connect(server)
            if res.get("ok"):
                try:
                    gw = get_gateway()
                    gw.initialize()
                    res["gateway_tools_added"] = gw._sync_external_tools(server, res.get("tool_schemas") or [])
                except Exception:
                    pass
            return res

        @app.post("/api/mcp/{server_id}/disconnect")
        async def api_mcp_disconnect(req: Request, server_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            from core.mcp import get_mcp_manager
            return await get_mcp_manager().disconnect(server_id)

        @app.get("/api/mcp/{server_id}/tools")
        async def api_mcp_tools(req: Request, server_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_mcp_servers
            from core.mcp import get_mcp_manager
            server = next((s for s in list_mcp_servers() if s["id"] == server_id), None)
            if server is None:
                return JSONResponse({"ok": False, "error": "Server not found"}, status_code=404)
            return await get_mcp_manager().list_tools(server)

        @app.post("/api/mcp/{server_id}/call")
        async def api_mcp_call(req: Request, server_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked is not None:
                return blocked
            body = await req.json()
            from core.ayat_store import list_mcp_servers
            from core.mcp import get_mcp_manager
            server = next((s for s in list_mcp_servers() if s["id"] == server_id), None)
            if server is None:
                return JSONResponse({"ok": False, "error": "Server not found"}, status_code=404)
            # Never trust a browser-supplied approval for destructive-looking tools
            # unless the body explicitly sets approved true for THIS call.
            return await get_mcp_manager().call_tool(
                server,
                str(body.get("tool") or body.get("tool_name") or ""),
                body.get("arguments") if isinstance(body.get("arguments"), dict) else {},
                approved=bool(body.get("approved", False)),
            )

        @app.get("/api/automations")
        async def api_automations_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_automations
            return {"automations": list_automations()}

        @app.post("/api/automations")
        async def api_automations_create(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.ayat_store import create_automation
            return create_automation(
                str(body.get("name", "Routine")),
                str(body.get("trigger_type", "manual")),
                str(body.get("schedule_or_event", "on_demand")),
                body.get("action") or {"type": "notify", "message": "Automation triggered"},
            )

        @app.post("/api/automations/{auto_id}/run")
        async def api_automations_run(req: Request, auto_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import run_automation
            result = run_automation(auto_id)
            if not result.get("ok"):
                code = 404 if result.get("status") == "NOT_FOUND" else 400
                return JSONResponse(result, status_code=code)
            return result

        @app.get("/api/notifications")
        async def api_notifications_list(req: Request, limit: int = 30):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_notifications
            return {"notifications": list_notifications(limit=limit)}

        @app.post("/api/notifications/read")
        async def api_notifications_read(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.ayat_store import mark_notifications_read
            cnt = mark_notifications_read(str(body.get("id", "")))
            return {"ok": True, "updated": cnt}

        @app.get("/api/settings")
        async def api_settings_get(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from memory.config_manager import load_api_keys
            cfg = load_api_keys()
            # Never expose raw secret keys to frontend
            safe = {
                "assistant_name": cfg.get("assistant_name", "AYAT"),
                "user_name": cfg.get("user_name", "Tarik"),
                "voice_name": cfg.get("voice_name", "Divya"),
                "ui_color": cfg.get("ui_color", "#C5A46D"),
                "local_only": bool(cfg.get("local_only", False)),
                "weather_last_city": cfg.get("weather_last_city", "Balasar"),
                "providers": {
                    "mode": (cfg.get("providers") or {}).get("mode", "gemini"),
                    "llm_model": (cfg.get("providers") or {}).get("llm_model", ""),
                },
                "has_gemini_key": bool(cfg.get("gemini_api_key")),
            }
            return safe

        @app.post("/api/settings")
        async def api_settings_save(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from memory.config_manager import load_api_keys, save_api_keys
            cfg = load_api_keys()
            for field in ("voice_name", "ui_color", "weather_last_city"):
                if field in body:
                    cfg[field] = str(body[field])
            if "local_only" in body:
                cfg["local_only"] = bool(body["local_only"])
            if "llm_model" in body:
                cfg.setdefault("providers", {})["llm_model"] = str(body["llm_model"])
            save_api_keys(cfg)
            return {"ok": True}

        @app.get("/api/models")
        async def api_models_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.brain_orchestrator import PROVIDER_REGISTRY, TASK_ROUTING_TABLE, get_orchestrator
            providers = [
                {
                    **p,
                    "configured": bool(os.getenv(p["env_key"])) if p["env_key"] else True,
                }
                for p in PROVIDER_REGISTRY
            ]
            return {
                "providers": providers,
                "routing_table": TASK_ROUTING_TABLE,
                "observability": get_orchestrator().observability_snapshot(),
            }

        @app.get("/api/files/workspace")
        async def api_files_workspace(req: Request, subpath: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            rel = Path(subpath.strip().lstrip("/\\"))
            target = (BASE_DIR / rel).resolve()
            if not str(target).startswith(str(BASE_DIR.resolve())) or not target.exists():
                return JSONResponse({"ok": False, "error": "Invalid path"}, status_code=400)
            items = []
            for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                if p.name in (".git", ".venv", "__pycache__", "node_modules"):
                    continue
                items.append({
                    "name": p.name,
                    "is_dir": p.is_dir(),
                    "size": 0 if p.is_dir() else p.stat().st_size,
                    "rel_path": str(p.relative_to(BASE_DIR)).replace("\\", "/"),
                })
            return {"path": subpath or ".", "items": items[:150]}

        @app.get("/api/files/read")
        async def api_files_read(req: Request, path: str = ""):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            target = (BASE_DIR / path.strip().lstrip("/\\")).resolve()
            if not str(target).startswith(str(BASE_DIR.resolve())) or not target.is_file():
                return JSONResponse({"ok": False, "error": "Invalid file"}, status_code=400)
            if target.name == "api_keys.json" or target.suffix in (".db", ".onnx", ".png", ".ico"):
                return JSONResponse({"ok": False, "error": "Protected or binary file"}, status_code=403)
            return {"path": path, "content": target.read_text(encoding="utf-8", errors="replace")[:12000]}

        @app.get("/api/backup")
        async def api_backup_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_backups
            return {"backups": list_backups()}

        @app.post("/api/backup")
        async def api_backup_create(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import create_backup
            return create_backup()

        @app.get("/api/analytics")
        async def api_analytics(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.ayat_store import list_conversations, list_notifications
            from core.backend_intelligence import get_system_snapshot
            from core.desktop_services import list_devices, list_events
            from core.orin_control_plane import list_recent_tasks
            return {
                "system": get_system_snapshot(),
                "conversations_count": len(list_conversations(limit=200)),
                "tasks_count": len(list_recent_tasks(limit=200)),
                "devices_count": len(list_devices()),
                "notifications_count": len(list_notifications(limit=200)),
                "recent_errors": [e for e in list_events(limit=50, severity="ERROR")],
            }

        try:
            from core.command_center_api import register_command_center_routes
            register_command_center_routes(app, _auth)
        except Exception as _cc_exc:
            print(f"[Dashboard] Command Center routes skipped: {_cc_exc}")

        try:
            from core.plugin_center import register_plugin_center_routes
            from core.ayat_intelligence import register_intelligence_routes
            register_plugin_center_routes(app, _auth)
            register_intelligence_routes(app, _auth)
        except Exception as _pi_exc:
            print(f"[Dashboard] Plugin/Intelligence routes skipped: {_pi_exc}")

        @app.get("/api/plugins")
        async def api_plugins_list(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.plugin_catalog import list_plugin_catalog
            return list_plugin_catalog()

        @app.post("/api/plugins/{name}/toggle")
        async def api_plugin_toggle(req: Request, name: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            body = await req.json()
            from core.plugin_catalog import set_plugin_enabled
            return set_plugin_enabled(name, bool(body.get("enabled", True)))

        try:
            from fastapi.staticfiles import StaticFiles
            _static_dir = Path(__file__).resolve().parent / "static"
            if (_static_dir / "os").exists():
                app.mount("/os", StaticFiles(directory=str(_static_dir / "os"), html=True), name="ayat_3d_os")
            _cc_dist = BASE_DIR / "command-center" / "frontend" / "dist"
            if _cc_dist.exists():
                app.mount("/command-center", StaticFiles(directory=str(_cc_dist), html=True), name="ayat_command_center")
            if _static_dir.exists():
                app.mount("/static", StaticFiles(directory=str(_static_dir)), name="ayat_static")
        except Exception:
            pass

        @app.get("/", response_class=HTMLResponse)
        async def index(req: Request):
            # Auth is validated via /api/bootstrap + sessionStorage/localStorage bearer token.
            # Derive display host from actual request Host header (never stale LAN IP/port).
            req_host = (req.headers.get("host") or "").strip()
            if req_host and ":" in req_host:
                disp_ip, disp_port = req_host.rsplit(":", 1)
            elif req_host:
                disp_ip, disp_port = req_host, str(self._bound_port or PORT)
            else:
                disp_ip, disp_port = self._ip, str(self._bound_port or PORT)
            html = (self._app_html
                    .replace("__IP__", disp_ip)
                    .replace("__PORT__", disp_port))
            return HTMLResponse(html, headers={"Cache-Control": "no-store, max-age=0"})

        @app.post("/login")
        async def login(req: Request):
            who  = _who(req)
            wait = self._throttle.blocked_for(who)
            if wait > 0:
                # 429 rather than 401 on purpose: it tells an honest user why
                # their correct key was refused, and it tells a script that
                # guessing is not working.
                return JSONResponse(
                    {"ok": False,
                     "error": f"Too many attempts. Try again in "
                              f"{int(wait) + 1} seconds."},
                    status_code=429,
                )
            body    = await req.json()
            entered = str(body.get("pin", "")).strip().upper()
            now     = time.time()
            configured_pin = str(os.environ.get("AYAT_LOGIN_PIN", "") or "").strip().upper()
            if not configured_pin:
                try:
                    from memory.config_manager import load_api_keys
                    configured_pin = str(load_api_keys().get("dashboard_pin", "") or "").strip().upper()
                except Exception:
                    configured_pin = ""
            pin_match = bool(configured_pin and entered and secrets.compare_digest(entered, configured_pin))
            pending_match = entered in self._pending_keys and self._pending_keys[entered] > now
            if pending_match or pin_match:
                self._throttle.clear(who)
                if pending_match:
                    del self._pending_keys[entered]          # one-time use
                tok = secrets.token_urlsafe(32)
                dev_tok = secrets.token_urlsafe(32)
                self._tokens[tok] = time.time()
                self._token_keys[tok] = entered
                self._device_sessions[dev_tok] = {"session_key": entered}
                self._aes_key(entered)                   # pre-derive & cache
                self._save_persisted_sessions()
                if self._connect_callback:
                    self._connect_callback()
                asyncio.create_task(self.broadcast(
                    {"type": "sys", "text": "Remote connection established."}
                ))
                # Bearer token in response body — no cookies needed (works on any browser/HTTP)
                return JSONResponse({"ok": True, "token": tok, "device_token": dev_tok})
            self._throttle.record_failure(who)
            return JSONResponse({"ok": False, "error": "Invalid or expired key"},
                                status_code=401)

        @app.get("/auto-login")
        async def auto_login(key: str = ""):
            """QR code target — validates one-time key, creates session, redirects phone."""
            now = time.time()
            if not key or key not in self._pending_keys or self._pending_keys[key] <= now:
                return HTMLResponse("""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width">
<style>
  body{background:#07090f;color:#dde3ed;font-family:sans-serif;
       display:flex;align-items:center;justify-content:center;height:100vh;margin:0;text-align:center}
  h2{color:#f87171;margin-bottom:12px}p{color:#5e6a7e;font-size:14px}
</style></head>
<body><div><h2>Link Expired</h2>
<p>Press <strong style="color:#F7F2E7">Remote Control</strong> in AYAT to get a new QR code.</p>
</div></body></html>""")

            del self._pending_keys[key]
            tok     = secrets.token_urlsafe(32)
            dev_tok = secrets.token_urlsafe(32)
            self._tokens[tok] = time.time()
            self._token_keys[tok] = key
            self._aes_key(key)
            self._device_sessions[dev_tok] = {"session_key": key}
            self._save_persisted_sessions()

            if self._connect_callback:
                self._connect_callback()
            asyncio.create_task(self.broadcast(
                {"type": "sys", "text": "Remote connection established via QR code."}
            ))

            return HTMLResponse(f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width">
<style>
  body{{background:#07090f;color:#dde3ed;font-family:sans-serif;
       display:flex;align-items:center;justify-content:center;height:100vh;margin:0;text-align:center}}
  p{{color:#5e6a7e;font-size:14px}}
</style></head>
<body>
<script>
  sessionStorage.setItem('jarvis_token','{tok}');
  sessionStorage.setItem('jarvis_key','{key}');
  localStorage.setItem('jarvis_device_token','{dev_tok}');
  setTimeout(function(){{location.replace('/')}},400);
</script>
<p>Connecting to AYAT…</p>
</body></html>""")

        @app.post("/api/device-login")
        async def device_login_ep(req: Request):
            """Return a fresh auth token for a previously paired device token."""
            try:
                body = await req.json()
            except Exception:
                return JSONResponse({"ok": False}, status_code=400)
            dev_tok = (body.get("device_token") or "").strip()
            if not dev_tok or dev_tok not in self._device_sessions:
                return JSONResponse({"ok": False}, status_code=401)
            session_key = self._device_sessions[dev_tok]["session_key"]
            tok = secrets.token_urlsafe(32)
            self._tokens[tok] = time.time()
            self._token_keys[tok] = session_key
            self._aes_key(session_key)
            self._save_persisted_sessions()
            if self._connect_callback:
                self._connect_callback()
            asyncio.create_task(self.broadcast(
                {"type": "sys", "text": "Known device reconnected automatically."}
            ))
            return JSONResponse({"ok": True, "token": tok, "key": session_key})

        @app.post("/api/revoke-devices")
        async def revoke_devices(req: Request):
            """Invalidate all persistent device tokens (admin action)."""
            if not _auth(req):
                return JSONResponse({"error": "Unauthorized"}, status_code=401)
            # ALSO drop the live tokens, which this did not do.
            #
            # It cleared the remembered devices and left every session those
            # devices had already opened working until the app restarted — so
            # "revoke all devices" revoked nothing anybody was currently using,
            # which is the one case somebody presses it for.
            #
            # The caller's own token is kept, or pressing the button would log
            # out the person who pressed it.
            mine  = req.headers.get("authorization", "").removeprefix("Bearer ").strip()
            count = len(self._device_sessions)
            live  = len(self._tokens) - (1 if mine in self._tokens else 0)
            self._device_sessions.clear()
            keep = self._tokens.get(mine)
            self._tokens.clear()
            self._token_keys = {k: v for k, v in self._token_keys.items() if k == mine}
            if keep is not None:
                self._tokens[mine] = keep
            self._save_persisted_sessions()
            return JSONResponse({"ok": True, "revoked": count, "sessions_ended": live})

        @app.post("/api/command")
        async def command(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "code": "AUTH_EXPIRED", "error": "Unauthorized"}, status_code=401)
            try:
                from core import inputlock
                if inputlock.held():
                    return JSONResponse(
                        {"ok": False, "code": "FACE_LOCK_ACTIVE", "error": "Face Lock active on desktop — unlock desktop first."},
                        status_code=423,
                    )
            except Exception:
                pass
            body  = await req.json()
            token = req.headers.get("authorization", "").removeprefix("Bearer ").strip()
            enc   = body.get("enc", "")
            if enc:
                text = self._decrypt(token, enc)
                if text is None:
                    return JSONResponse(
                        {"ok": False, "code": "ENCRYPTION_MISMATCH", "error": "Decryption failed — encryption key mismatch"},
                        status_code=400,
                    )
            else:
                text = (body.get("text") or "").strip()
            if text:
                await self._command_queue.put(text)
                if self._wake_callback:
                    self._wake_callback()
                asyncio.create_task(self.broadcast({"type": "ack", "text": text}))
            return JSONResponse({"ok": True, "text": text})

        @app.post("/api/wake")
        async def wake_ep(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "code": "AUTH_EXPIRED", "error": "Unauthorized"}, status_code=401)
            try:
                from core import inputlock
                if inputlock.held():
                    return JSONResponse(
                        {"ok": False, "code": "FACE_LOCK_ACTIVE", "error": "Face Lock active on desktop — unlock desktop first."},
                        status_code=423,
                    )
            except Exception:
                pass
            if self._wake_callback:
                self._wake_callback()
            return JSONResponse({"ok": True})

        # ── Phone mic real-time audio → Gemini Live ──────────────────────────

        @app.websocket("/ws/phone-audio")
        async def phone_audio_ws(websocket: WebSocket, token: str = ""):
            tok = token.strip()
            if not _valid(tok):
                await websocket.close(code=4001)
                return
            await websocket.accept()
            asyncio.create_task(self.broadcast(
                {"type": "sys", "text": "Phone microphone live."}
            ))
            try:
                while True:
                    data = await websocket.receive_bytes()
                    try:
                        self._phone_audio_queue.put_nowait(
                            {"data": data, "mime_type": "audio/pcm"}
                        )
                    except asyncio.QueueFull:
                        pass  # drop frame rather than block
            except WebSocketDisconnect:
                pass
            finally:
                asyncio.create_task(self.broadcast(
                    {"type": "sys", "text": "Phone microphone stopped."}
                ))

        # ── File sharing ──────────────────────────────────────────────────────

        def _safe_filename(raw: str) -> str:
            name = Path(raw).name                          # strip path components
            name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip(". ")
            return name or "upload"

        if _UPLOAD_OK:
            @app.post("/api/upload")
            async def upload_file(req: Request, file: Annotated[UploadFile, FastAPIFile(...)]):
                if not _auth(req):
                    return JSONResponse({"error": "Unauthorized"}, status_code=401)

                safe = _safe_filename(file.filename or "upload")
                dest = self._uploads_dir / safe
                stem, suffix = Path(safe).stem, Path(safe).suffix
                counter = 1
                while dest.exists():
                    dest = self._uploads_dir / f"{stem}_{counter}{suffix}"
                    counter += 1

                size = 0
                max_bytes = MAX_UPLOAD_MB * 1024 * 1024
                try:
                    with open(dest, "wb") as fout:
                        while True:
                            chunk = await file.read(65536)
                            if not chunk:
                                break
                            size += len(chunk)
                            if size > max_bytes:
                                fout.close()
                                dest.unlink(missing_ok=True)
                                return JSONResponse(
                                    {"error": f"File too large (max {MAX_UPLOAD_MB} MB)"},
                                    status_code=413,
                                )
                            fout.write(chunk)
                except Exception as exc:
                    try:
                        dest.unlink(missing_ok=True)
                    except Exception:
                        pass
                    return JSONResponse({"error": str(exc)}, status_code=500)

                asyncio.create_task(self.broadcast({
                    "type": "file_received",
                    "name": dest.name,
                    "size": size,
                    "saved_to": str(self._uploads_dir),
                }))
                return JSONResponse({"ok": True, "name": dest.name, "size": size})
        else:
            @app.post("/api/upload")
            async def upload_unavailable(req: Request):
                return JSONResponse(
                    {"error": "File uploads require: pip install python-multipart"},
                    status_code=503,
                )

        @app.get("/api/files")
        async def list_files(req: Request):
            if not _auth(req):
                return JSONResponse({"error": "Unauthorized"}, status_code=401)
            files = []
            try:
                for f in sorted(
                    (p for p in self._uploads_dir.iterdir() if p.is_file()),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True,
                ):
                    files.append({"name": f.name, "size": f.stat().st_size})
            except Exception:
                pass
            return JSONResponse({"files": files})

        @app.get("/uploads/{filename}")
        async def download_file(filename: str, token: str = ""):
            # Auth via query param — browser <a download> can't send custom headers
            tok = token.strip()
            if not _valid(tok):
                return JSONResponse({"error": "Unauthorized"}, status_code=401)
            safe = re.sub(r'[/\\]', '', filename)
            path = self._uploads_dir / safe
            if not path.exists() or not path.is_file():
                return JSONResponse({"error": "Not found"}, status_code=404)
            return FileResponse(str(path), filename=safe)

        @app.websocket("/ws")
        async def ws_ep(websocket: WebSocket, token: str = ""):
            tok = token.strip()
            if not _valid(tok):
                await websocket.close(code=4001, reason="AUTH_EXPIRED")
                return
            await websocket.accept()
            self._clients.add(websocket)
            try:
                self._ws_loop = asyncio.get_running_loop()
            except RuntimeError:
                pass
            if not self._eb_subscribed:
                self._eb_subscribed = True
                try:
                    from core.event_bus import subscribe as _eb_sub

                    def _on_bus_event(ev: dict):
                        loop = self._ws_loop
                        if loop is None or not self._clients:
                            return
                        msg = {"type": "event", "event": ev}

                        async def _push_all():
                            dead = []
                            for ws in list(self._clients):
                                try:
                                    await ws.send_json(msg)
                                except Exception:
                                    dead.append(ws)
                            for d in dead:
                                self._clients.discard(d)

                        try:
                            asyncio.run_coroutine_threadsafe(_push_all(), loop)
                        except Exception:
                            pass

                    _eb_sub(_on_bus_event)
                except Exception:
                    pass
            face_locked = False
            try:
                from core import inputlock
                face_locked = bool(inputlock.held())
            except Exception:
                pass
            try:
                await websocket.send_json({
                    "type": "hello",
                    "encryption_required": self._ssl_enabled(),
                    "face_lock_active": face_locked,
                    "host": websocket.headers.get("host") or f"{self._bound_host or self._ip}:{self._bound_port or PORT}",
                })
            except Exception:
                pass
            for entry in self._history[-50:]:
                try:
                    await websocket.send_json(entry)
                except Exception:
                    break
            try:
                while True:
                    data = await websocket.receive_json()
                    if data.get("type") == "command":
                        try:
                            from core import inputlock
                            if inputlock.held():
                                await websocket.send_json({
                                    "type": "error",
                                    "code": "FACE_LOCK_ACTIVE",
                                    "text": "Computer locked by Face Lock — unlock the desktop first.",
                                })
                                continue
                        except Exception:
                            pass
                        enc = data.get("enc", "")
                        t   = self._decrypt(tok, enc) if enc else (data.get("text") or "").strip()
                        if enc and t is None:
                            await websocket.send_json({
                                "type": "error",
                                "code": "ENCRYPTION_MISMATCH",
                                "text": "Encryption mismatch — re-pair to refresh key.",
                            })
                            continue
                        if t:
                            await self._command_queue.put(t)
                            if self._wake_callback:
                                self._wake_callback()
                            await websocket.send_json({"type": "ack", "text": t})
            except WebSocketDisconnect:
                pass
            finally:
                self._clients.discard(websocket)

        # ── FastMCP 4 Central Gateway REST & SSE Bridge ──────────────────────
        @app.get("/api/gateway")
        async def api_gateway_health(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            gw = get_gateway()
            snap = gw.initialize()
            return {
                **snap,
                "mcp_http_path": "/mcp-gateway",
                "logs": gw.recent_logs(25),
                "approvals": gw.list_approvals(20),
                "tasks": gw.list_tasks(20),
            }

        @app.post("/api/gateway/refresh")
        async def api_gateway_refresh(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked:
                return blocked
            from core.mcp.gateway import get_gateway
            return await asyncio.to_thread(lambda: get_gateway().initialize(force_refresh=True))

        @app.get("/api/gateway/tools")
        async def api_gateway_tools(req: Request, domain: str = "", agent_role: str = "owner"):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            gw = get_gateway()
            gw.initialize()
            tools = gw.list_registry(agent_role=agent_role, domain=domain)
            return {"ok": True, "count": len(tools), "tools": tools}

        @app.post("/api/gateway/invoke")
        async def api_gateway_invoke(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked:
                return blocked
            body = await req.json()
            tool_name = str(body.get("tool") or body.get("tool_name") or "").strip()
            if not tool_name:
                return JSONResponse({"ok": False, "error": "tool is required"}, status_code=400)
            res = await get_gateway().invoke_tool(
                tool_name,
                body.get("arguments") or {},
                actor=str(body.get("actor") or "owner"),
                agent_role=str(body.get("agent_role") or "owner"),
                authenticated=True,
                approval_id=str(body.get("approval_id") or ""),
                max_retries=int(body.get("max_retries") if body.get("max_retries") is not None else 1),
                timeout_s=float(body.get("timeout_s") or 45.0),
                source="dashboard_api",
            )
            status_code = 403 if res.get("status") == "APPROVAL_REQUIRED" else (200 if res.get("ok") else 400)
            return JSONResponse(res, status_code=status_code)

        @app.post("/api/gateway/tasks")
        async def api_gateway_submit_task(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked:
                return blocked
            body = await req.json()
            tool_name = str(body.get("tool") or body.get("tool_name") or "").strip()
            if not tool_name:
                return JSONResponse({"ok": False, "error": "tool is required"}, status_code=400)
            from core.mcp.gateway import get_gateway
            run = get_gateway().submit_task(
                tool_name,
                body.get("arguments") or {},
                actor=str(body.get("actor") or "owner"),
                agent_role=str(body.get("agent_role") or "owner"),
                approval_id=str(body.get("approval_id") or ""),
                max_retries=int(body.get("max_retries") if body.get("max_retries") is not None else 1),
                timeout_s=float(body.get("timeout_s") or 45.0),
            )
            return JSONResponse({"ok": True, "task": run}, status_code=202)

        @app.get("/api/gateway/tasks")
        async def api_gateway_tasks_list(req: Request, limit: int = 30):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            return {"ok": True, "tasks": get_gateway().list_tasks(limit=limit)}

        @app.get("/api/gateway/tasks/{run_id}")
        async def api_gateway_task_get(req: Request, run_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            run = get_gateway().get_task(run_id)
            if not run:
                return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)
            return {"ok": True, "task": run}

        @app.post("/api/gateway/tasks/{run_id}/cancel")
        async def api_gateway_task_cancel(req: Request, run_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked:
                return blocked
            from core.mcp.gateway import get_gateway
            run = get_gateway().cancel_task(run_id)
            if not run:
                return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)
            return {"ok": True, "task": run}

        @app.get("/api/gateway/approvals")
        async def api_gateway_approvals_list(req: Request, limit: int = 40):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            return {"ok": True, "approvals": get_gateway().list_approvals(limit=limit)}

        @app.post("/api/gateway/approvals/{approval_id}/approve")
        async def api_gateway_approval_approve(req: Request, approval_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked:
                return blocked
            from core.mcp.gateway import get_gateway
            res = get_gateway().decide_approval(approval_id, approve=True, decided_by="owner")
            if not res:
                return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)
            return JSONResponse(res, status_code=200 if res.get("ok") else 409)

        @app.post("/api/gateway/approvals/{approval_id}/reject")
        async def api_gateway_approval_reject(req: Request, approval_id: str):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            blocked = _reject_cross_site(req)
            if blocked:
                return blocked
            from core.mcp.gateway import get_gateway
            res = get_gateway().decide_approval(approval_id, approve=False, decided_by="owner")
            if not res:
                return JSONResponse({"ok": False, "error": "Not found"}, status_code=404)
            return JSONResponse(res, status_code=200 if res.get("ok") else 409)

        @app.get("/api/gateway/logs")
        async def api_gateway_logs(req: Request, limit: int = 50):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            return {"ok": True, "logs": get_gateway().recent_logs(limit=limit)}

        @app.get("/api/gateway/stream")
        async def api_gateway_stream(req: Request):
            if not _auth(req):
                return JSONResponse({"ok": False, "error": "Unauthorized"}, status_code=401)
            from core.mcp.gateway import get_gateway
            gw = get_gateway()
            q = gw.subscribe()

            async def _gen():
                try:
                    yield f"data: {json.dumps({'event': 'gateway.connected', 'health': gw.health_snapshot()})}\n\n"
                    while True:
                        if await req.is_disconnected():
                            break
                        try:
                            ev = await asyncio.wait_for(q.get(), timeout=15.0)
                            yield f"data: {json.dumps(ev)}\n\n"
                        except asyncio.TimeoutError:
                            yield ": keepalive\n\n"
                finally:
                    gw.unsubscribe(q)

            return StreamingResponse(_gen(), media_type="text/event-stream")

        return app

    # ── serve ─────────────────────────────────────────────────────────────

    async def _serve_redirector(self) -> None:
        """A plain-HTTP listener whose only job is to send people to HTTPS.

        THE PROBLEM THIS SOLVES, WHICH LOOKED LIKE THE SERVER BEING DOWN
            Type `192.168.1.108:8000` into a phone browser and it tries HTTP.
            The TLS server accepts the connection, finds no handshake and
            closes it — which Chrome reports as "This site can't be reached,
            192.168.1.108 refused to connect". The server is running perfectly
            and the user is told it is off.

            The port that used to sit here was a SECOND HTTPS server, added on
            the belief that browsers upgrade a bare `ip:port` to https. Some
            do. Android Chrome does not, so the second port had exactly the
            same failure as the first.

        So this speaks HTTP, and answers everything with a redirect to the same
        path on the HTTPS port. Typing the address by hand now works, which is
        what people do when a QR code is inconvenient.
        """
        from fastapi.responses import RedirectResponse

        bounce = FastAPI(docs_url=None, redoc_url=None)

        @bounce.get("/{path:path}")
        async def _to_https(path: str, request: Request):
            query = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(
                f"https://{self._ip}:{SECURE_PORT}/{path}{query}",
                status_code=307)

        cfg = uvicorn.Config(bounce, host="0.0.0.0", port=PORT,
                             log_level="warning")
        print(f"[Dashboard] Type by hand:  {self._ip}:{PORT}  "
              f"(sends you to the secure page)")
        await uvicorn.Server(cfg).serve()

    async def serve(self) -> None:
        if not _DEPS_OK:
            print("[Dashboard] fastapi/uvicorn not installed — dashboard disabled.")
            print("[Dashboard] Run:  pip install fastapi 'uvicorn[standard]' cryptography")
            return

        # Startup only CHECKS — see report_network_access for why it never
        # asks for administrator rights here. In a thread: reading the
        # firewall rules takes about a second.
        asyncio.get_running_loop().run_in_executor(
            None, report_network_access, PORT, SECURE_PORT)

        # Only make a certificate if HTTPS was actually asked for. Generating
        # one nobody uses just leaves a private key on disk.
        try:
            import json as _json
            with open(BASE_DIR / "config" / "api_keys.json", "r",
                      encoding="utf-8") as f:
                if _json.load(f).get("dashboard_https"):
                    _ensure_certs()
        except Exception:
            pass

        use_ssl  = self._ssl_enabled()
        ssl_key  = BASE_DIR / "config" / "certs" / "jarvis.key"
        ssl_cert = BASE_DIR / "config" / "certs" / "jarvis.crt"

        # TLS IS WANTED, BUT NOT AT THE COST OF NOT STARTING.
        #
        # An earlier version returned here when certificates could not be made,
        # on the argument that serving a remote-control channel in clear is a
        # different product. The argument is right and the behaviour was wrong:
        # a dashboard that does not start is not more secure, it is absent, and
        # the user is left with "refused to connect" and nothing to act on.
        #
        # So: HTTPS whenever it can be had — which is almost always, since the
        # certificate is generated locally on first run — and plain HTTP with a
        # loud, repeated warning when it cannot. The page keeps working either
        # way; without a secure context it simply cannot encrypt, and it says
        # so on screen rather than pretending.
        if use_ssl:
            asyncio.create_task(self._serve_redirector())
        else:
            print("[Dashboard] Plain HTTP on your local network. Commands are "
                  "not encrypted; the pairing key still gates access.")
            print('[Dashboard] For HTTPS set "dashboard_https": true in '
                  'config/api_keys.json (your phone will ask you to trust the '
                  'certificate once).')

        cfg = uvicorn.Config(
            self.app, host="0.0.0.0",
            port=SECURE_PORT if use_ssl else PORT, log_level="warning",
            **({"ssl_keyfile": str(ssl_key), "ssl_certfile": str(ssl_cert)}
               if use_ssl else {}),
        )

        # CAN THIS PORT ACTUALLY BE TAKEN?
        #
        # uvicorn raises when the port is busy, and under pythonw.exe there is
        # no console for that to be seen in — so a second JARVIS, or anything
        # else already on 8000, produced a dashboard that was silently dead
        # while the HUD went on showing a QR code pointing at it. The phone
        # then reports ERR_CONNECTION_REFUSED, which is true and impossible to
        # act on.
        #
        # Asking first costs a millisecond and turns that into a sentence.
        import socket as _socket
        # No SO_REUSEADDR. On Windows that option lets a second socket bind a
        # port another socket already holds — which is exactly the condition
        # being tested for, so setting it made the probe always succeed.
        _probe = _socket.socket()
        try:
            _probe.bind(("0.0.0.0", SECURE_PORT if use_ssl else PORT))
        except OSError as exc:
            _probe.close()
            self._bind_error = (
                f"port {SECURE_PORT if use_ssl else PORT} is already in use — "
                f"another copy of JARVIS is probably running. Close it and "
                f"restart, or the phone dashboard will stay unreachable "
                f"({exc.__class__.__name__})")
            print(f"[Dashboard] {self._bind_error}")
            return
        _probe.close()

        print(f"[Dashboard] {self.get_url()}")
        print("[Dashboard] Press 'Remote Control' in JARVIS UI to get the QR code.")
        await uvicorn.Server(cfg).serve()
