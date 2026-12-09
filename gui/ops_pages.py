"""gui/ops_pages.py — Dual-surface world/ops pages (News, Logs, Devices, Music, Smart Home, Perception, Evolve, Terminal, Files).

Mirrors floating Web OS windows into the desktop EXE. Honest empty/UNAVAILABLE states only.
Created by Tarik Islam.
"""
from __future__ import annotations

import platform
from pathlib import Path

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QLineEdit, QMessageBox, QTextEdit, QVBoxLayout, QWidget,
)

from gui.pages import _BasePage, _btn, _lbl
from gui.widgets import DataRow, HoloPanel
from gui.theme import BASE_DIR, C


def _clear(box: QVBoxLayout) -> None:
    while box.count():
        it = box.takeAt(0)
        w = it.widget()
        if w:
            w.deleteLater()


class NewsPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("NEWS CENTER", "Live RSS — dual-surface with Web OS News window", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._cat = QComboBox()
        self._cat.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        row = QHBoxLayout()
        row.addWidget(_lbl("Category", 10, C.TEXT_MED))
        row.addWidget(self._cat, 1)
        self.body.addLayout(row)
        self._box_panel = HoloPanel("HEADLINES", "core.desktop_services.fetch_news")
        self._box = QVBoxLayout()
        self._box_panel.body.addLayout(self._box)
        self.body.addWidget(self._box_panel)
        self.body.addStretch()
        self._cat.currentTextChanged.connect(lambda _c: self.refresh())

    def refresh(self) -> None:
        _clear(self._box)
        try:
            from core.desktop_services import NEWS_FEEDS, fetch_news
            cats = list(NEWS_FEEDS.keys())
            if self._cat.count() == 0:
                self._cat.addItems(cats or ["World"])
            cat = self._cat.currentText() or "World"
            res = fetch_news(category=cat, limit=12)
            articles = res.get("articles") or res.get("items") or []
            if not res.get("ok", True) and not articles:
                self._box.addWidget(_lbl(f"News UNAVAILABLE: {res.get('error') or res.get('status')}", 11, C.AMB))
                return
            if not articles:
                self._box.addWidget(_lbl("No headlines (empty feed or offline).", 11, C.TEXT_DIM))
                return
            for a in articles[:12]:
                title = str(a.get("title") or a.get("headline") or "Untitled")
                src = str(a.get("source") or a.get("publisher") or cat)
                self._box.addWidget(DataRow(src[:28], title[:90]))
        except Exception as exc:
            self._box.addWidget(_lbl(f"News error: {type(exc).__name__}: {exc}", 11, C.AMB))


class LogsPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("LOGS & ACTIVITY", "desktop_services.list_events — honest severity", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._panel = HoloPanel("RECENT EVENTS", "limit 40")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self.body.addStretch()

    def refresh(self) -> None:
        _clear(self._box)
        try:
            from core.desktop_services import list_events
            events = list_events(limit=40)
            if not events:
                self._box.addWidget(_lbl("No events logged yet.", 11, C.TEXT_DIM))
                return
            for e in events:
                sev = str(e.get("severity") or e.get("status") or "INFO")
                comp = str(e.get("component") or e.get("topic") or "?")
                msg = str(e.get("message") or e.get("detail") or e.get("action") or "")
                colour = "AMB" if sev.upper() in ("WARN", "WARNING") else ("RED" if sev.upper() in ("ERROR", "CRIT") else None)
                self._box.addWidget(DataRow(f"{comp} · {sev}", msg[:100], colour))
        except Exception as exc:
            self._box.addWidget(_lbl(f"Logs UNAVAILABLE: {type(exc).__name__}: {exc}", 11, C.AMB))


class DevicesPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("MULTI-DEVICE HUB", "Phones / tablets registered with AYAT", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._name = QLineEdit("Tarik Android")
        self._name.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;"
        )
        row = QHBoxLayout()
        row.addWidget(self._name, 1)
        row.addWidget(_btn("REGISTER", self._register, primary=True))
        self.body.addLayout(row)
        self._out = _lbl("", 11, C.TEXT_MED)
        self.body.addWidget(self._out)
        self._panel = HoloPanel("DEVICES", "desktop_services.list_devices")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self.body.addStretch()

    def _register(self) -> None:
        try:
            from core.desktop_services import register_device
            res = register_device(self._name.text().strip() or "Android Device", "Android")
            self._out.setText(f"Registered: {res.get('id') or res.get('device_id') or res}")
            self.refresh()
        except Exception as exc:
            self._out.setText(f"Register failed: {exc}")

    def refresh(self) -> None:
        _clear(self._box)
        try:
            from core.desktop_services import list_devices
            devices = list_devices()
            if not devices:
                self._box.addWidget(_lbl("No devices registered.", 11, C.TEXT_DIM))
                return
            for d in devices:
                self._box.addWidget(
                    DataRow(
                        str(d.get("name") or d.get("id") or "?"),
                        f"{d.get('kind') or d.get('type') or 'device'} · {d.get('status') or 'registered'}",
                    )
                )
        except Exception as exc:
            self._box.addWidget(_lbl(f"Devices UNAVAILABLE: {exc}", 11, C.AMB))


class MusicPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("MUSIC STUDIO", "Free-first radio / local library — dual-surface", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._status = HoloPanel("PLAYBACK STATUS", "get_music_status")
        self._status_box = QVBoxLayout()
        self._status.body.addLayout(self._status_box)
        self.body.addWidget(self._status)
        self._fav = HoloPanel("FAVOURITES / LOCAL", "list_favorites · scan")
        self._fav_box = QVBoxLayout()
        self._fav.body.addLayout(self._fav_box)
        self.body.addWidget(self._fav)
        self.body.addStretch()

    def refresh(self) -> None:
        _clear(self._status_box)
        _clear(self._fav_box)
        try:
            from core.music_studio import get_music_status, list_favorites, scan_local_library
            st = get_music_status() or {}
            self._status_box.addWidget(
                DataRow("Playing", str(st.get("playing")), "GREEN" if st.get("playing") else None)
            )
            self._status_box.addWidget(DataRow("Volume", str(st.get("volume"))))
            self._status_box.addWidget(DataRow("EQ", str(st.get("eq_preset") or "—")))
            track = st.get("current_track") or {}
            if isinstance(track, dict) and track:
                self._status_box.addWidget(DataRow("Track", str(track.get("title") or track)[:80]))
            else:
                self._status_box.addWidget(_lbl("No current track (honest idle).", 11, C.TEXT_DIM))
            for f in (list_favorites() or [])[:8]:
                self._fav_box.addWidget(DataRow(str(f.get("source") or "fav"), str(f.get("title") or f)[:70]))
            local = scan_local_library(limit=12) if callable(scan_local_library) else []
            if isinstance(local, dict):
                local = local.get("tracks") or local.get("items") or []
            for t in (local or [])[:8]:
                if isinstance(t, dict):
                    self._fav_box.addWidget(DataRow("local", str(t.get("title") or t.get("path") or t)[:70]))
            if self._fav_box.count() == 0:
                self._fav_box.addWidget(_lbl("No favourites or local tracks yet.", 11, C.TEXT_DIM))
        except Exception as exc:
            self._status_box.addWidget(_lbl(f"Music UNAVAILABLE: {type(exc).__name__}: {exc}", 11, C.AMB))


class SmartHomePage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("SMART HOME & IoT", "Home Assistant when configured — never fake CONNECTED", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._hdr_right.addWidget(_btn("DISCOVER HA", self._discover))
        self._status = HoloPanel("HUB STATUS", "get_smarthome_status")
        self._status_box = QVBoxLayout()
        self._status.body.addLayout(self._status_box)
        self.body.addWidget(self._status)
        self._devs = HoloPanel("DEVICES", "list_devices")
        self._devs_box = QVBoxLayout()
        self._devs.body.addLayout(self._devs_box)
        self.body.addWidget(self._devs)
        self.body.addStretch()

    def _discover(self) -> None:
        try:
            from core.smart_home import discover_ha_devices
            res = discover_ha_devices()
            note = res.get("status") or res.get("error") or res.get("ok")
            self._status_box.addWidget(_lbl(f"Discover: {note}", 11, C.TEXT_MED))
            self.refresh()
        except Exception as exc:
            self._status_box.addWidget(_lbl(f"Discover failed: {exc}", 11, C.AMB))

    def refresh(self) -> None:
        _clear(self._status_box)
        _clear(self._devs_box)
        try:
            from core.smart_home import get_smarthome_status, list_devices
            st = get_smarthome_status() or {}
            self._status_box.addWidget(DataRow("Hub", str(st.get("hub") or st.get("status") or "UNKNOWN")))
            self._status_box.addWidget(
                DataRow("HA configured", "YES" if st.get("ha_configured") or st.get("configured") else "NO")
            )
            if st.get("note") or st.get("honesty"):
                self._status_box.addWidget(_lbl(str(st.get("note") or st.get("honesty")), 10, C.TEXT_DIM))
            devices = list_devices()
            if not devices:
                self._devs_box.addWidget(_lbl("No paired devices (configure HA_URL + HA_TOKEN to discover).", 11, C.TEXT_DIM))
                return
            for d in devices[:20]:
                self._devs_box.addWidget(
                    DataRow(
                        str(d.get("name") or d.get("entity_id") or "?"),
                        f"{d.get('state') or '—'} · {d.get('room') or d.get('category') or ''}",
                    )
                )
        except Exception as exc:
            self._status_box.addWidget(_lbl(f"Smart Home UNAVAILABLE: {exc}", 11, C.AMB))


class PerceptionPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("PERCEPTION", "Cameras + audio devices — honest UNAVAILABLE", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._cam = HoloPanel("CAMERAS", "core.cameras.list_cameras")
        self._cam_box = QVBoxLayout()
        self._cam.body.addLayout(self._cam_box)
        self.body.addWidget(self._cam)
        self._aud = HoloPanel("AUDIO", "audio_intelligence.select_best_devices")
        self._aud_box = QVBoxLayout()
        self._aud.body.addLayout(self._aud_box)
        self.body.addWidget(self._aud)
        self.body.addStretch()

    def refresh(self) -> None:
        _clear(self._cam_box)
        _clear(self._aud_box)
        try:
            from core.cameras import list_cameras
            cams = list_cameras() or []
            if not cams:
                self._cam_box.addWidget(_lbl("No cameras detected.", 11, C.TEXT_DIM))
            for c in cams:
                self._cam_box.addWidget(
                    DataRow(str(c.get("name") or c.get("index") or "?"), str(c.get("status") or c.get("backend") or "found"))
                )
        except Exception as exc:
            self._cam_box.addWidget(_lbl(f"Cameras UNAVAILABLE: {exc}", 11, C.AMB))
        try:
            from core.audio_intelligence import select_best_devices
            sel = select_best_devices() or {}
            self._aud_box.addWidget(DataRow("Status", str(sel.get("status") or ("OK" if sel.get("ok") else "UNAVAILABLE"))))
            self._aud_box.addWidget(DataRow("Input", str((sel.get("input") or {}).get("name") or "UNAVAILABLE")))
            self._aud_box.addWidget(DataRow("Output", str((sel.get("output") or {}).get("name") or "UNAVAILABLE")))
        except Exception as exc:
            self._aud_box.addWidget(_lbl(f"Audio UNAVAILABLE: {exc}", 11, C.AMB))


class TerminalPage(_BasePage):
    """Authorised local shell — dual-surface with Web OS Terminal window."""

    def __init__(self, win, parent=None):
        shell = "PowerShell" if platform.system() == "Windows" else "sh"
        super().__init__(
            "AUTHORISED TERMINAL",
            f"{shell} via core.desktop_services.execute_terminal — destructive cmds need approval",
            parent,
        )
        self._win = win
        self._pending_cmd = ""
        self._cmd = QLineEdit("uname -a" if platform.system() != "Windows" else "Get-Date")
        self._cmd.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; "
            f"padding:8px; border-radius:4px; font-family:monospace;"
        )
        self._cmd.returnPressed.connect(self._run)
        row = QHBoxLayout()
        row.addWidget(self._cmd, 1)
        row.addWidget(_btn("RUN", self._run, primary=True))
        row.addWidget(_btn("APPROVE & RUN", self._approve_run))
        self.body.addLayout(row)
        self._note = _lbl(f"Shell: {shell} · cwd defaults to AYAT data/app root", 10, C.TEXT_DIM)
        self.body.addWidget(self._note)
        self._out = QTextEdit()
        self._out.setReadOnly(True)
        self._out.setMinimumHeight(280)
        self._out.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; "
            f"padding:8px; font-family:monospace; font-size:11px;"
        )
        self.body.addWidget(self._out, 1)

    def _execute(self, approved: bool) -> None:
        cmd = (self._cmd.text() or "").strip()
        if not cmd:
            self._out.setPlainText("Empty command.")
            return
        try:
            from core.desktop_services import execute_terminal
            res = execute_terminal(cmd, approved=approved)
            if res.get("status") == "APPROVAL_REQUIRED":
                self._pending_cmd = cmd
                self._out.setPlainText(
                    "APPROVAL_REQUIRED\n\n"
                    + str(res.get("stderr") or "")
                    + "\n\nPress APPROVE & RUN to execute this command once."
                )
                return
            self._pending_cmd = ""
            parts = [
                f"status={res.get('status')} exit={res.get('exit_code')} cwd={res.get('cwd')}",
                "",
                res.get("stdout") or "",
                res.get("stderr") or "",
            ]
            self._out.setPlainText("\n".join(p for p in parts if p is not None))
        except Exception as exc:
            self._out.setPlainText(f"Terminal error: {type(exc).__name__}: {exc}")

    def _run(self) -> None:
        self._execute(approved=False)

    def _approve_run(self) -> None:
        if self._pending_cmd:
            self._cmd.setText(self._pending_cmd)
        reply = QMessageBox.question(
            self,
            "Approve terminal command",
            f"Run this command with elevated approval?\n\n{(self._cmd.text() or '')[:400]}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._execute(approved=True)


class FilesPage(_BasePage):
    """Workspace file browser — dual-surface with Web FileManagerPanel."""

    def __init__(self, win, parent=None):
        super().__init__(
            "FILES",
            "Browse AYAT workspace (read-only preview) — mirrors /api/files/workspace",
            parent,
        )
        self._win = win
        self._rel = ""
        self._path_lbl = _lbl(".", 11, C.TEXT_MED, mono=True)
        row = QHBoxLayout()
        row.addWidget(_lbl("Path", 10, C.TEXT_DIM))
        row.addWidget(self._path_lbl, 1)
        row.addWidget(_btn("UP", self._up))
        row.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self.body.addLayout(row)
        self._list = HoloPanel("ENTRIES", "dirs first · skips .git / node_modules")
        self._list_box = QVBoxLayout()
        self._list.body.addLayout(self._list_box)
        self.body.addWidget(self._list)
        self._preview = QTextEdit()
        self._preview.setReadOnly(True)
        self._preview.setPlaceholderText("Select a text file to preview (max 12k chars)…")
        self._preview.setMinimumHeight(160)
        self._preview.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; "
            f"padding:8px; font-family:monospace; font-size:11px;"
        )
        self.body.addWidget(self._preview, 1)

    def _root(self) -> Path:
        return Path(BASE_DIR).resolve()

    def _target(self) -> Path:
        rel = Path(self._rel.strip().lstrip("/\\")) if self._rel else Path()
        target = (self._root() / rel).resolve()
        if not str(target).startswith(str(self._root())):
            return self._root()
        return target

    def _up(self) -> None:
        if not self._rel:
            return
        parent = str(Path(self._rel).parent).replace("\\", "/")
        self._rel = "" if parent in (".", "") else parent
        self.refresh()

    def _open_entry(self, rel_path: str, is_dir: bool) -> None:
        if is_dir:
            self._rel = rel_path
            self._preview.clear()
            self.refresh()
            return
        target = (self._root() / rel_path).resolve()
        if not str(target).startswith(str(self._root())) or not target.is_file():
            self._preview.setPlainText("Invalid file.")
            return
        if target.name == "api_keys.json" or target.suffix.lower() in (".db", ".onnx", ".png", ".ico"):
            self._preview.setPlainText("Protected or binary file — preview blocked.")
            return
        try:
            self._preview.setPlainText(target.read_text(encoding="utf-8", errors="replace")[:12000])
        except Exception as exc:
            self._preview.setPlainText(f"Read error: {exc}")

    def refresh(self) -> None:
        _clear(self._list_box)
        target = self._target()
        self._path_lbl.setText(self._rel or ".")
        if not target.exists() or not target.is_dir():
            self._list_box.addWidget(_lbl("Invalid path.", 11, C.AMB))
            return
        items = []
        try:
            for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                if p.name in (".git", ".venv", "__pycache__", "node_modules"):
                    continue
                items.append(p)
        except Exception as exc:
            self._list_box.addWidget(_lbl(f"List error: {exc}", 11, C.AMB))
            return
        if not items:
            self._list_box.addWidget(_lbl("Empty folder.", 11, C.TEXT_DIM))
            return
        for p in items[:150]:
            rel = str(p.relative_to(self._root())).replace("\\", "/")
            kind = "DIR" if p.is_dir() else f"{p.stat().st_size} B"
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            name = _lbl(f"{kind}  ·  {rel}", 11, C.TEXT, mono=True)
            row.addWidget(name, 1)
            b = _btn("OPEN", lambda _=False, r=rel, d=p.is_dir(): self._open_entry(r, d))
            row.addWidget(b)
            wrap = QWidget()
            wrap.setLayout(row)
            self._list_box.addWidget(wrap)


class EvolvePage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__("EVOLVE", "Discover · evaluate — no untrusted auto-install", parent)
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._hdr_right.addWidget(_btn("RUN L1 CYCLE", self._run_cycle, primary=True))
        self._status = HoloPanel("SYSTEM STATUS", "evolve.pipeline.system_status")
        self._status_box = QVBoxLayout()
        self._status.body.addLayout(self._status_box)
        self.body.addWidget(self._status)
        self._cands = HoloPanel("CANDIDATES", "list_candidates")
        self._cands_box = QVBoxLayout()
        self._cands.body.addLayout(self._cands_box)
        self.body.addWidget(self._cands)
        self._note = _lbl("", 11, C.TEXT_MED)
        self.body.addWidget(self._note)
        self.body.addStretch()

    def _run_cycle(self) -> None:
        try:
            from core.evolve.pipeline import run_level1_cycle
            res = run_level1_cycle()
            self._note.setText(
                f"Cycle: {res.get('status') or res.get('ok')} · candidates sample "
                f"{len(res.get('candidates_sample') or [])}"
            )
            self.refresh()
        except Exception as exc:
            self._note.setText(f"Cycle failed: {type(exc).__name__}: {exc}")

    def refresh(self) -> None:
        _clear(self._status_box)
        _clear(self._cands_box)
        try:
            from core.evolve.pipeline import system_status
            from core.evolve.store import list_candidates
            st = system_status() or {}
            self._status_box.addWidget(DataRow("Phase", str(st.get("phase"))))
            self._status_box.addWidget(DataRow("Autonomy", str(st.get("autonomy_level"))))
            c = st.get("candidates") or {}
            self._status_box.addWidget(
                DataRow("Candidates", f"all {c.get('all', 0)} · shortlisted {c.get('shortlisted', 0)}")
            )
            for h in (st.get("honesty") or [])[:3]:
                self._status_box.addWidget(_lbl(f"· {h}", 10, C.TEXT_DIM))
            rows = list_candidates(limit=15) or []
            if not rows:
                self._cands_box.addWidget(_lbl("No evolve candidates yet — run L1 cycle.", 11, C.TEXT_DIM))
            for r in rows:
                self._cands_box.addWidget(
                    DataRow(str(r.get("status") or "?"), str(r.get("title") or r.get("name") or r.get("id"))[:80])
                )
        except Exception as exc:
            self._status_box.addWidget(_lbl(f"Evolve UNAVAILABLE: {exc}", 11, C.AMB))


class CapabilitiesPage(_BasePage):
    """Capability Center — dual-surface with Web CapabilityCenter window."""

    def __init__(self, win, parent=None):
        super().__init__(
            "CAPABILITY CENTER",
            "Skills registry + discovered adapters — core.capability_adapter",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._q = QLineEdit()
        self._q.setPlaceholderText("Discover GitHub capabilities…")
        self._q.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;"
        )
        row = QHBoxLayout()
        row.addWidget(self._q, 1)
        row.addWidget(_btn("DISCOVER", self._discover, primary=True))
        self.body.addLayout(row)
        self._note = _lbl("", 11, C.TEXT_MED)
        self.body.addWidget(self._note)
        self._skills = HoloPanel("SKILLS", "lifecycle honesty")
        self._skills_box = QVBoxLayout()
        self._skills.body.addLayout(self._skills_box)
        self.body.addWidget(self._skills)
        self._disc = HoloPanel("DISCOVERED", "adapt requires approval")
        self._disc_box = QVBoxLayout()
        self._disc.body.addLayout(self._disc_box)
        self.body.addWidget(self._disc)
        self.body.addStretch()

    def _discover(self) -> None:
        q = (self._q.text() or "").strip()
        if not q:
            self._note.setText("Enter a search query.")
            return
        try:
            from core.capability_adapter import discover_github_capabilities
            res = discover_github_capabilities(q, limit=8)
            n = len(res.get("items") or [])
            self._note.setText(
                f"Discovered {n} · {res.get('status') or ('OK' if res.get('ok') else res.get('error') or 'done')}"
            )
            self.refresh()
        except Exception as exc:
            self._note.setText(f"Discover failed: {type(exc).__name__}: {exc}")

    def refresh(self) -> None:
        _clear(self._skills_box)
        _clear(self._disc_box)
        try:
            from core.capability_adapter import get_capability_center_state
            data = get_capability_center_state() or {}
            if data.get("note"):
                self._note.setText(str(data["note"])[:160])
            skills = [s for s in (data.get("skills") or []) if s.get("name") != "_error"]
            if not skills:
                self._skills_box.addWidget(_lbl("No skill manifests under skills/.", 11, C.TEXT_DIM))
            for sk in skills[:40]:
                life = str(sk.get("lifecycle_state") or "UNTRACKED")
                self._skills_box.addWidget(
                    DataRow(
                        f"{sk.get('name')} · {life}",
                        str(sk.get("purpose") or sk.get("category") or "")[:70],
                    )
                )
            items = data.get("items") or []
            if not items:
                self._disc_box.addWidget(_lbl("No discovered capabilities yet — run Discover.", 11, C.TEXT_DIM))
            for it in items[:40]:
                self._disc_box.addWidget(
                    DataRow(
                        f"{it.get('name')} · {it.get('status')}",
                        f"{it.get('cap_type')} · {it.get('license')} · {it.get('repo_full_name') or 'local'}"[:80],
                    )
                )
        except Exception as exc:
            self._skills_box.addWidget(_lbl(f"Capabilities UNAVAILABLE: {exc}", 11, C.AMB))


class ApiMarketPage(_BasePage):
    """API Marketplace — dual-surface with Web ApiMarketplace window."""

    def __init__(self, win, parent=None):
        super().__init__(
            "API MARKETPLACE",
            "Indexed API catalogs — core.api_marketplace.search_marketplace",
            parent,
        )
        self._win = win
        self._q = QLineEdit()
        self._q.setPlaceholderText("Search APIs…")
        self._q.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;"
        )
        self._tier = QComboBox()
        self._tier.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        self._tier.addItems(["", "free_no_key", "free_with_key", "freemium", "paid"])
        row = QHBoxLayout()
        row.addWidget(self._q, 1)
        row.addWidget(self._tier)
        row.addWidget(_btn("SEARCH", self.refresh, primary=True))
        self.body.addLayout(row)
        self._panel = HoloPanel("RESULTS", "favorite / verify via Web OS for full actions")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self.body.addStretch()

    def refresh(self) -> None:
        _clear(self._box)
        try:
            from core.api_marketplace import search_marketplace
            res = search_marketplace(q=self._q.text() or "", pricing=self._tier.currentText() or "")
            items = res.get("items") or []
            if not items:
                self._box.addWidget(_lbl("No APIs matched (empty catalog or filter).", 11, C.TEXT_DIM))
                return
            for a in items[:50]:
                fav = "★" if a.get("favorite") else "☆"
                self._box.addWidget(
                    DataRow(
                        f"{fav} {a.get('name')} · {a.get('pricing_tier')}",
                        f"{a.get('category')} · {a.get('verified_status')} · {a.get('source_repo')}"[:90],
                    )
                )
        except Exception as exc:
            self._box.addWidget(_lbl(f"Marketplace UNAVAILABLE: {exc}", 11, C.AMB))


class DiscoverPage(_BasePage):
    """Multi-source discovery — dual-surface with Web DiscoverPanel."""

    def __init__(self, win, parent=None):
        super().__init__(
            "DISCOVER",
            "GitHub · npm · PyPI · Hugging Face · local — core.capability_discovery",
            parent,
        )
        self._win = win
        self._q = QLineEdit()
        self._q.setPlaceholderText("Search capabilities…")
        self._q.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;"
        )
        self._q.returnPressed.connect(self.refresh)
        row = QHBoxLayout()
        row.addWidget(self._q, 1)
        row.addWidget(_btn("DISCOVER", self.refresh, primary=True))
        self.body.addLayout(row)
        self._health = _lbl("", 10, C.TEXT_DIM)
        self.body.addWidget(self._health)
        self._panel = HoloPanel("RESULTS", "no auto-install")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self.body.addStretch()

    def refresh(self) -> None:
        _clear(self._box)
        q = (self._q.text() or "").strip()
        if not q:
            self._box.addWidget(_lbl("Enter a query to discover capabilities.", 11, C.TEXT_DIM))
            return
        try:
            from core.capability_discovery import discover_capabilities
            data = discover_capabilities(q, include_remote=True) or {}
            sources = data.get("sources") or {}
            self._health.setText(
                " · ".join(f"{k}: {v}" for k, v in sources.items()) or "No source health"
            )
            rows = data.get("results") or []
            if not rows:
                self._box.addWidget(_lbl(f"No results for “{q}”.", 11, C.TEXT_DIM))
                return
            for it in rows[:40]:
                self._box.addWidget(
                    DataRow(
                        f"{it.get('source')} · {it.get('name')}",
                        str(it.get("description") or it.get("install") or "")[:90],
                    )
                )
        except Exception as exc:
            self._box.addWidget(_lbl(f"Discover UNAVAILABLE: {exc}", 11, C.AMB))


class AlertsPage(_BasePage):
    """Notifications / Alerts — dual-surface with Web notifications window."""

    def __init__(self, win, parent=None):
        super().__init__(
            "ALERTS & NOTIFICATIONS",
            "core.ayat_store.list_notifications — honest empty state",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("MARK ALL READ", self._mark_read))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._panel = HoloPanel("INBOX", "newest first")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self.body.addStretch()

    def _mark_read(self) -> None:
        try:
            from core.ayat_store import mark_notifications_read
            mark_notifications_read("")
            self.refresh()
        except Exception as exc:
            _clear(self._box)
            self._box.addWidget(_lbl(f"Mark-read failed: {exc}", 11, C.AMB))

    def refresh(self) -> None:
        _clear(self._box)
        try:
            from core.ayat_store import list_notifications
            rows = list_notifications(limit=40) or []
            if not rows:
                self._box.addWidget(_lbl("No notifications yet.", 11, C.TEXT_DIM))
                return
            for n in rows:
                unread = not bool(n.get("is_read"))
                title = str(n.get("title") or n.get("type") or "Alert")
                body = str(n.get("message") or n.get("body") or n.get("detail") or "")
                colour = "AMB" if unread else None
                self._box.addWidget(DataRow(("● " if unread else "○ ") + title[:40], body[:90], colour))
        except Exception as exc:
            self._box.addWidget(_lbl(f"Alerts UNAVAILABLE: {exc}", 11, C.AMB))
