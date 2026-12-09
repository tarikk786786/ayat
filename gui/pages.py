"""gui/pages.py — AYAT Spatial OS Pages.

Every page connects to its actual subsystem (never fake telemetry; missing
sensors or disconnected services report UNAVAILABLE / DISCONNECTED).
Design language: Deep Emerald (#103B36), Champagne Gold (#C5A46D),
Warm Ivory (#F7F2E7), Charcoal (#171A1E).
Created by Tarik Islam.
"""
from __future__ import annotations

import csv
import datetime
import json
import math
import os
import platform
import time
from pathlib import Path

import psutil
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QGuiApplication
from PyQt6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QSlider, QStackedWidget, QTabWidget,
    QTextEdit, QVBoxLayout, QWidget,
)

from gui.look import LOOK
from gui.metrics import _metrics
from gui.style import btn_css, px_font, scroll_css
from gui.theme import APP_CREATOR, APP_PROTOCOL, APP_VERSION, BASE_DIR, C
from gui.widgets import DataRow, HoloPanel, RingGauge, Sparkline

_OS = platform.system()


def _card_style() -> str:
    return (
        f"background: {C.PANEL}; border: 1px solid {C.BORDER}; "
        f"border-radius: 6px;"
    )


def _lbl(text: str, size: int = 11, color: str | None = None, bold: bool = False, mono: bool = False) -> QLabel:
    l = QLabel(text)
    l.setFont(px_font(size, QFont.Weight.DemiBold if bold else QFont.Weight.Normal, mono=mono))
    l.setStyleSheet(f"color: {color or C.TEXT}; background: transparent; border: none;")
    l.setWordWrap(True)
    l.setMinimumHeight(size + 8)
    return l


def _badge(text: str, kind: str = "PRI") -> QLabel:
    col = getattr(C, kind, C.PRI)
    l = QLabel(f" {text} ")
    l.setFont(px_font(9, QFont.Weight.DemiBold, spacing=1.0))
    l.setStyleSheet(
        f"color: {col}; background: {C.PANEL2}; border: 1px solid {col}; "
        f"border-radius: 3px; padding: 2px 6px;"
    )
    l.setSizePolicy(l.sizePolicy().horizontalPolicy(), l.sizePolicy().verticalPolicy())
    return l


def _scroll_wrap(inner: QWidget) -> QScrollArea:
    sc = QScrollArea()
    sc.setWidget(inner)
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.Shape.NoFrame)
    sc.setStyleSheet("QScrollArea { background: transparent; border: none; }" + scroll_css())
    return sc


def _btn(text: str, slot, primary: bool = False, height: int = 30) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(height)
    b.setFont(px_font(10, QFont.Weight.DemiBold, spacing=1.0))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(btn_css("primary" if primary else "dim"))
    b.clicked.connect(slot)
    return b


class _BasePage(QWidget):
    """Common header + scrollable body for every AYAT OS page."""

    def __init__(self, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.setSpacing(10)
        tcol = QVBoxLayout()
        tcol.setSpacing(2)
        self._title_lbl = _lbl(title, 16, C.WHITE, bold=True)
        self._sub_lbl = _lbl(subtitle, 10, C.TEXT_DIM)
        tcol.addWidget(self._title_lbl)
        tcol.addWidget(self._sub_lbl)
        hdr.addLayout(tcol, 1)
        self._hdr_right = QHBoxLayout()
        self._hdr_right.setSpacing(6)
        hdr.addLayout(self._hdr_right)
        root.addLayout(hdr)

        self._body_w = QWidget()
        self._body_w.setStyleSheet("background: transparent;")
        self.body = QVBoxLayout(self._body_w)
        self.body.setContentsMargins(0, 0, 6, 0)
        self.body.setSpacing(10)
        root.addWidget(_scroll_wrap(self._body_w), 1)

    def on_show(self) -> None:
        """Called whenever this page becomes active."""
        self.refresh()

    def refresh(self) -> None:
        pass


# ── 1. AI BRAIN ───────────────────────────────────────────────────────────────
class AIBrainPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "AI BRAIN & MODEL ENGINE",
            "Active LLM provider, capabilities, context limits, fallback order, and live configuration",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("OPEN PROVIDERS PANEL", win._open_providers, primary=True))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh))

        self._status_panel = HoloPanel("ACTIVE CONFIGURATION", "LIVE")
        self._rows: dict[str, DataRow] = {}
        for k in ("PROVIDER", "CONVERSATION MODEL", "THINKING MODE", "API KEY", "LOCAL ONLY", "FALLBACK ORDER"):
            r = DataRow(k, "--")
            self._rows[k] = r
            self._status_panel.body.addWidget(r)
        self.body.addWidget(self._status_panel)

        self._models_panel = HoloPanel("8-BRAIN COGNITIVE ORCHESTRATOR", "core/brain_orchestrator.py")
        self._model_box = QVBoxLayout()
        self._model_box.setSpacing(6)
        self._models_panel.body.addLayout(self._model_box)
        self.body.addWidget(self._models_panel)

        ctrl = HoloPanel("BRAIN CONTROLS", "CONFIG")
        crow = QHBoxLayout()
        self._think_btn = _btn("TOGGLE THINKING MODE", self._toggle_thinking)
        crow.addWidget(self._think_btn)
        crow.addWidget(_btn("CONFIGURE API KEY", win._show_setup))
        crow.addStretch()
        ctrl.body.addLayout(crow)
        self.body.addWidget(ctrl)
        self.body.addStretch()

    def _toggle_thinking(self):
        try:
            from memory.config_manager import get_thinking_enabled, save_thinking_enabled
            cur = get_thinking_enabled()
            save_thinking_enabled(not cur)
        except Exception:
            pass
        self.refresh()

    def refresh(self) -> None:
        try:
            from core.brain_orchestrator import get_brain_status
            st = get_brain_status()
            self._rows["PROVIDER"].set_value(st["active_provider"], "GREEN" if (st["has_key"] or st["local_only"]) else "AMB")
            self._rows["CONVERSATION MODEL"].set_value("gemini-3.1-flash-live-preview" if not st["local_only"] else "Custom Local LLM", "PRI")
            self._rows["THINKING MODE"].set_value("ENABLED" if st["thinking_enabled"] else "STANDARD", "GREEN" if st["thinking_enabled"] else "TEXT_DIM")
            self._rows["API KEY"].set_value("CONFIGURED" if st["has_key"] else "MISSING", "GREEN" if st["has_key"] else "RED")
            self._rows["LOCAL ONLY"].set_value("YES" if st["local_only"] else "NO")
            self._rows["FALLBACK ORDER"].set_value(" -> ".join(st["fallback_order"]))
            roles = st["roles"]
        except Exception as e:
            self._rows["PROVIDER"].set_value(f"UNAVAILABLE ({e})", "RED")
            roles = []

        while self._model_box.count():
            it = self._model_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        for r in roles:
            card = QFrame()
            card.setStyleSheet(_card_style())
            hl = QHBoxLayout(card)
            hl.setContentsMargins(10, 8, 10, 8)
            hl.addWidget(_lbl(r["title"], 11, C.WHITE, bold=True), 2)
            hl.addWidget(_lbl(r["model"], 10, C.PRI), 2)
            hl.addWidget(_lbl(r["purpose"], 10, C.TEXT_MED), 3)
            hl.addWidget(_badge(r["state"], "GREEN" if r["state"] == "READY" else "AMB"), 0)
            self._model_box.addWidget(card)


# ── 2. VOICE STUDIO ───────────────────────────────────────────────────────────
class VoiceStudioPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "VOICE STUDIO",
            "Indian female voice profile, Hindi / Hinglish / Urdu capability, microphone, speaker & wake word",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("AUDIO DEVICES", win._open_audio_devices, primary=True))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh))

        info = HoloPanel("VOICE & LANGUAGE PROFILE", "LIVE")
        self._v_rows: dict[str, DataRow] = {}
        for k in ("ACTIVE VOICE", "PERSONA", "SUPPORTED LANGUAGES", "WAKE WORD", "PUSH-TO-TALK", "MICROPHONE", "SPEAKERS"):
            r = DataRow(k, "--")
            self._v_rows[k] = r
            info.body.addWidget(r)
        self.body.addWidget(info)

        sel = HoloPanel("VOICE & LANGUAGE SELECTION", "CONTROLS")
        form = QHBoxLayout()
        form.addWidget(_lbl("Voice:", 11, C.TEXT_MED))
        self._voice_cb = QComboBox()
        self._voice_cb.addItems(["Aoede (Warm Female - Recommended)", "Kore (Clear Female)", "Charon", "Puck", "Fenrir"])
        self._voice_cb.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        form.addWidget(self._voice_cb, 1)

        form.addWidget(_lbl("Speech Language:", 11, C.TEXT_MED))
        self._lang_cb = QComboBox()
        self._lang_cb.addItems(["Auto (English / Hindi / Hinglish / Urdu)", "Hinglish (Indian English + Hindi)", "Hindi (हिन्दी)", "Urdu (اردو)", "English (India)"])
        self._lang_cb.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        form.addWidget(self._lang_cb, 1)
        form.addWidget(_btn("APPLY", self._apply_voice, primary=True))
        sel.body.addLayout(form)

        acts = QHBoxLayout()
        acts.addWidget(_btn("CALIBRATE MICROPHONE (LOCAL)", self._test_mic))
        acts.addWidget(_btn("PREVIEW VOICE", self._preview_voice))
        acts.addWidget(_btn("TOGGLE WAKE WORD", self._toggle_wake))
        self._profile_cb = QComboBox()
        self._profile_cb.addItems(["Smart Conversation", "Noisy Environment", "Headphones", "Studio / Natural Voice", "Low-Latency Mode"])
        self._profile_cb.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        acts.addWidget(self._profile_cb)
        acts.addStretch()
        sel.body.addLayout(acts)
        self._test_lbl = _lbl("Audio test idle.", 10, C.TEXT_DIM)
        sel.body.addWidget(self._test_lbl)
        self.body.addWidget(sel)

        aud_p = HoloPanel("VEXYL-TTS & LANGUAGE-AWARE VOICE ROUTER", "providers/tts_vexyl.py · core/voice_router.py")
        vrow = QHBoxLayout()
        self._vexyl_spk = QComboBox()
        self._vexyl_spk.addItems(["Divya (hi-IN Hindi/Hinglish)", "Zainab (ur-IN Urdu)"])
        self._vexyl_spk.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        self._vexyl_style = QComboBox()
        self._vexyl_style.addItems(["warm", "default"])
        self._vexyl_style.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        self._vexyl_emo = QComboBox()
        self._vexyl_emo.addItems(["calm", "affectionate", "playful", "reassuring", "happy", "sad", "apologetic", "professional"])
        self._vexyl_emo.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        vrow.addWidget(_lbl("VEXYL Speaker:", 10, C.TEXT_MED))
        vrow.addWidget(self._vexyl_spk)
        vrow.addWidget(_lbl("Style:", 10, C.TEXT_MED))
        vrow.addWidget(self._vexyl_style)
        vrow.addWidget(_lbl("Emotion:", 10, C.TEXT_MED))
        vrow.addWidget(self._vexyl_emo)
        vrow.addWidget(_btn("AUDITION VEXYL", self._audition_vexyl, primary=True))
        aud_p.body.addLayout(vrow)

        arow = QHBoxLayout()
        self._route_inp = QLineEdit()
        self._route_inp.setPlaceholderText("Test sentence (e.g. 'Assalam Alaikum Tarik, kaise ho?' or 'Haan yaar, aaj kaam karte hain')…")
        self._route_inp.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        arow.addWidget(self._route_inp, 1)
        arow.addWidget(_btn("DETECT & ROUTE", self._test_route, primary=True))
        aud_p.body.addLayout(arow)
        self._route_out = _lbl("Enter a sentence to test Hinglish / Hindi / Urdu / English voice routing.", 10, C.PRI)
        aud_p.body.addWidget(self._route_out)

        prow = QHBoxLayout()
        self._pron_locale = QComboBox()
        self._pron_locale.addItems(["hi-IN", "ur-IN", "en-IN"])
        self._pron_locale.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        self._pron_alias = QLineEdit()
        self._pron_alias.setPlaceholderText("Pronunciation alias for 'Tarik' (default: तारिक़ / طارق / Tah-rik)…")
        self._pron_alias.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        prow.addWidget(_lbl("Name Pronunciation (Tarik):", 10, C.TEXT_MED))
        prow.addWidget(self._pron_locale)
        prow.addWidget(self._pron_alias, 1)
        prow.addWidget(_btn("SAVE OVERRIDE", self._save_pronunciation))
        aud_p.body.addLayout(prow)

        self._voice_table_box = QVBoxLayout()
        self._voice_table_box.setSpacing(4)
        aud_p.body.addLayout(self._voice_table_box)
        self.body.addWidget(aud_p)
        self.body.addStretch()

    def _test_route(self):
        try:
            from core.voice_router import route_voice
            res = route_voice(self._route_inp.text())
            self._route_out.setText(
                f"Language: {res['detected_language']}  |  Engine: {res['engine']}  |  "
                f"Voice: {res['voice_id']}  |  Urdu Support: {'YES' if res['supports_urdu'] else 'NO'}  |  {res['status']}"
            )
        except Exception as e:
            self._route_out.setText(f"Route error: {e}")

    def _audition_vexyl(self):
        txt = self._route_inp.text().strip() or "Assalamu Alaikum Tarik, kaise ho aap aaj? Sab theek hai."
        spk = self._vexyl_spk.currentText()
        lang_code = "ur-IN" if "Zainab" in spk else "hi-IN"
        style = self._vexyl_style.currentText()
        emo = self._vexyl_emo.currentText()
        try:
            from providers.tts_vexyl import synthesize as vexyl_synth
            res = vexyl_synth(txt, lang_code=lang_code, style=style, emotion=emo, timeout=15.0)
            if res.get("ok") and res.get("audio_bytes"):
                import io, soundfile as sf, sounddevice as sd, numpy as np
                data, sr = sf.read(io.BytesIO(res["audio_bytes"]), dtype="float32")
                rms = float(np.sqrt(np.mean(data ** 2)))
                if hasattr(self._win, "hud"):
                    self._win.hud._emotion = emo
                    self._win.hud.push_audio_level(min(1.0, rms * 4.0))
                sd.play(data, sr)
                self._route_out.setText(f"VEXYL {res['speaker']} ({style}/{emo}) played — {res.get('latency_ms', 0)} ms")
            else:
                self._route_out.setText(f"VEXYL {res.get('status', 'OFFLINE')}: Start vexyl-tts server (port 8092) or set VEXYL_TTS_URL")
        except Exception as e:
            self._route_out.setText(f"VEXYL audition error: {e}")

    def _save_pronunciation(self):
        alias = self._pron_alias.text().strip()
        if not alias:
            self._route_out.setText("Enter a pronunciation alias for 'Tarik' first.")
            return
        try:
            from core.pronunciation import save_override
            res = save_override("Tarik", self._pron_locale.currentText(), alias)
            self._route_out.setText(f"Saved persistent pronunciation for Tarik ({res['locale']}): {res['alias']} (display text unchanged)")
            self._pron_alias.clear()
        except Exception as e:
            self._route_out.setText(f"Pronunciation save error: {e}")

    def _apply_voice(self):
        vname = self._voice_cb.currentText().split(" ")[0].strip()
        try:
            from memory.config_manager import save_voice
            save_voice(vname)
        except Exception:
            pass
        self._test_lbl.setText(f"Saved voice: {vname} · Language profile: {self._lang_cb.currentText()}")
        self.refresh()

    def _test_mic(self):
        try:
            from core.audio_intelligence import calibrate_microphone
            res = calibrate_microphone(duration_sec=0.4)
            if res.get("ok"):
                self._test_lbl.setText(
                    f"Mic '{res.get('device')}' @ {res.get('sample_rate')}Hz — Score: {res['score']}/100 | "
                    f"SNR: {res['snr_db']} dB | RMS: {res['rms']:.4f} | Status: {res['status']} (not saved)"
                )
            else:
                self._test_lbl.setText(f"Mic calibration UNAVAILABLE: {res.get('error', '')}")
        except Exception as e:
            self._test_lbl.setText(f"Mic test UNAVAILABLE: {e}")

    def _preview_voice(self):
        """Play a human neural preview via the same ladder as the WebView dashboard."""
        sample = "Assalamu Alaikum Tarik. Main AYAT hoon — aapki warm, caring companion."
        try:
            from core.voice_pipeline import synthesize_speech
            res = synthesize_speech(sample, preferred_voice="edge", style="warm", emotion="affectionate", speed=1.0)
            if not res.get("ok") or not res.get("audio_b64"):
                self._test_lbl.setText(
                    f"Voice preview failed: {res.get('error') or res.get('status') or 'NO_AUDIO'}. "
                    "Install edge-tts or set OPENAI_API_KEY."
                )
                return
            import base64
            import io
            audio = base64.b64decode(res["audio_b64"])
            fmt = str(res.get("format") or "wav").lower()
            try:
                import sounddevice as sd
                import numpy as np
                if fmt in ("mp3", "mpeg"):
                    try:
                        import miniaudio
                        decoded = miniaudio.decode(audio, output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1)
                        samples = np.array(decoded.samples, dtype=np.float32)
                        sr = int(decoded.sample_rate)
                    except Exception:
                        # Write temp mp3 and let soundfile try; else report engine name only.
                        import tempfile
                        from pathlib import Path
                        tmp = Path(tempfile.gettempdir()) / "ayat_voice_preview.mp3"
                        tmp.write_bytes(audio)
                        self._test_lbl.setText(
                            f"Synthesized {res.get('engine')} / {res.get('speaker')} "
                            f"({res.get('latency_ms')} ms) → {tmp} (install miniaudio to auto-play mp3)."
                        )
                        return
                else:
                    import soundfile as sf
                    samples, sr = sf.read(io.BytesIO(audio), dtype="float32")
                sd.play(samples, sr)
                self._test_lbl.setText(
                    f"Played {res.get('engine')} · {res.get('speaker')} · {res.get('latency_ms')} ms"
                    + (f" · {res.get('note')}" if res.get('note') else "")
                )
            except Exception as play_err:
                self._test_lbl.setText(
                    f"Synthesized OK ({res.get('engine')}/{res.get('speaker')}) but playback failed: {play_err}"
                )
        except Exception as e:
            self._test_lbl.setText(f"Voice preview UNAVAILABLE: {e}")

    def _toggle_wake(self):
        try:
            from memory.config_manager import get_wake_word_enabled, save_wake_word_enabled
            save_wake_word_enabled(not get_wake_word_enabled())
        except Exception:
            pass
        self.refresh()

    def refresh(self) -> None:
        try:
            from memory.config_manager import get_push_to_talk_enabled, get_voice, get_wake_word_enabled
            v = get_voice()
            ww = get_wake_word_enabled()
            ptt = get_push_to_talk_enabled()
            self._v_rows["ACTIVE VOICE"].set_value(v, "PRI")
            self._v_rows["PERSONA"].set_value("Indian Female (Warm, Multilingual)" if v in ("Aoede", "Kore") else v)
            self._v_rows["SUPPORTED LANGUAGES"].set_value("English, Hindi, Hinglish, Urdu (Auto-detect)", "GREEN")
            wake_lbl = "DISABLED"
            if ww:
                try:
                    from core.wake_word import wake_phrase_label
                    wake_lbl = f"ENABLED ({wake_phrase_label()})"
                except Exception:
                    wake_lbl = "ENABLED ('Hey Ayat')"
            self._v_rows["WAKE WORD"].set_value(wake_lbl, "GREEN" if ww else "TEXT_DIM")
            self._v_rows["PUSH-TO-TALK"].set_value("ENABLED" if ptt else "DISABLED")
        except Exception as e:
            self._v_rows["ACTIVE VOICE"].set_value(f"UNAVAILABLE ({e})", "RED")

        try:
            import sounddevice as sd
            in_dev = sd.query_devices(kind="input")["name"]
            out_dev = sd.query_devices(kind="output")["name"]
            self._v_rows["MICROPHONE"].set_value(in_dev, "GREEN")
            self._v_rows["SPEAKERS"].set_value(out_dev, "GREEN")
        except Exception:
            self._v_rows["MICROPHONE"].set_value("UNAVAILABLE", "AMB")
            self._v_rows["SPEAKERS"].set_value("UNAVAILABLE", "AMB")

        while self._voice_table_box.count():
            it = self._voice_table_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        try:
            from core.voice_router import VOICE_CATALOG
            for vp in VOICE_CATALOG:
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                hl.setContentsMargins(10, 6, 10, 6)
                hl.addWidget(_lbl(f"{vp.engine} · {vp.voice_id}", 10, C.WHITE, bold=True), 2)
                hl.addWidget(_lbl(", ".join(vp.languages), 10, C.PRI), 2)
                hl.addWidget(_badge("URDU OK" if vp.supports_urdu else "NO URDU", "GREEN" if vp.supports_urdu else "AMB"), 0)
                hl.addWidget(_lbl(vp.notes, 9, C.TEXT_DIM), 3)
                self._voice_table_box.addWidget(card)
        except Exception:
            pass


# ── 3. AVATAR STUDIO ──────────────────────────────────────────────────────────
class AvatarStudioPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "AVATAR & 3D PRESENCE STUDIO",
            "Switch between 3D Reactor, Arc Core, and 3D Human Avatar; control motion, lighting & expressions",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("APPEARANCE DRAWER", win._open_appearance, primary=True))

        mode_p = HoloPanel("RENDERING MODE", "humanoid-first · reactor support-only")
        mrow = QHBoxLayout()
        mrow.addWidget(_btn("3D HUMAN AVATAR (LIP-SYNC)", lambda: self._set_style("face"), primary=True))
        mrow.addWidget(_btn("ARC CORE (TELEMETRY)", lambda: self._set_style("deck")))
        mrow.addWidget(_btn("3D REACTOR (SUPPORT CORE)", lambda: self._set_style("core")))
        mode_p.body.addLayout(mrow)
        self._mode_lbl = _lbl("", 10, C.PRI)
        mode_p.body.addWidget(self._mode_lbl)
        self.body.addWidget(mode_p)

        look_p = HoloPanel("COMPANION LOOK", "modest · dual-surface with Web OS")
        orow = QHBoxLayout()
        orow.addWidget(_lbl("Outfit", 10, C.TEXT_MED))
        for label, key in (
            ("EMERALD GOLD", "emerald_gold"),
            ("CREAM PEARL", "cream_pearl"),
            ("ROYAL OLIVE", "royal_olive"),
        ):
            orow.addWidget(_btn(label, lambda _=False, k=key: self._set_outfit(k)))
        look_p.body.addLayout(orow)
        hrow = QHBoxLayout()
        hrow.addWidget(_btn("HIJAB ON", lambda: self._set_hijab(True), primary=True))
        hrow.addWidget(_btn("HIJAB OFF", lambda: self._set_hijab(False)))
        for label, g in (("IDLE HANDS", "idle"), ("SALAAM", "salaam"), ("NAMASTE", "namaste")):
            hrow.addWidget(_btn(label, lambda _=False, gg=g: self._set_gesture(gg)))
        look_p.body.addLayout(hrow)
        look_p.body.addWidget(
            _lbl(
                "Portrait-first humanoid on Command Center + this studio. Optional VRM: static/os/avatars/ayat.vrm. SupportOrb stays support chrome only.",
                10,
                C.TEXT_DIM,
            )
        )
        self.body.addWidget(look_p)

        exp_p = HoloPanel("MOTION & EXPRESSION CONTROLS", "REAL-TIME")
        erow = QHBoxLayout()
        for label, m in (("FULL MOTION", "full"), ("CALM", "calm"), ("REDUCED MOTION (OFF)", "off")):
            erow.addWidget(_btn(label, lambda _=False, mv=m: LOOK.set("motion", mv)))
        exp_p.body.addLayout(erow)

        ex_row = QHBoxLayout()
        ex_row.addWidget(_lbl("Test Expression / State:", 10, C.TEXT_MED))
        for label, st in (
            ("CALM / IDLE", "IDLE"),
            ("LISTENING", "LISTENING"),
            ("SPEAKING", "SPEAKING"),
            ("THINKING", "THINKING"),
            ("WORKING", "EXECUTING"),
            ("COMPLETED", "COMPLETED"),
        ):
            ex_row.addWidget(_btn(label, lambda _=False, s=st: self._win.set_state(s)))
        exp_p.body.addLayout(ex_row)

        self._status_rows = {}
        for k in ("CURRENT MODE", "LIP-SYNC ENGINE", "MOTION PROFILE", "PARALLAX", "CAMERA STATUS"):
            r = DataRow(k, "--")
            self._status_rows[k] = r
            exp_p.body.addWidget(r)
        self.body.addWidget(exp_p)

        emo_p = HoloPanel("EMOTIONAL INTELLIGENCE ENGINE", "core/emotion_engine.py")
        erow2 = QHBoxLayout()
        self._emo_inp = QLineEdit()
        self._emo_inp.setPlaceholderText("Test emotional context (e.g. 'I am feeling overwhelmed today, just listen')…")
        self._emo_inp.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        erow2.addWidget(self._emo_inp, 1)
        erow2.addWidget(_btn("ANALYSE", self._test_emotion, primary=True))
        emo_p.body.addLayout(erow2)
        self._emo_out = _lbl("Context-aware emotion engine ready (transparent AI, uncertainty-aware).", 10, C.PRI)
        emo_p.body.addWidget(self._emo_out)
        pgrid = QGridLayout()
        presets = ["joy", "affection", "caring", "playful", "curiosity", "sukoon", "shukr", "sabr", "rahmah", "sadness", "apology", "calm"]
        for idx, em in enumerate(presets):
            pgrid.addWidget(_btn(em.upper(), lambda _=False, e=em: self._preview_emotion(e)), idx // 4, idx % 4)
        emo_p.body.addLayout(pgrid)
        self.body.addWidget(emo_p)
        self.body.addStretch()

    def _preview_emotion(self, emo: str):
        try:
            from core.emotion_engine import get_emotion_engine, load_emotion_library
            eng = get_emotion_engine()
            res = eng.apply_user_correction(emo)
            preset = load_emotion_library().get(emo, {})
            self._win.hud._emotion = emo
            self._win.hud.update()
            self._emo_out.setText(
                f"Preview: {res.primary_emotion.upper()} | Voice Style: {preset.get('voice_style', 'calm')} | "
                f"Gesture: {preset.get('gesture', 'calm_breathing')} | Brow: {preset.get('brow', 0.0)}"
            )
        except Exception as e:
            self._emo_out.setText(f"Emotion preview error: {e}")

    def _test_emotion(self):
        try:
            from core.emotion_engine import get_emotion_engine
            plan = get_emotion_engine().build_response_plan(self._emo_inp.text())
            a = plan["assessment"]
            self._win.hud._emotion = a["primary_emotion"]
            self._emo_out.setText(
                f"Emotion: {a['primary_emotion']} (secondary: {', '.join(a['secondary_emotions']) or 'none'}) | "
                f"Intensity: {a['intensity']:.0%} | Voice: {plan['voice_style']} | Gesture: {plan['gesture']}"
            )
        except Exception as e:
            self._emo_out.setText(f"Emotion engine error: {e}")

    def _set_style(self, st: str):
        try:
            self._win.hud.set_hud_style(st)
            from memory.config_manager import save_hud_style
            save_hud_style(st)
        except Exception:
            pass
        self.refresh()

    def _set_outfit(self, key: str) -> None:
        LOOK.set("avatar_outfit", key)
        self.refresh()

    def _set_hijab(self, on: bool) -> None:
        LOOK.set("avatar_hijab", bool(on))
        self.refresh()

    def _set_gesture(self, g: str) -> None:
        LOOK.set("avatar_gesture", g)
        try:
            if hasattr(self._win, "set_gesture"):
                self._win.set_gesture(g)
        except Exception:
            pass
        self.refresh()

    def refresh(self) -> None:
        style = getattr(self._win.hud, "hud_style", "core")
        self._mode_lbl.setText(f"Active 3D presentation: {style.upper()}")
        self._status_rows["CURRENT MODE"].set_value(style.upper(), "PRI")
        self._status_rows["LIP-SYNC ENGINE"].set_value("ACTIVE (Viseme + Audio RMS)" if getattr(self._win.hud, "_avatar", None) else "STANDBY", "GREEN")
        self._status_rows["MOTION PROFILE"].set_value(str(LOOK.get("motion", "full")).upper())
        self._status_rows["PARALLAX"].set_value("ON" if LOOK.get("parallax", True) else "OFF")
        self._status_rows["CAMERA STATUS"].set_value("ACTIVE" if getattr(self._win, "_cam_streaming", False) else "IDLE")
        look = (
            f"outfit={LOOK.get('avatar_outfit', 'emerald_gold')} · "
            f"hijab={'on' if LOOK.get('avatar_hijab', True) else 'off'} · "
            f"gesture={LOOK.get('avatar_gesture', 'idle')}"
        )
        self._mode_lbl.setText(f"Active 3D presentation: {style.upper()} · {look}")


# ── 4. SKILL CENTER ───────────────────────────────────────────────────────────
class SkillCenterPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "SKILL & PLUGIN CENTER",
            "Installed plugins, health status, dependencies, and safe reload controls",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("PLUGIN MANAGER", win._open_plugin_manager, primary=True))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh))

        self._search = QLineEdit()
        self._search.setPlaceholderText("Filter skills / plugins by name or status…")
        self._search.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        self._search.textChanged.connect(self.refresh)
        self.body.addWidget(self._search)

        cpanel = HoloPanel("CAPABILITY FACTORY (CREATE SKILL)", "core/capability_factory.py")
        crow = QHBoxLayout()
        self._new_sk_name = QLineEdit()
        self._new_sk_name.setPlaceholderText("Skill ID (e.g. uptime_monitor)…")
        self._new_sk_name.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        self._new_sk_purpose = QLineEdit()
        self._new_sk_purpose.setPlaceholderText("Purpose / workflow description…")
        self._new_sk_purpose.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        crow.addWidget(self._new_sk_name, 1)
        crow.addWidget(self._new_sk_purpose, 2)
        crow.addWidget(_btn("CREATE SKILL", self._create_skill, primary=True))
        cpanel.body.addLayout(crow)
        self._sk_msg = _lbl("", 9, C.PRI)
        cpanel.body.addWidget(self._sk_msg)
        self.body.addWidget(cpanel)

        dpanel = HoloPanel("MULTI-SOURCE CAPABILITY DISCOVERY (GITHUB · PYPI · NPM · HUGGING FACE)", "core/capability_discovery.py")
        drow = QHBoxLayout()
        self._disc_inp = QLineEdit()
        self._disc_inp.setPlaceholderText("Discover external skills, MCP servers, packages, or models (e.g. 'mcp browser', 'indic tts')…")
        self._disc_inp.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        drow.addWidget(self._disc_inp, 1)
        drow.addWidget(_btn("DISCOVER ONLINE", self._run_discovery, primary=True))
        dpanel.body.addLayout(drow)
        self._disc_status = _lbl("Enter a query to search GitHub, PyPI, npm, Hugging Face, and local capabilities.", 9, C.TEXT_DIM)
        dpanel.body.addWidget(self._disc_status)
        self._disc_box = QVBoxLayout()
        self._disc_box.setSpacing(4)
        dpanel.body.addLayout(self._disc_box)
        self.body.addWidget(dpanel)

        self._list_panel = HoloPanel("REGISTERED SKILLS, PLUGINS & ACTIONS", "LIVE")
        self._list_box = QVBoxLayout()
        self._list_box.setSpacing(6)
        self._list_panel.body.addLayout(self._list_box)
        self.body.addWidget(self._list_panel)
        self.body.addStretch()

    def _create_skill(self):
        name = self._new_sk_name.text().strip()
        purpose = self._new_sk_purpose.text().strip()
        if not name or not purpose:
            self._sk_msg.setText("Enter both a Skill ID and a purpose.")
            return
        try:
            from core.capability_factory import create_skill
            res = create_skill(name, purpose)
            self._sk_msg.setText(f"Created/updated skill '{res['slug']}' v{res['version']}")
            self._new_sk_name.clear()
            self._new_sk_purpose.clear()
        except Exception as e:
            self._sk_msg.setText(f"Error: {e}")
        self.refresh()

    def _run_discovery(self):
        q = self._disc_inp.text().strip()
        if not q:
            return
        while self._disc_box.count():
            it = self._disc_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        try:
            from core.capability_discovery import discover_capabilities
            res = discover_capabilities(q, include_remote=True)
            src_str = " · ".join(f"{k}: {v}" for k, v in res["sources"].items())
            self._disc_status.setText(f"Found {res['count']} results  |  {src_str}")
            for item in res["results"][:12]:
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                hl.setContentsMargins(10, 6, 10, 6)
                hl.addWidget(_lbl(item["name"], 10, C.WHITE, bold=True), 2)
                hl.addWidget(_badge(item["source"].upper(), "PRI"), 0)
                hl.addWidget(_lbl(item.get("description", ""), 9, C.TEXT_MED), 3)
                hl.addWidget(_lbl(item.get("install", ""), 9, C.GREEN, mono=True), 2)
                self._disc_box.addWidget(card)
        except Exception as e:
            self._disc_status.setText(f"Discovery error: {e}")

    def refresh(self) -> None:
        while self._list_box.count():
            it = self._list_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        q = self._search.text().strip().lower()
        try:
            from core.skill_registry import list_builtin_actions, list_skills
            for sk in list_skills():
                blob = f"{sk['name']} {sk['category']} {sk['purpose']}".lower()
                if q and q not in blob:
                    continue
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                hl.setContentsMargins(10, 8, 10, 8)
                hl.addWidget(_lbl(sk["name"], 11, C.WHITE, bold=True), 2)
                hl.addWidget(_lbl(f"{sk['category']} v{sk['version']}", 10, C.PRI), 1)
                hl.addWidget(_badge(sk["status"], "GREEN" if sk["status"] == "READY" else "AMB"), 0)
                hl.addWidget(_lbl(f"{sk['purpose']} [{sk['permissions']}]", 10, C.TEXT_DIM), 3)
                self._list_box.addWidget(card)
            actions = [a for a in list_builtin_actions() if not q or q in a.lower()]
            if actions:
                self._list_box.addWidget(_lbl(f"Built-in Core Actions ({len(actions)}): " + ", ".join(actions), 10, C.TEXT_MED))
        except Exception:
            pass

        items = []
        if callable(getattr(self._win, "get_plugins", None)):
            try:
                items = self._win.get_plugins() or []
            except Exception:
                items = []
        if not items:
            pdir = BASE_DIR / "plugins"
            if pdir.exists():
                for f in sorted(pdir.glob("*.py")):
                    if not f.name.startswith("_"):
                        items.append({"name": f.stem, "status": "DISCOVERED", "description": f.name})

        if not items:
            self._list_box.addWidget(_lbl("No external plugins installed in plugins/. Built-in core tools are active.", 11, C.TEXT_DIM))
            return

        for p in items:
            name = str(p.get("name", "unknown"))
            status = str(p.get("status", p.get("state", "UNKNOWN"))).upper()
            desc = str(p.get("description", p.get("error", "")))
            if q and q not in name.lower() and q not in status.lower() and q not in desc.lower():
                continue
            card = QFrame()
            card.setStyleSheet(_card_style())
            hl = QHBoxLayout(card)
            hl.addWidget(_lbl(name, 11, C.WHITE, bold=True), 2)
            hl.addWidget(_badge(status, "GREEN" if "LOAD" in status or "BUILT" in status else "AMB"), 0)
            hl.addWidget(_lbl(desc or "Installed plugin", 10, C.TEXT_DIM), 3)
            self._list_box.addWidget(card)


# ── 5. MCP CENTER ─────────────────────────────────────────────────────────────
def _sync_await(coro, timeout: float = 45.0):
    """Run an async coroutine from the Qt GUI thread without inventing success."""
    import asyncio
    import concurrent.futures

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Rare: already inside an event loop — hand off to a worker thread.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(coro)).result(timeout=timeout)


class MCPCenterPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "MCP SERVER CENTER",
            "Registered Model Context Protocol servers, tools, connection health, and permissions",
            parent,
        )
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._panel = HoloPanel("MCP SERVERS", "REGISTRY · live connect")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self._auto_p = HoloPanel("AUTOMATIONS", "create · run")
        self._auto_box = QVBoxLayout()
        self._auto_p.body.addLayout(self._auto_box)
        auto_row = QHBoxLayout()
        self._auto_name = QLineEdit()
        self._auto_name.setPlaceholderText("New automation routine…")
        self._auto_name.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;"
        )
        auto_row.addWidget(self._auto_name, 1)
        auto_row.addWidget(_btn("CREATE", self._create_auto, primary=True))
        self._auto_p.body.addLayout(auto_row)
        self._auto_p.body.addLayout(self._auto_box)
        self.body.addWidget(self._auto_p)
        self._mcp_note = _lbl("", 11, C.TEXT_MED)
        self.body.addWidget(self._mcp_note)
        self.body.addStretch()

    def _create_auto(self) -> None:
        name = self._auto_name.text().strip()
        if not name:
            self._mcp_note.setText("Enter an automation name first.")
            return
        try:
            from core.ayat_store import create_automation
            create_automation(name, "manual", "on_demand", {"type": "noop"})
            self._auto_name.clear()
            self._mcp_note.setText(f"Created automation “{name}”.")
            self.refresh()
        except Exception as exc:
            self._mcp_note.setText(f"Create failed: {type(exc).__name__}: {exc}")

    def _connect_mcp(self, server: dict) -> None:
        sid = str(server.get("id") or "")
        try:
            from core.mcp import get_mcp_manager
            res = _sync_await(get_mcp_manager().connect(server))
            self._mcp_note.setText(
                f"Connect {sid}: {res.get('status') or res.get('ok')} · {str(res.get('note') or res.get('error') or '')[:120]}"
            )
        except Exception as exc:
            self._mcp_note.setText(f"Connect {sid} failed: {type(exc).__name__}: {exc}")
        self.refresh()

    def _run_auto(self, auto_id: str) -> None:
        try:
            from core.ayat_store import run_automation
            res = run_automation(auto_id)
            self._mcp_note.setText(f"Run {auto_id}: {res.get('status') or res.get('ok') or res}")
        except Exception as exc:
            self._mcp_note.setText(f"Run failed: {type(exc).__name__}: {exc}")
        self.refresh()

    def refresh(self) -> None:
        while self._box.count():
            it = self._box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        while self._auto_box.count():
            it = self._auto_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        # Same catalogue as the web OS — core.ayat_store — not a separate JSON file.
        try:
            from core.ayat_store import list_mcp_servers, normalize_mcp_statuses
            from core.mcp import get_mcp_manager

            normalize_mcp_statuses()
            mgr = get_mcp_manager()
            servers = [mgr.live_overlay(s) for s in list_mcp_servers()]
        except Exception as e:
            self._box.addWidget(_lbl(f"Error reading MCP store: {e}", 11, C.RED))
            servers = []
        if not servers:
            self._box.addWidget(_lbl("No MCP catalogue entries in memory/ayat_os.db yet.", 11, C.AMB))
            self._box.addWidget(_lbl("Built-in AYAT action tools (actions/) and plugins (plugins/) remain available.", 10, C.TEXT_DIM))
        else:
            self._box.addWidget(_lbl(
                "Catalogue labels are REGISTERED/INTERNAL/DISABLED. CONNECTED only after a successful handshake.",
                10, C.TEXT_DIM,
            ))
            for srv in servers:
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                name = str(srv.get("name") or srv.get("id") or "MCP")
                status = str(srv.get("status") or "REGISTERED").upper()
                badge = "GREEN" if status == "CONNECTED" else (
                    "PRI" if status in ("REGISTERED", "INTERNAL") else ("AMB" if status == "DISABLED" else "PRI")
                )
                hl.addWidget(_lbl(name, 11, C.WHITE, bold=True), 2)
                hl.addWidget(_badge(status, badge), 0)
                detail = str(srv.get("endpoint") or srv.get("command") or srv.get("transport") or "")
                hl.addWidget(_lbl(detail, 10, C.TEXT_DIM), 3)
                sid = str(srv.get("id") or "")
                if sid and status != "CONNECTED":
                    hl.addWidget(_btn("CONNECT", lambda _=False, s=dict(srv): self._connect_mcp(s)), 0)
                self._box.addWidget(card)
        try:
            from core.ayat_store import list_automations
            autos = list_automations() or []
        except Exception as exc:
            self._auto_box.addWidget(_lbl(f"Automations unavailable: {type(exc).__name__}: {exc}", 11, C.AMB))
            autos = []
        if not autos:
            self._auto_box.addWidget(_lbl("No automations yet — create one above.", 11, C.TEXT_DIM))
        for a in autos[:24]:
            card = QFrame()
            card.setStyleSheet(_card_style())
            hl = QHBoxLayout(card)
            hl.addWidget(_lbl(str(a.get("name") or a.get("id") or "Auto"), 11, C.WHITE, bold=True), 2)
            hl.addWidget(_lbl(str(a.get("trigger_type") or "manual"), 10, C.TEXT_DIM), 1)
            aid = str(a.get("id") or "")
            if aid:
                hl.addWidget(_btn("RUN", lambda _=False, i=aid: self._run_auto(i), primary=True), 0)
            self._auto_box.addWidget(card)


# ── 6. AGENT & TASK CENTER ────────────────────────────────────────────────────
class AgentTaskPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "AGENTS, TASKS & AUTOMATION",
            "Active background jobs, scheduled routines, checkpoints, and execution status",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))

        self._agents_p = HoloPanel("REGISTERED AGENT PROFILES", "agents/")
        self._agents_box = QVBoxLayout()
        self._agents_p.body.addLayout(self._agents_box)
        self.body.addWidget(self._agents_p)

        self._tasks_p = HoloPanel("BACKGROUND TASKS", "LIVE")
        self._tasks_box = QVBoxLayout()
        self._tasks_p.body.addLayout(self._tasks_box)
        self.body.addWidget(self._tasks_p)

        self._routines_p = HoloPanel("SCHEDULED ROUTINES", "AUTOMATION")
        self._routines_box = QVBoxLayout()
        self._routines_p.body.addLayout(self._routines_box)
        self.body.addWidget(self._routines_p)
        self._agents_note = _lbl("", 11, C.TEXT_MED)
        self.body.addWidget(self._agents_note)
        self.body.addStretch()

    def _approve_task(self, task_id: str) -> None:
        try:
            from core.orin_control_plane import approve_task
            res = approve_task(task_id) or {}
            self._agents_note.setText(
                f"Approve {task_id}: {res.get('status') or res.get('ok') or res} · {str(res.get('reason') or '')[:100]}"
            )
        except Exception as exc:
            self._agents_note.setText(f"Approve failed: {type(exc).__name__}: {exc}")
        self.refresh()

    def refresh(self) -> None:
        for box in (self._agents_box, self._tasks_box, self._routines_box):
            while box.count():
                it = box.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()

        adir = BASE_DIR / "agents"
        try:
            from core.orin_control_plane import SPECIALIST_AGENTS
            for ag in SPECIALIST_AGENTS:
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                hl.setContentsMargins(10, 8, 10, 8)
                hl.addWidget(_lbl(ag.name, 11, C.WHITE, bold=True), 2)
                hl.addWidget(_badge(f"LVL {ag.max_autonomy_level}", "PRI"), 0)
                hl.addWidget(_lbl(f"{ag.role} · [{ag.access}]", 10, C.TEXT_MED), 4)
                self._agents_box.addWidget(card)
        except Exception:
            pass
        if adir.exists():
            for md in sorted(adir.glob("*.md")):
                first_line = ""
                try:
                    lines = [ln.strip() for ln in md.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
                    first_line = " · ".join(lines[:2])[:140]
                except Exception:
                    pass
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                hl.setContentsMargins(10, 8, 10, 8)
                hl.addWidget(_lbl(md.stem.upper(), 11, C.WHITE, bold=True), 1)
                hl.addWidget(_badge("AVAILABLE", "GREEN"), 0)
                hl.addWidget(_lbl(first_line or md.name, 10, C.TEXT_DIM), 3)
                self._agents_box.addWidget(card)

        tasks = []
        if callable(getattr(self._win, "get_tasks", None)):
            try:
                tasks = self._win.get_tasks() or []
            except Exception:
                tasks = []
        if not tasks:
            try:
                from core.orin_control_plane import list_recent_tasks
                tasks = list_recent_tasks(limit=24) or []
            except Exception as exc:
                self._tasks_box.addWidget(_lbl(f"Tasks unavailable: {type(exc).__name__}: {exc}", 11, C.AMB))
                tasks = []
        if not tasks:
            self._tasks_box.addWidget(_lbl("IDLE — No active or recent background tasks.", 11, C.TEXT_DIM))
        else:
            for t in tasks[:20]:
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                title = str(t.get("title") or t.get("id") or "Task")
                hl.addWidget(_lbl(title, 11, C.WHITE, bold=True), 2)
                st = str(t.get("status") or t.get("state") or "unknown").upper()
                hl.addWidget(_badge(st, "GREEN" if "DONE" in st or "COMPLETE" in st else ("AMB" if "APPROVAL" in st else "PRI")), 0)
                agent = str(t.get("agent_id") or t.get("progress") or "")
                hl.addWidget(_lbl(agent, 10, C.TEXT_DIM), 2)
                tid = str(t.get("id") or "")
                if tid and "APPROVAL" in st:
                    hl.addWidget(
                        _btn("APPROVE", lambda _=False, i=tid: self._approve_task(i), primary=True),
                        0,
                    )
                self._tasks_box.addWidget(card)

        routines = []
        if callable(getattr(self._win, "get_routines", None)):
            try:
                routines = self._win.get_routines() or []
            except Exception:
                routines = []
        if not routines:
            try:
                from core.ayat_store import list_automations
                routines = list_automations() or []
            except Exception as exc:
                self._routines_box.addWidget(_lbl(f"Routines unavailable: {type(exc).__name__}: {exc}", 11, C.AMB))
                routines = []
        if not routines:
            self._routines_box.addWidget(_lbl("No routines loaded.", 11, C.TEXT_DIM))
        else:
            for r in routines:
                card = QFrame()
                card.setStyleSheet(_card_style())
                hl = QHBoxLayout(card)
                hl.addWidget(_lbl(str(r.get("name", "Routine")), 11, C.WHITE, bold=True), 2)
                en = bool(r.get("enabled", True))
                hl.addWidget(_badge("ENABLED" if en else "DISABLED", "GREEN" if en else "TEXT_DIM"), 0)
                hl.addWidget(_lbl(str(r.get("schedule", r.get("when", r.get("trigger_type", "")))), 10, C.TEXT_DIM), 2)
                self._routines_box.addWidget(card)


# ── 7. MEMORY ─────────────────────────────────────────────────────────────────
class MemoryPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "MEMORY & KNOWLEDGE LEDGER",
            "Inspect, search, add, and manage persistent facts stored in memory/long_term.json",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("MEMORY OVERLAY", win._open_memory_panel))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))

        bar = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search saved memories…")
        self._search.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        self._search.textChanged.connect(self.refresh)
        bar.addWidget(self._search, 1)
        self._add_inp = QLineEdit()
        self._add_inp.setPlaceholderText("Add a new fact to remember…")
        self._add_inp.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        bar.addWidget(self._add_inp, 1)
        bar.addWidget(_btn("SAVE FACT", self._add_fact, primary=True))
        self.body.addLayout(bar)

        self._graph_p = HoloPanel("KNOWLEDGE GRAPH", "domains · relationships — honest empty")
        self._graph_box = QVBoxLayout()
        self._graph_p.body.addLayout(self._graph_box)
        self.body.addWidget(self._graph_p)

        self._mem_p = HoloPanel("STORED MEMORY", "LOCAL")
        self._mem_box = QVBoxLayout()
        self._mem_p.body.addLayout(self._mem_box)
        self.body.addWidget(self._mem_p)
        self.body.addStretch()

    def _add_fact(self):
        txt = self._add_inp.text().strip()
        if not txt:
            return
        try:
            from memory.memory_manager import load_memory, save_memory
            mem = load_memory()
            notes = mem.setdefault("notes", [])
            if isinstance(notes, list):
                notes.append({"text": txt, "date": datetime.date.today().isoformat()})
            save_memory(mem)
            self._add_inp.clear()
        except Exception:
            pass
        self.refresh()

    def refresh(self) -> None:
        while self._mem_box.count():
            it = self._mem_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        while self._graph_box.count():
            it = self._graph_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        q = self._search.text().strip().lower()
        try:
            from memory.memory_manager import load_memory
            mem = load_memory()
        except Exception as e:
            self._mem_box.addWidget(_lbl(f"UNAVAILABLE: {e}", 11, C.RED))
            return

        domains = [k for k, v in mem.items() if v]
        self._graph_box.addWidget(DataRow("AYAT → Tarik", "companion"))
        if not domains:
            self._graph_box.addWidget(_lbl("No knowledge domains populated yet.", 11, C.TEXT_DIM))
        for d in domains:
            self._graph_box.addWidget(DataRow("AYAT → domain", str(d)))
        rel = mem.get("relationships") or {}
        if isinstance(rel, dict):
            for name, detail in list(rel.items())[:10]:
                self._graph_box.addWidget(
                    DataRow(f"Tarik → {name}", str(detail)[:70] if not isinstance(detail, (dict, list)) else json.dumps(detail)[:70])
                )
        try:
            from core.memory_facade import retrieve
            hits = retrieve(q, limit=8) or []
            if hits:
                self._graph_box.addWidget(_lbl("Retrieve hits", 10, C.PRI, bold=True))
                for h in hits[:8]:
                    self._graph_box.addWidget(
                        DataRow(
                            str(h.get("domain") or h.get("category") or "?"),
                            f"{h.get('key') or h.get('title') or ''} · {str(h.get('value') or h.get('text') or '')[:60]}",
                        )
                    )
        except Exception as exc:
            self._graph_box.addWidget(_lbl(f"Retrieve UNAVAILABLE: {exc}", 10, C.AMB))

        shown = 0
        for section, val in mem.items():
            if not val:
                continue
            s_str = json.dumps(val, ensure_ascii=False, indent=2) if isinstance(val, (dict, list)) else str(val)
            if q and q not in section.lower() and q not in s_str.lower():
                continue
            card = QFrame()
            card.setStyleSheet(_card_style())
            card.setMinimumHeight(116)
            vl = QVBoxLayout(card)
            vl.setContentsMargins(12, 10, 12, 10)
            vl.setSpacing(4)
            vl.addWidget(_lbl(section.upper(), 10, C.PRI, bold=True))
            vl.addWidget(_lbl(s_str[:800], 10, C.TEXT_MED, mono=True))
            self._mem_box.addWidget(card)
            shown += 1
        if not shown:
            self._mem_box.addWidget(_lbl("No matching memory entries found.", 11, C.TEXT_DIM))


# ── 8. ISLAMIC KNOWLEDGE ──────────────────────────────────────────────────────
_ISLAMIC_SOURCES = [
    {
        "category": "Quran",
        "title": "Al-Fatihah (The Opening) — 1:1-7",
        "arabic": "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
        "text": "In the name of Allah, the Entirely Merciful, the Especially Merciful. All praise is due to Allah, Lord of the worlds.",
        "source": "The Noble Quran · Surah Al-Fatihah (1:1-7)",
    },
    {
        "category": "Quran",
        "title": "Ayat al-Kursi — Al-Baqarah 2:255",
        "arabic": "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ",
        "text": "Allah — there is no deity except Him, the Ever-Living, the Sustainer of all existence. Neither drowsiness overtakes Him nor sleep.",
        "source": "The Noble Quran · Surah Al-Baqarah (2:255)",
    },
    {
        "category": "Hadith",
        "title": "Actions are judged by intentions",
        "arabic": "إِنَّمَا الأَعْمَالُ بِالنِّيَّاتِ",
        "text": "The reward of deeds depends upon the intentions, and every person will get the reward according to what they intended.",
        "source": "Sahih al-Bukhari, Book 1, Hadith 1 · Sahih Muslim 1907",
    },
    {
        "category": "Hadith",
        "title": "The best among you",
        "arabic": "خَيْرُكُمْ مَنْ تَعَلَّمَ الْقُرْآنَ وَعَلَّمَهُ",
        "text": "The best among you are those who learn the Quran and teach it.",
        "source": "Sahih al-Bukhari, Book 66, Hadith 5027",
    },
    {
        "category": "Seerah",
        "title": "The First Revelation at Cave Hira",
        "arabic": "اقْرَأْ بِاسْمِ رَبِّكَ الَّذِي خَلَقَ",
        "text": "Prophet Muhammad (peace be upon him) received the first verses of Surah Al-Alaq (96:1-5) through Angel Jibril in Ramadan at Jabal al-Nour, Makkah.",
        "source": "Sahih al-Bukhari 3 · Ibn Hisham, Al-Sirah al-Nabawiyyah",
    },
    {
        "category": "Tafsir",
        "title": "Tafsir of Surah Al-Asr (103:1-3)",
        "arabic": "وَالْعَصْرِ إِنَّ الْإِنسَانَ لَفِي خُسْرٍ",
        "text": "Imam al-Shafi'i noted that if people reflected on Surah Al-Asr alone, it would suffice them: success requires faith, righteous deeds, truth, and patience.",
        "source": "Tafsir Ibn Kathir · Surah Al-Asr (103:1-3)",
    },
    {
        "category": "Duas",
        "title": "Dua for Beneficial Knowledge",
        "arabic": "رَبِّ زِدْنِي عِلْمًا",
        "text": "My Lord, increase me in knowledge. (O Allah, I ask You for beneficial knowledge, goodly provision, and acceptable deeds.)",
        "source": "Quran 20:114 · Sunan Ibn Majah 925",
    },
    {
        "category": "Adhkar",
        "title": "Morning & Evening Remembrance",
        "arabic": "حَسْبِيَ اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ",
        "text": "Allah is sufficient for me; there is no deity except Him. Upon Him I rely, and He is the Lord of the Mighty Throne. (Recite 7 times morning & evening.)",
        "source": "Hisn al-Muslim (Fortress of the Muslim) · Sunan Abi Dawud 5081",
    },
]


class IslamicKnowledgePage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "ISLAMIC KNOWLEDGE",
            "Quran, Hadith, Seerah, Tafsir, Duas, Adhkar, Salah, Qibla bearing & Hijri calendar — with verified sources",
            parent,
        )
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))

        top = QHBoxLayout()
        qibla_p = HoloPanel("QIBLA, HIJRI CALENDAR & SALAH ESTIMATE", "COMPUTED")
        self._qibla_row = DataRow("QIBLA BEARING (FROM KAABA)", "--")
        self._hijri_row = DataRow("APPROX. HIJRI DATE", "--")
        self._salah_row = DataRow("SALAH SCHEDULE (ESTIMATE)", "--")
        qibla_p.body.addWidget(self._qibla_row)
        qibla_p.body.addWidget(self._hijri_row)
        qibla_p.body.addWidget(self._salah_row)
        qibla_p.body.addWidget(_lbl("Note: AYYAT is an AI companion, not a Mufti. Verify complex fiqh rulings with qualified scholars.", 9, C.TEXT_DIM))
        top.addWidget(qibla_p, 1)
        self.body.addLayout(top)

        fbar = QHBoxLayout()
        self._cat_cb = QComboBox()
        self._cat_cb.addItems(["All Categories", "Quran", "Hadith", "Seerah", "Tafsir", "Duas", "Adhkar"])
        self._cat_cb.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px;")
        self._cat_cb.currentTextChanged.connect(self.refresh)
        fbar.addWidget(self._cat_cb)
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search Quran, Hadith, Seerah, Duas, or source reference…")
        self._search.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;")
        self._search.textChanged.connect(self.refresh)
        fbar.addWidget(self._search, 1)
        self.body.addLayout(fbar)

        self._res_box = QVBoxLayout()
        self._res_box.setSpacing(8)
        self.body.addLayout(self._res_box)
        self.body.addStretch()

    @staticmethod
    def _qibla_bearing(lat_deg: float, lon_deg: float) -> float:
        kaaba_lat = math.radians(21.4225)
        kaaba_lon = math.radians(39.8262)
        lat = math.radians(lat_deg)
        dlon = kaaba_lon - math.radians(lon_deg)
        y = math.sin(dlon) * math.cos(kaaba_lat)
        x = math.cos(lat) * math.sin(kaaba_lat) - math.sin(lat) * math.cos(kaaba_lat) * math.cos(dlon)
        return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0

    @staticmethod
    def _approx_hijri(d: datetime.date) -> str:
        # Civil/tabular Islamic calendar approximation
        jd = d.toordinal() + 1721425
        l = jd - 1948440 + 10632
        n = (l - 1) // 10631
        l = l - 10631 * n + 354
        j = ((10985 - l) // 5316) * ((50 * l) // 17719) + (l // 5670) * ((43 * l) // 15238)
        l = l - ((30 - j) // 15) * ((17719 * j) // 50) - (j // 16) * ((15238 * j) // 43) + 29
        month = (24 * l) // 709
        day = l - (709 * month) // 24
        year = 30 * n + j - 30
        months = ["Muharram", "Safar", "Rabi al-Awwal", "Rabi al-Thani", "Jumada al-Ula",
                  "Jumada al-Akhirah", "Rajab", "Sha'ban", "Ramadan", "Shawwal", "Dhu al-Qi'dah", "Dhu al-Hijjah"]
        mname = months[max(0, min(11, month - 1))]
        return f"{day} {mname} {year} AH"

    def refresh(self) -> None:
        from core.islamic_knowledge import (
            VERIFIED_ENTRIES, approx_hijri_date, approx_prayer_times, qibla_bearing,
        )
        self._hijri_row.set_value(approx_hijri_date(), "PRI")
        lat, lon, city = 28.6139, 77.2090, "Default (New Delhi)"
        try:
            from core.region import get_location
            loc = get_location() or {}
            if loc.get("lat") is not None and loc.get("lon") is not None:
                lat, lon = float(loc["lat"]), float(loc["lon"])
                city = str(loc.get("city") or "Local")
        except Exception:
            pass
        b = qibla_bearing(lat, lon)
        self._qibla_row.set_value(f"{b:.1f}° from North ({city})", "GREEN")
        pt = approx_prayer_times(lat, lon)
        self._salah_row.set_value(" · ".join(f"{k} {v}" for k, v in pt.items() if k != "Sunrise"), "PRI")

        while self._res_box.count():
            it = self._res_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        cat = self._cat_cb.currentText()
        q = self._search.text().strip().lower()
        for item in VERIFIED_ENTRIES:
            if cat != "All Categories" and item["category"] != cat:
                continue
            blob = f"{item['title']} {item['translation']} {item['source']} {item['grade']}".lower()
            if q and q not in blob:
                continue
            card = QFrame()
            card.setStyleSheet(_card_style())
            card.setMinimumHeight(124)
            vl = QVBoxLayout(card)
            vl.setContentsMargins(12, 10, 12, 10)
            vl.setSpacing(4)
            top = QHBoxLayout()
            top.addWidget(_lbl(item["title"], 12, C.WHITE, bold=True), 1)
            top.addWidget(_badge(item["category"].upper(), "PRI"), 0)
            vl.addLayout(top)
            vl.addWidget(_lbl(item["arabic"], 14, C.ACC2))
            vl.addWidget(_lbl(item["translation"], 11, C.TEXT_MED))
            vl.addWidget(_lbl(f"Source: {item['source']}  |  Grade: {item['grade']}", 9, C.GREEN))
            self._res_box.addWidget(card)


# ── 9. RESEARCH ───────────────────────────────────────────────────────────────
class ResearchPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "RESEARCH & SAVED REPORTS",
            "Inspect saved reports in reports/ and open documents for reading",
            parent,
        )
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._list_p = HoloPanel("SAVED REPORTS", "reports/")
        self._list_box = QVBoxLayout()
        self._list_p.body.addLayout(self._list_box)
        self.body.addWidget(self._list_p)

        self._reader = QTextEdit()
        self._reader.setReadOnly(True)
        self._reader.setMinimumHeight(220)
        self._reader.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:8px;")
        self.body.addWidget(self._reader, 1)

    def refresh(self) -> None:
        while self._list_box.count():
            it = self._list_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        rdir = BASE_DIR / "reports"
        files = sorted(rdir.glob("*.md"), reverse=True) if rdir.exists() else []
        if not files:
            self._list_box.addWidget(_lbl("No saved research reports in reports/ yet.", 11, C.TEXT_DIM))
            return
        for f in files[:20]:
            row = QHBoxLayout()
            row.addWidget(_lbl(f.name, 11, C.WHITE), 1)
            row.addWidget(_btn("OPEN", lambda _=False, p=f: self._reader.setPlainText(p.read_text(encoding="utf-8", errors="replace"))))
            self._list_box.addLayout(row)


# ── 10. SYSTEM MONITOR (LIVE REAL TELEMETRY) ──────────────────────────────────
class SystemMonitorPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "LIVE SYSTEM MONITOR",
            "Real-time CPU, RAM, GPU, Disk, Network, Display, Process, and Audio telemetry (UNAVAILABLE if sensor absent)",
            parent,
        )
        self._hdr_right.addWidget(_btn("EXPORT SNAPSHOT (JSON)", self._export_json, primary=True))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh))

        tabs = QTabWidget()
        tabs.setStyleSheet(
            f"QTabWidget::pane {{ border: 1px solid {C.BORDER}; background: {C.PANEL}; }}"
            f"QTabBar::tab {{ background: {C.PANEL2}; color: {C.TEXT_DIM}; padding: 6px 12px; border: 1px solid {C.BORDER}; }}"
            f"QTabBar::tab:selected {{ color: {C.PRI}; border-bottom: 2px solid {C.PRI}; }}"
        )
        self._tabs = tabs
        self.body.addWidget(tabs, 1)

        # Overview / CPU / RAM / GPU / Disk / Net
        ov = QWidget()
        ov_lay = QVBoxLayout(ov)
        self._cpu_row = DataRow("CPU USAGE & CORES", "--")
        self._freq_row = DataRow("CPU FREQUENCY", "--")
        self._temp_row = DataRow("CPU TEMPERATURE", "--")
        self._ram_row = DataRow("RAM USED / TOTAL", "--")
        self._gpu_row = DataRow("GPU USAGE & VRAM", "--")
        self._disk_row = DataRow("SYSTEM DISK", "--")
        self._net_row = DataRow("NETWORK RATE", "--")
        for r in (self._cpu_row, self._freq_row, self._temp_row, self._ram_row, self._gpu_row, self._disk_row, self._net_row):
            ov_lay.addWidget(r)
        self._net_spark = Sparkline(samples=80, floor=0.25)
        ov_lay.addWidget(self._net_spark)
        ov_lay.addStretch()
        tabs.addTab(ov, "CPU / RAM / GPU / DISK / NET")

        # Processes tab
        pr = QWidget()
        pr_lay = QVBoxLayout(pr)
        self._proc_filter = QLineEdit()
        self._proc_filter.setPlaceholderText("Filter running processes…")
        self._proc_filter.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px;")
        self._proc_filter.textChanged.connect(self._refresh_procs)
        pr_lay.addWidget(self._proc_filter)
        self._proc_text = QTextEdit()
        self._proc_text.setReadOnly(True)
        self._proc_text.setFont(px_font(10, mono=True))
        self._proc_text.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER};")
        pr_lay.addWidget(self._proc_text, 1)
        tabs.addTab(pr, "PROCESSES")

        # Displays tab
        dp = QWidget()
        self._disp_lay = QVBoxLayout(dp)
        tabs.addTab(dp, "DISPLAYS")

        # Audio tab
        au = QWidget()
        self._audio_lay = QVBoxLayout(au)
        tabs.addTab(au, "AUDIO DEVICES")

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def on_show(self) -> None:
        self._timer.start(1500)
        self.refresh()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def _export_json(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Telemetry Snapshot", "ayat_telemetry.json", "JSON (*.json)")
        if not path:
            return
        snap = _metrics.snapshot()
        snap["timestamp"] = datetime.datetime.now().isoformat()
        snap["processes"] = len(psutil.pids())
        Path(path).write_text(json.dumps(snap, indent=2), encoding="utf-8")

    def _tick(self):
        if self.isVisible():
            self.refresh()

    def _refresh_procs(self):
        q = self._proc_filter.text().strip().lower()
        rows = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
            try:
                info = p.info
                name = info.get("name") or ""
                if q and q not in name.lower():
                    continue
                mem_mb = (info.get("memory_info").rss / (1024 * 1024)) if info.get("memory_info") else 0.0
                rows.append((mem_mb, info.get("pid"), name, info.get("cpu_percent") or 0.0))
            except Exception:
                continue
        rows.sort(reverse=True)
        lines = [f"{'PID':>7}  {'RAM(MB)':>9}  {'CPU%':>6}  NAME"]
        for mem_mb, pid, name, cpu in rows[:60]:
            lines.append(f"{pid:>7}  {mem_mb:>9.1f}  {cpu:>6.1f}  {name}")
        self._proc_text.setPlainText("\n".join(lines))

    def refresh(self) -> None:
        snap = _metrics.snapshot()
        cpu = snap["cpu"]
        mem = psutil.virtual_memory()
        freq = psutil.cpu_freq()
        self._cpu_row.set_value(f"{cpu:.1f}% ({psutil.cpu_count(logical=True)} logical cores)", "PRI")
        self._freq_row.set_value(f"{freq.current:.0f} MHz" if freq else "UNAVAILABLE")
        self._temp_row.set_value(f"{snap['tmp']:.1f} °C" if snap["tmp"] >= 0 else "UNAVAILABLE")
        self._ram_row.set_value(f"{mem.used / (1024**3):.2f} GB / {mem.total / (1024**3):.2f} GB ({mem.percent:.1f}%)", "GREEN")
        self._gpu_row.set_value(f"{snap['gpu']:.1f}%" if snap["gpu"] >= 0 else "UNAVAILABLE")
        try:
            root = os.environ.get("SystemDrive", "C:") + "\\" if _OS == "Windows" else "/"
            du = psutil.disk_usage(root)
            self._disk_row.set_value(f"{du.used / (1024**3):.1f} / {du.total / (1024**3):.1f} GB ({du.percent:.1f}%)")
        except Exception:
            self._disk_row.set_value("UNAVAILABLE")
        net = snap["net"]
        self._net_spark.push(net)
        self._net_row.set_value(f"{net * 1024:.0f} KB/s" if net < 1.0 else f"{net:.2f} MB/s")
        self._refresh_procs()

        while self._disp_lay.count():
            it = self._disp_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for i, scr in enumerate(QGuiApplication.screens(), 1):
            g = scr.geometry()
            self._disp_lay.addWidget(_lbl(
                f"Display {i}: {scr.name()} — {g.width()}x{g.height()} @ {scr.refreshRate():.0f} Hz (Scale {scr.devicePixelRatio():.2f}x)",
                11, C.WHITE,
            ))
        self._disp_lay.addStretch()

        while self._audio_lay.count():
            it = self._audio_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        try:
            import sounddevice as sd
            in_def = sd.query_devices(kind="input")["name"]
            out_def = sd.query_devices(kind="output")["name"]
            self._audio_lay.addWidget(_lbl(f"Default Input (Mic): {in_def}", 11, C.GREEN, bold=True))
            self._audio_lay.addWidget(_lbl(f"Default Output (Speaker): {out_def}", 11, C.PRI, bold=True))
            for idx, d in enumerate(sd.query_devices()):
                if d.get("max_input_channels", 0) > 0 or d.get("max_output_channels", 0) > 0:
                    kind = "IN/OUT" if (d["max_input_channels"] > 0 and d["max_output_channels"] > 0) else ("MIC" if d["max_input_channels"] > 0 else "SPK")
                    self._audio_lay.addWidget(_lbl(f"[{idx}] {kind} — {d['name']}", 10, C.TEXT_MED))
        except Exception as e:
            self._audio_lay.addWidget(_lbl(f"Audio device list UNAVAILABLE: {e}", 11, C.AMB))
        self._audio_lay.addStretch()


# ── 11. DESKTOP & WINDOW MANAGER ──────────────────────────────────────────────
class DesktopManagerPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "AYAT DESKTOP, WINDOW & DISPLAY MANAGER",
            "Manage native Windows applications and AYAT internal views: minimize, maximize, restore, snap, focus, close",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH WINDOWS", self.refresh, primary=True))

        self._ayat_p = HoloPanel("AYAT INTERNAL WINDOWS", "OS LAYER")
        ay_row = QHBoxLayout()
        ay_row.addWidget(_btn("NORMAL WINDOW", self._win.showNormal))
        ay_row.addWidget(_btn("MAXIMIZE", self._win.showMaximized))
        ay_row.addWidget(_btn("FULLSCREEN TOGGLE", lambda: self._win.showNormal() if self._win.isFullScreen() else self._win.showFullScreen()))
        ay_row.addWidget(_btn("MINIMIZE", self._win.showMinimized))
        self._ayat_p.body.addLayout(ay_row)
        self.body.addWidget(self._ayat_p)

        self._win_p = HoloPanel("NATIVE RUNNING APPLICATIONS", "WINDOW CONTROL")
        self._win_box = QVBoxLayout()
        self._win_p.body.addLayout(self._win_box)
        self.body.addWidget(self._win_p)
        self.body.addStretch()

    def _act(self, app_name: str, action: str):
        try:
            from actions.window_control import window_control
            window_control({"action": action, "app": app_name})
        except Exception:
            pass
        QTimer.singleShot(250, self.refresh)

    def refresh(self) -> None:
        while self._win_box.count():
            it = self._win_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if _OS != "Windows":
            self._win_box.addWidget(
                _lbl(
                    f"Native app window list is Windows-specific (host={_OS}). "
                    "Use AYAT INTERNAL WINDOWS above for this shell; WebView2 embed is EXE-3 on Windows only.",
                    11,
                    C.TEXT_DIM,
                )
            )
            return
        try:
            from actions.window_control import list_open_apps
            apps = list_open_apps() or []
        except Exception as e:
            self._win_box.addWidget(_lbl(f"UNAVAILABLE: {e}", 11, C.AMB))
            return
        if not apps:
            self._win_box.addWidget(_lbl("No external application windows detected.", 11, C.TEXT_DIM))
            return
        for app in apps[:20]:
            name = app.get("name") or app.get("title") or str(app)
            card = QFrame()
            card.setStyleSheet(_card_style())
            hl = QHBoxLayout(card)
            hl.addWidget(_lbl(name, 11, C.WHITE, bold=True), 2)
            for label, act in (("FOCUS", "focus"), ("MIN", "minimize"), ("MAX", "maximize"), ("LEFT", "snap_left"), ("RIGHT", "snap_right"), ("CLOSE", "close")):
                hl.addWidget(_btn(label, lambda _=False, n=name, a=act: self._act(n, a), height=26))
            self._win_box.addWidget(card)


# ── 12. SELF-HEALING, SECURITY & SETTINGS ─────────────────────────────────────
class SelfHealingPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "SELF-HEALING & DIAGNOSTICS",
            "Run live code/module health checks, inspect detected issues, and verify subsystems",
            parent,
        )
        self._hdr_right.addWidget(_btn("RUN HEALTH CHECK", self.refresh, primary=True))
        self._panel = HoloPanel("SUBSYSTEM DIAGNOSTICS", "LIVE")
        self._box = QVBoxLayout()
        self._panel.body.addLayout(self._box)
        self.body.addWidget(self._panel)
        self.body.addStretch()

    def refresh(self) -> None:
        while self._box.count():
            it = self._box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        checks = [
            ("PyQt6 GUI Engine", "PyQt6.QtWidgets"),
            ("Google GenAI SDK", "google.genai"),
            ("Audio Engine (sounddevice)", "sounddevice"),
            ("System Telemetry (psutil)", "psutil"),
            ("Browser Automation (playwright)", "playwright"),
            ("OpenCV Vision", "cv2"),
            ("FastAPI Dashboard", "fastapi"),
            ("Edge neural TTS", "edge_tts"),
            ("Faster-Whisper STT", "faster_whisper"),
        ]
        for label, mod in checks:
            card = QFrame()
            card.setStyleSheet(_card_style())
            hl = QHBoxLayout(card)
            hl.addWidget(_lbl(label, 11, C.WHITE), 2)
            try:
                __import__(mod)
                hl.addWidget(_badge("HEALTHY", "GREEN"))
            except Exception as e:
                hl.addWidget(_badge("UNAVAILABLE", "RED"))
                hl.addWidget(_lbl(str(e), 9, C.TEXT_DIM), 2)
            self._box.addWidget(card)

        # Honest subsystem probes (not import-only)
        probes: list[tuple[str, str, str]] = []
        try:
            from core.desktop_browser import webview2_status
            st = webview2_status() or {}
            probes.append((
                "WebView2 / built-in browser",
                "HEALTHY" if st.get("ok") else "UNAVAILABLE",
                str(st.get("status") or st.get("note") or st.get("reason") or ""),
            ))
        except Exception as e:
            probes.append(("WebView2 / built-in browser", "UNAVAILABLE", str(e)))
        try:
            from core.voice_pipeline import voice_diagnostics
            d = voice_diagnostics() or {}
            ok = bool(d.get("ok", True))
            detail = str(d.get("preferred") or d.get("tts") or d.get("status") or list(d.keys())[:4])[:120]
            probes.append(("Voice pipeline diagnostics", "HEALTHY" if ok else "DEGRADED", detail))
        except Exception as e:
            probes.append(("Voice pipeline diagnostics", "UNAVAILABLE", str(e)))
        try:
            from core.plugin_catalog import list_plugin_catalog
            cat = list_plugin_catalog() or {}
            plugs = cat.get("plugins") or []
            probes.append(
                (
                    "Plugin catalog",
                    "HEALTHY",
                    f"{cat.get('valid_count', len(plugs))} valid · {cat.get('enabled_count', 0)} enabled",
                )
            )
        except Exception as e:
            probes.append(("Plugin catalog", "UNAVAILABLE", str(e)))
        for label, status, detail in probes:
            card = QFrame()
            card.setStyleSheet(_card_style())
            hl = QHBoxLayout(card)
            hl.addWidget(_lbl(label, 11, C.WHITE), 2)
            hl.addWidget(_badge(status, "GREEN" if status == "HEALTHY" else ("AMB" if status == "DEGRADED" else "RED")))
            if detail:
                hl.addWidget(_lbl(detail[:100], 9, C.TEXT_DIM), 2)
            self._box.addWidget(card)


class SecurityPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "SECURITY & PERMISSIONS",
            "Secrets status, unlock PIN, microphone/camera state, and access registry",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("SET UNLOCK PIN", win._set_unlock_pin, primary=True))
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh))
        self._p = HoloPanel("SECURITY STATUS", "LIVE")
        self._rows: dict[str, DataRow] = {}
        for k in ("API KEY STORE", "UNLOCK PIN", "MICROPHONE", "CAMERA STREAM", "DASHBOARD HTTPS"):
            r = DataRow(k, "--")
            self._rows[k] = r
            self._p.body.addWidget(r)
        self.body.addWidget(self._p)
        self.body.addStretch()

    def refresh(self) -> None:
        try:
            from memory.config_manager import is_configured, load_api_keys
            cfg = load_api_keys()
            has_key = is_configured()
            self._rows["API KEY STORE"].set_value("PRESENT (config/api_keys.json, git-ignored)" if has_key else "NOT SET", "GREEN" if has_key else "AMB")
            self._rows["UNLOCK PIN"].set_value("CONFIGURED (PBKDF2)" if cfg.get("lock_pin") else "NOT SET")
            self._rows["DASHBOARD HTTPS"].set_value("ENABLED" if cfg.get("dashboard_https") else "HTTP LOCAL")
        except Exception:
            pass
        self._rows["MICROPHONE"].set_value("MUTED" if getattr(self._win, "_muted", False) else "ACTIVE", "AMB" if getattr(self._win, "_muted", False) else "GREEN")
        self._rows["CAMERA STREAM"].set_value("ACTIVE" if getattr(self._win, "_cam_streaming", False) else "IDLE")


class CommandCenterPage(_BasePage):
    """Desktop dual-surface mirror of web Command Center — live ORIN/brain/MCP panels."""

    def __init__(self, win, parent=None):
        super().__init__(
            "COMMAND CENTER",
            "Live agents, approvals, models, MCP — not a decorative animation",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        companion = HoloPanel("AYAT HUMANOID COMPANION", "portrait-first · SupportOrb support-only")
        row = QHBoxLayout()
        self._portrait = None
        self._orb = None
        try:
            from gui.companion_portrait import CompanionPortraitWidget

            self._portrait = CompanionPortraitWidget(260, 320)
            row.addWidget(self._portrait)
        except Exception as exc:
            row.addWidget(_lbl(f"Portrait unavailable: {type(exc).__name__}", 11, C.AMB))
        side = QVBoxLayout()
        try:
            from gui.support_orb import SupportOrbWidget

            self._orb = SupportOrbWidget(72)
            side.addWidget(self._orb, 0, Qt.AlignmentFlag.AlignLeft)
        except Exception:
            pass
        side.addWidget(
            _lbl(
                "Humanoid companion is the hero (hijab, blink, lip-sync, gestures). "
                "SupportOrb is voice chrome only — never full-bleed particles. "
                "Optional VRM: place ayat.vrm under dashboard/static/os/avatars/.",
                11,
                C.TEXT_MED,
            )
        )
        grow = QHBoxLayout()
        grow.addWidget(_btn("SALAAM", lambda: self._set_companion_gesture("salaam")))
        grow.addWidget(_btn("NAMASTE", lambda: self._set_companion_gesture("namaste")))
        grow.addWidget(_btn("IDLE HANDS", lambda: self._set_companion_gesture("idle")))
        grow.addWidget(_btn("HIJAB TOGGLE", self._toggle_hijab))
        side.addLayout(grow)
        side.addStretch(1)
        row.addLayout(side, 1)
        companion.body.addLayout(row)
        self.body.addWidget(companion)
        self._companion_hijab = True
        self._brain = HoloPanel("MODELS & PROVIDERS", "brain")
        self._brain_box = QVBoxLayout()
        self._brain.body.addLayout(self._brain_box)
        self.body.addWidget(self._brain)
        self._agents = HoloPanel("AGENTS ON DUTY", "ORIN")
        self._agents_box = QVBoxLayout()
        self._agents.body.addLayout(self._agents_box)
        self.body.addWidget(self._agents)
        self._tasks = HoloPanel("WORKFLOWS & APPROVALS", "tasks")
        self._tasks_box = QVBoxLayout()
        self._tasks.body.addLayout(self._tasks_box)
        self.body.addWidget(self._tasks)
        self._mcp = HoloPanel("MCP STATUS", "honest")
        self._mcp_box = QVBoxLayout()
        self._mcp.body.addLayout(self._mcp_box)
        self.body.addWidget(self._mcp)
        self._memory = HoloPanel("MEMORY SNAPSHOT", "long_term count")
        self._memory_box = QVBoxLayout()
        self._memory.body.addLayout(self._memory_box)
        self.body.addWidget(self._memory)
        self._alerts = HoloPanel("ALERTS / NOTIFICATIONS", "ayat_store")
        self._alerts_box = QVBoxLayout()
        self._alerts.body.addLayout(self._alerts_box)
        self.body.addWidget(self._alerts)
        self._conv = HoloPanel("RECENT CONVERSATIONS", "ayat_store")
        self._conv_box = QVBoxLayout()
        self._conv.body.addLayout(self._conv_box)
        self.body.addWidget(self._conv)
        self._cc_note = _lbl("", 11, C.TEXT_MED)
        self.body.addWidget(self._cc_note)
        self.body.addStretch()

    def _clear(self, box: QVBoxLayout) -> None:
        while box.count():
            it = box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    def _set_companion_gesture(self, gesture: str) -> None:
        if self._portrait is not None:
            try:
                self._portrait.set_look(gesture=gesture)
            except Exception:
                pass

    def _toggle_hijab(self) -> None:
        self._companion_hijab = not getattr(self, "_companion_hijab", True)
        if self._portrait is not None:
            try:
                self._portrait.set_look(hijab=self._companion_hijab)
            except Exception:
                pass

    def _approve_task(self, task_id: str) -> None:
        try:
            from core.orin_control_plane import approve_task
            res = approve_task(task_id) or {}
            self._cc_note.setText(
                f"Approve {task_id}: {res.get('status') or res.get('ok') or res} · {str(res.get('reason') or '')[:100]}"
            )
        except Exception as exc:
            self._cc_note.setText(f"Approve failed: {type(exc).__name__}: {exc}")
        self.refresh()

    def refresh(self) -> None:
        for box in (self._brain_box, self._agents_box, self._tasks_box, self._mcp_box, self._memory_box, self._alerts_box, self._conv_box):
            self._clear(box)
        st = str(getattr(self._win, "_assistant_state", None) or getattr(self._win, "_state", "idle") or "idle")
        level = 0.35 if st in ("listening", "speaking") else 0.08
        if self._portrait is not None:
            try:
                self._portrait.set_state(st, level)
            except Exception:
                pass
        if self._orb is not None:
            try:
                self._orb.set_state(st, 0.15 if st in ("listening", "speaking") else 0.05)
            except Exception:
                pass
        try:
            from core.brain_orchestrator import get_brain_status
            st_brain = get_brain_status() or {}
            roles = st_brain.get("roles") or []
            if not roles:
                self._brain_box.addWidget(_lbl("No role payload from brain orchestrator.", 11, C.TEXT_DIM))
            for r in roles[:8]:
                row = DataRow(str(r.get("title") or r.get("key") or "ROLE"), str(r.get("state") or "UNKNOWN"))
                self._brain_box.addWidget(row)
        except Exception as exc:
            self._brain_box.addWidget(_lbl(f"Brain unavailable: {type(exc).__name__}", 11, C.AMB))
        try:
            from core.orin_control_plane import agent_presence_board, list_recent_tasks
            for ag in agent_presence_board():
                label = f"{ag.get('status', 'idle').upper()}"
                if ag.get("stale"):
                    label += " (STALE)"
                if ag.get("task_name"):
                    label += f" · {str(ag['task_name'])[:40]}"
                colour = "AMB" if ag.get("status") in ("waiting", "blocked") else (
                    "GREEN" if ag.get("status") == "working" else None
                )
                self._agents_box.addWidget(DataRow(str(ag.get("id")), label, colour))
            tasks = list_recent_tasks(limit=12)
            if not tasks:
                self._tasks_box.addWidget(_lbl("No recent tasks.", 11, C.TEXT_DIM))
            for t in tasks:
                st_t = str(t.get("status") or "").upper()
                colour = "AMB" if "APPROVAL" in st_t else None
                row = QFrame()
                row.setStyleSheet(_card_style())
                hl = QHBoxLayout(row)
                hl.setContentsMargins(8, 4, 8, 4)
                hl.addWidget(_lbl(str(t.get("agent_id") or "?"), 11, C.WHITE, bold=True), 1)
                hl.addWidget(_lbl(f"{t.get('title')} · {t.get('status')}", 10, C.AMB if colour else C.TEXT_MED), 3)
                tid = str(t.get("id") or "")
                if tid and "APPROVAL" in st_t:
                    hl.addWidget(_btn("APPROVE", lambda _=False, i=tid: self._approve_task(i), primary=True), 0)
                self._tasks_box.addWidget(row)
        except Exception as exc:
            self._agents_box.addWidget(_lbl(f"Agents unavailable: {type(exc).__name__}", 11, C.AMB))
        try:
            from core.ayat_store import list_mcp_servers, normalize_mcp_statuses
            from core.mcp import get_mcp_manager

            normalize_mcp_statuses()
            mgr = get_mcp_manager()
            rows = [mgr.live_overlay(s) for s in list_mcp_servers()]
            if not rows:
                self._mcp_box.addWidget(_lbl("No MCP catalogue rows (honest empty).", 11, C.TEXT_DIM))
            for r in rows[:10]:
                self._mcp_box.addWidget(
                    DataRow(str(r.get("id") or r.get("name") or "?"), str(r.get("status") or "REGISTERED"))
                )
        except Exception as exc:
            self._mcp_box.addWidget(_lbl(f"MCP unavailable: {type(exc).__name__}: {exc}"[:180], 11, C.AMB))
        try:
            p = BASE_DIR / "memory" / "long_term.json"
            if p.is_file():
                data = json.loads(p.read_text(encoding="utf-8"))
                n = len(data) if isinstance(data, (list, dict)) else 0
                self._memory_box.addWidget(DataRow("long_term.json entries", str(n)))
            else:
                self._memory_box.addWidget(_lbl("No long_term.json yet (honest empty).", 11, C.TEXT_DIM))
            self._memory_box.addWidget(_lbl("Open Memory page for search/add.", 10, C.TEXT_DIM))
        except Exception as exc:
            self._memory_box.addWidget(_lbl(f"Memory unavailable: {type(exc).__name__}", 11, C.AMB))
        try:
            from core.ayat_store import list_notifications
            notes = list_notifications(limit=8) or []
            if not notes:
                from core.desktop_services import list_events
                notes = list_events(limit=8) or []
            if not notes:
                self._alerts_box.addWidget(_lbl("No alerts yet.", 11, C.TEXT_DIM))
            for n in notes[:8]:
                self._alerts_box.addWidget(
                    DataRow(
                        str(n.get("component") or n.get("topic") or n.get("title") or "ALERT")[:24],
                        str(n.get("message") or n.get("body") or n.get("action") or n.get("status") or "")[:80],
                    )
                )
        except Exception as exc:
            self._alerts_box.addWidget(_lbl(f"Alerts unavailable: {type(exc).__name__}", 11, C.AMB))
        try:
            from core.ayat_store import list_conversations
            convs = list_conversations(limit=8) or []
            if not convs:
                self._conv_box.addWidget(_lbl("No conversations yet — speak or type in the chat panel.", 11, C.TEXT_DIM))
            for c in convs[:8]:
                self._conv_box.addWidget(
                    DataRow(
                        str(c.get("title") or c.get("id") or "Chat")[:36],
                        str(c.get("summary") or c.get("language") or c.get("updated_at") or "")[:80],
                    )
                )
        except Exception as exc:
            self._conv_box.addWidget(_lbl(f"Conversations unavailable: {type(exc).__name__}", 11, C.AMB))


class OrganisationOfficePage(_BasePage):
    """Desktop dual-surface AI Organisation Office — departments, presence, kanban."""

    def __init__(self, win, parent=None):
        super().__init__(
            "AI ORGANISATION OFFICE",
            "Departments · coworkers · kanban · delegation — not a single orb",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._depts = HoloPanel("DEPARTMENTS", "ORIN map")
        self._depts_box = QVBoxLayout()
        self._depts.body.addLayout(self._depts_box)
        self.body.addWidget(self._depts)
        self._board = HoloPanel("PRESENCE BOARD", "agent_presence_board")
        self._board_box = QVBoxLayout()
        self._board.body.addLayout(self._board_box)
        self.body.addWidget(self._board)
        self._kanban = HoloPanel("TASK KANBAN", "queued · working · waiting · done")
        self._kanban_box = QVBoxLayout()
        self._kanban.body.addLayout(self._kanban_box)
        self.body.addWidget(self._kanban)
        self._delegate = HoloPanel("DELEGATE", "POST-equivalent via control plane")
        self._title = QLineEdit()
        self._title.setPlaceholderText("Task title for coworker…")
        self._title.setStyleSheet(
            f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:6px; border-radius:4px;"
        )
        self._agent = QComboBox()
        self._agent.setStyleSheet(f"background:{C.PANEL2}; color:{C.TEXT}; border:1px solid {C.BORDER}; padding:4px;")
        row = QHBoxLayout()
        row.addWidget(self._agent, 1)
        row.addWidget(self._title, 3)
        row.addWidget(_btn("ASSIGN", self._assign, primary=True))
        self._delegate.body.addLayout(row)
        self._assign_out = _lbl("", 11, C.TEXT_MED)
        self._delegate.body.addWidget(self._assign_out)
        self.body.addWidget(self._delegate)
        self._rels = HoloPanel("RELATIONSHIPS", "dept peers · reports-to")
        self._rels_box = QVBoxLayout()
        self._rels.body.addLayout(self._rels_box)
        self.body.addWidget(self._rels)
        self._events = HoloPanel("COLLABORATION / EVENT HISTORY", "tasks + list_events")
        self._events_box = QVBoxLayout()
        self._events.body.addLayout(self._events_box)
        self.body.addWidget(self._events)
        self._profile = HoloPanel("COWORKER PROFILE", "select · tasks · approve")
        self._profile_box = QVBoxLayout()
        self._profile.body.addLayout(self._profile_box)
        self.body.addWidget(self._profile)
        self.body.addStretch()
        self._selected_agent = "ORIN"

    def _clear(self, box: QVBoxLayout) -> None:
        while box.count():
            it = box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    def _select_agent(self, agent_id: str) -> None:
        self._selected_agent = (agent_id or "ORIN").upper()
        self.refresh()

    def _approve_task(self, task_id: str) -> None:
        try:
            from core.orin_control_plane import approve_task
            res = approve_task(task_id) or {}
            self._assign_out.setText(
                f"Approve {task_id}: {res.get('status') or res.get('ok') or res} · {str(res.get('reason') or '')[:100]}"
            )
        except Exception as exc:
            self._assign_out.setText(f"Approve failed: {type(exc).__name__}: {exc}")
        self.refresh()

    def _assign(self) -> None:
        title = self._title.text().strip()
        agent = self._agent.currentText().strip() or "ORIN"
        if not title:
            self._assign_out.setText("Enter a task title first.")
            return
        try:
            from core.orin_control_plane import create_task, dispatch_to_task_engine
            res = create_task(title=title, agent_id=agent, action="plan", approved=False)
            if res.get("status") == "QUEUED":
                try:
                    res.update(dispatch_to_task_engine(res))
                except Exception:
                    pass
            self._assign_out.setText(
                f"Assigned {res.get('id') or '?'} · {res.get('status', 'ok')} · agent {agent}"
            )
            self._title.clear()
            self.refresh()
        except Exception as exc:
            self._assign_out.setText(f"Assign failed: {type(exc).__name__}: {exc}")

    def refresh(self) -> None:
        for box in (self._depts_box, self._board_box, self._kanban_box, self._events_box, self._rels_box, self._profile_box):
            self._clear(box)
        depts = [
            ("Executive", ["ORIN", "KIRA"]),
            ("Operations", ["VESK", "DASH"]),
            ("Research", ["NOVA", "LUMA"]),
            ("Growth / Loop", ["LOOP"]),
        ]
        for name, agents in depts:
            self._depts_box.addWidget(DataRow(name, ", ".join(agents)))
        try:
            from core.orin_control_plane import agent_presence_board, list_recent_tasks
            agents = agent_presence_board()
            self._agent.clear()
            for ag in agents:
                aid = str(ag.get("id") or "")
                if aid:
                    self._agent.addItem(aid)
                label = str(ag.get("status") or "idle").upper()
                if ag.get("task_name"):
                    label += f" · {str(ag['task_name'])[:36]}"
                row = QFrame()
                row.setStyleSheet(_card_style())
                hl = QHBoxLayout(row)
                hl.setContentsMargins(8, 4, 8, 4)
                hl.addWidget(_lbl(aid or "?", 11, C.WHITE, bold=True), 1)
                hl.addWidget(_lbl(label, 10, C.TEXT_MED), 3)
                if aid:
                    hl.addWidget(_btn("PROFILE", lambda _=False, a=aid: self._select_agent(a)), 0)
                self._board_box.addWidget(row)
            if not agents:
                self._board_box.addWidget(_lbl("No agents registered.", 11, C.TEXT_DIM))
            # Relationships derived from department map + live presence
            present = {str(a.get("id") or "").upper(): a for a in agents}
            for dept_name, members in depts:
                for mid in members:
                    peers = [p for p in members if p != mid]
                    boss = "—" if mid == "ORIN" else "ORIN"
                    peer_txt = ", ".join(
                        f"{p}({str(present[p].get('status') or 'idle').upper() if p in present else 'OFFLINE'})"
                        for p in peers
                    ) or "solo"
                    self._rels_box.addWidget(
                        DataRow(f"{mid} · {dept_name}", f"reports→{boss} · peers {peer_txt}")
                    )
            tasks = list_recent_tasks(limit=24)
            selected = getattr(self, "_selected_agent", "ORIN") or "ORIN"
            sel_tasks = [t for t in tasks if str(t.get("agent_id") or "").upper() == selected.upper()]
            sel_presence = present.get(selected.upper()) or {}
            self._profile_box.addWidget(DataRow("Coworker", selected))
            self._profile_box.addWidget(
                DataRow(
                    "Status",
                    str(sel_presence.get("status") or "idle").upper()
                    + (f" · {sel_presence.get('task_name')}" if sel_presence.get("task_name") else ""),
                )
            )
            dept_name = next((d for d, members in depts if selected.upper() in members), "Unassigned")
            self._profile_box.addWidget(DataRow("Department", dept_name))
            if not sel_tasks:
                self._profile_box.addWidget(_lbl("No recent tasks for this coworker.", 10, C.TEXT_DIM))
            for t in sel_tasks[:8]:
                st_t = str(t.get("status") or "").upper()
                row = QFrame()
                row.setStyleSheet(_card_style())
                hl = QHBoxLayout(row)
                hl.setContentsMargins(8, 4, 8, 4)
                hl.addWidget(_lbl(f"{t.get('title')} · {t.get('status')}", 10, C.TEXT_MED), 3)
                tid = str(t.get("id") or "")
                if tid and "APPROVAL" in st_t:
                    hl.addWidget(_btn("APPROVE", lambda _=False, i=tid: self._approve_task(i), primary=True), 0)
                self._profile_box.addWidget(row)
            buckets = {"QUEUED": [], "WORKING": [], "WAITING": [], "DONE": [], "OTHER": []}
            for t in tasks:
                s = str(t.get("status") or "").upper()
                if any(x in s for x in ("DONE", "COMPLETE", "SUCCESS", "OK")):
                    buckets["DONE"].append(t)
                elif any(x in s for x in ("WAIT", "APPROVAL", "BLOCK")):
                    buckets["WAITING"].append(t)
                elif any(x in s for x in ("RUN", "ACTIVE", "PROGRESS")):
                    buckets["WORKING"].append(t)
                elif any(x in s for x in ("PEND", "QUEUED", "CREATED", "IDLE")) or not s:
                    buckets["QUEUED"].append(t)
                else:
                    buckets["OTHER"].append(t)
            for col, items in buckets.items():
                if col == "OTHER" and not items:
                    continue
                self._kanban_box.addWidget(_lbl(f"{col} ({len(items)})", 11, C.PRI, bold=True))
                if not items:
                    self._kanban_box.addWidget(_lbl("Empty", 10, C.TEXT_DIM))
                for t in items[:8]:
                    st_t = str(t.get("status") or "").upper()
                    row = QFrame()
                    row.setStyleSheet(_card_style())
                    hl = QHBoxLayout(row)
                    hl.setContentsMargins(8, 4, 8, 4)
                    hl.addWidget(_lbl(str(t.get("agent_id") or "?"), 11, C.WHITE, bold=True), 1)
                    hl.addWidget(_lbl(f"{t.get('title')} · {t.get('status')}", 10, C.TEXT_MED), 3)
                    tid = str(t.get("id") or "")
                    if tid and "APPROVAL" in st_t:
                        hl.addWidget(_btn("APPROVE", lambda _=False, i=tid: self._approve_task(i), primary=True), 0)
                    self._kanban_box.addWidget(row)
                for t in tasks[:8]:
                    self._events_box.addWidget(
                        DataRow(f"TASK · {t.get('agent_id')}", f"{t.get('title')} · {t.get('status')}")
                    )
        except Exception as exc:
            self._board_box.addWidget(_lbl(f"Office unavailable: {type(exc).__name__}: {exc}"[:160], 11, C.AMB))
        try:
            from core.desktop_services import list_events
            evs = list_events(limit=20) or []
            orgish = [
                e for e in evs
                if any(
                    k in f"{e.get('component','')} {e.get('topic','')} {e.get('message','')} {e.get('action','')}".upper()
                    for k in ("ORIN", "AGENT", "TASK", "OFFICE", "APPROVAL", "VESK", "KIRA", "NOVA", "LUMA", "DASH", "LOOP")
                )
            ] or evs[:10]
            if not orgish and not self._events_box.count():
                self._events_box.addWidget(_lbl("No organisation events yet.", 11, C.TEXT_DIM))
            for e in orgish[:12]:
                self._events_box.addWidget(
                    DataRow(
                        str(e.get("component") or e.get("topic") or "EVT"),
                        str(e.get("message") or e.get("detail") or e.get("action") or e.get("status") or "")[:90],
                    )
                )
        except Exception as exc:
            if not self._events_box.count():
                self._events_box.addWidget(_lbl(f"Events UNAVAILABLE: {exc}", 11, C.AMB))


class PluginsPage(_BasePage):
    """Desktop dual-surface Plugins catalogue — drop-in tools/*, toggle enable."""

    def __init__(self, win, parent=None):
        super().__init__(
            "PLUGINS & EXTENSIONS",
            "Jarvis-style toolbelt — plugins/<name>.py auto-discovered",
            parent,
        )
        self._win = win
        self._hdr_right.addWidget(_btn("REFRESH", self.refresh, primary=True))
        self._sum = HoloPanel("CATALOGUE", "core.plugin_catalog")
        self._sum_lbl = _lbl("Loading…", 11, C.TEXT_MED)
        self._sum.body.addWidget(self._sum_lbl)
        self.body.addWidget(self._sum)
        self._list = HoloPanel("PLUGINS", "enable / disable")
        self._list_box = QVBoxLayout()
        self._list.body.addLayout(self._list_box)
        self.body.addWidget(self._list)
        self.body.addStretch()

    def _clear(self, box: QVBoxLayout) -> None:
        while box.count():
            it = box.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()

    def refresh(self) -> None:
        self._clear(self._list_box)
        try:
            from core.plugin_catalog import list_plugin_catalog, set_plugin_enabled
            data = list_plugin_catalog()
            self._sum_lbl.setText(
                f"{data.get('valid_count', 0)} valid · {data.get('enabled_count', 0)} enabled · "
                f"{data.get('plugins_dir', '')}"
            )
            plugins = data.get("plugins") or []
            if not plugins:
                self._list_box.addWidget(
                    _lbl("No plugins found (underscore helpers like _template.py are skipped).", 11, C.TEXT_DIM)
                )
                return
            for p in plugins:
                row = QHBoxLayout()
                status = "INVALID"
                colour = "AMB"
                if p.get("valid"):
                    status = "ENABLED" if p.get("enabled") else "DISABLED"
                    colour = "GREEN" if p.get("enabled") else None
                row.addWidget(DataRow(str(p.get("name") or p.get("file")), f"{status} · {p.get('description') or p.get('error') or ''}", colour), 1)
                if p.get("valid"):
                    name = str(p.get("name"))
                    enabled = bool(p.get("enabled"))
                    b = _btn("DISABLE" if enabled else "ENABLE", lambda _=False, n=name, e=enabled: self._toggle(n, not e))
                    row.addWidget(b)
                wrap = QWidget()
                wrap.setLayout(row)
                self._list_box.addWidget(wrap)
        except Exception as exc:
            self._sum_lbl.setText(f"Plugins unavailable: {type(exc).__name__}: {exc}")

    def _toggle(self, name: str, enabled: bool) -> None:
        try:
            from core.plugin_catalog import set_plugin_enabled
            set_plugin_enabled(name, enabled)
        except Exception:
            pass
        self.refresh()


class SettingsPage(_BasePage):
    def __init__(self, win, parent=None):
        super().__init__(
            "AYAT SETTINGS & ABOUT",
            f"{APP_VERSION} — {APP_PROTOCOL} · {APP_CREATOR}",
            parent,
        )
        self._win = win
        p = HoloPanel("SYSTEM & APPEARANCE", "PERSISTENT")
        row1 = QHBoxLayout()
        row1.addWidget(_btn("CUSTOMISE ASSISTANT", win._open_customize, primary=True))
        row1.addWidget(_btn("APPEARANCE & THEME", win._open_appearance))
        row1.addWidget(_btn("AUDIO DEVICES", win._open_audio_devices))
        row1.addWidget(_btn("ENGINE & PROVIDERS", win._open_providers))
        p.body.addLayout(row1)
        self.body.addWidget(p)

        about = HoloPanel("ABOUT AYAT", "IDENTITY")
        about.body.addWidget(_lbl("Product: AYAT — Personal AI Companion", 12, C.WHITE, bold=True))
        about.body.addWidget(_lbl("Creator: Tarik Islam", 11, C.PRI, bold=True))
        about.body.addWidget(_lbl("Tagline: Your world, understood.", 11, C.TEXT_MED))
        about.body.addWidget(_lbl("Design Language: Deep Emerald (#103B36) · Champagne Gold (#C5A46D) · Warm Ivory (#F7F2E7) · Charcoal (#171A1E)", 10, C.TEXT_DIM))
        self.body.addWidget(about)
        self.body.addStretch()


class BrowserPage(_BasePage):
    """Desktop built-in browser — WebView2 on Windows; honest fallback otherwise.

    Dual-surface rule: browser UX lives in the desktop application, not only Web OS.
    """

    def __init__(self, win, parent=None):
        super().__init__(
            "BUILT-IN BROWSER",
            "Lightweight WebView2 (Edge) embed — not Electron/CEF; Playwright stays automation-only",
            parent,
        )
        self._win = win
        self._url = QLineEdit("https://example.com")
        self._url.setPlaceholderText("https://…")
        self._url.setStyleSheet(
            f"QLineEdit {{ background: {C.PANEL2}; color: {C.WHITE}; border: 1px solid {C.BORDER}; "
            f"border-radius: 4px; padding: 6px 8px; }}"
        )
        self._url.returnPressed.connect(self._navigate)
        self._status = _lbl("Probing browser engine…", 11, C.TEXT_MED)
        self._engine_row = DataRow("ENGINE", "—")
        self._auto_row = DataRow("PLAYWRIGHT AUTOMATION", "—")

        chrome = QHBoxLayout()
        chrome.addWidget(self._url, 1)
        chrome.addWidget(_btn("GO", self._navigate, primary=True))
        chrome.addWidget(_btn("OPEN EXTERNAL", self._open_external))
        self.body.addLayout(chrome)

        panel = HoloPanel("BROWSER ENGINE", "HONEST STATUS")
        panel.body.addWidget(self._engine_row)
        panel.body.addWidget(self._auto_row)
        panel.body.addWidget(self._status)
        panel.body.addWidget(
            _lbl(
                "EXE-3: try qtwebview2 embed on Windows/macOS. Linux stays external-browser only "
                "(UNSUPPORTED_OS) — never a fake CONNECTED pane.",
                10,
                C.TEXT_DIM,
            )
        )
        self.body.addWidget(panel)

        self._embed_host = QWidget()
        self._embed_host.setMinimumHeight(280)
        self._embed_host.setStyleSheet(f"background:{C.PANEL2}; border:1px solid {C.BORDER};")
        self._embed_lay = QVBoxLayout(self._embed_host)
        self._embed_lay.setContentsMargins(0, 0, 0, 0)
        self._webview = None
        self._embed_placeholder = _lbl("Embed host idle — REFRESH / GO attempts qtwebview2 when available.", 11, C.TEXT_DIM)
        self._embed_lay.addWidget(self._embed_placeholder)
        self.body.addWidget(self._embed_host, 1)
        self._hdr_right.addWidget(_btn("TRY EMBED", self._try_embed))

    def _clear_embed(self) -> None:
        while self._embed_lay.count():
            it = self._embed_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        self._webview = None

    def _try_embed(self) -> None:
        url = (self._url.text() or "https://example.com").strip()
        if "://" not in url:
            url = "https://" + url
            self._url.setText(url)
        try:
            from core.desktop_browser import try_create_qt_webview

            res = try_create_qt_webview(parent=self._embed_host, url=url)
            self._engine_row.set_value(
                f"{res.get('status')} · {res.get('engine') or 'none'}",
                "GREEN" if res.get("ok") else "AMB",
            )
            self._status.setText(str(res.get("note") or ""))
            if not res.get("ok") or res.get("widget") is None:
                self._clear_embed()
                self._embed_placeholder = _lbl(str(res.get("note") or "Embed unavailable"), 11, C.AMB)
                self._embed_lay.addWidget(self._embed_placeholder)
                return
            self._clear_embed()
            self._webview = res["widget"]
            self._embed_lay.addWidget(self._webview)
            if hasattr(self._win, "write_log"):
                self._win.write_log(f"Browser embed OK via {res.get('engine')}: {url}")
        except Exception as exc:
            self._clear_embed()
            self._embed_placeholder = _lbl(f"Embed error: {type(exc).__name__}: {exc}", 11, C.AMB)
            self._embed_lay.addWidget(self._embed_placeholder)

    def refresh(self) -> None:
        try:
            from core.desktop_browser import playwright_automation_status, webview2_status

            st = webview2_status()
            self._engine_row.set_value(
                f"{st.get('status')} · {st.get('engine') or 'none'}",
                "GREEN" if st.get("ok") else "AMB",
            )
            self._status.setText(str(st.get("note") or ""))
            auto = playwright_automation_status()
            self._auto_row.set_value(
                str(auto.get("status") or "UNKNOWN"),
                "GREEN" if auto.get("ok") else "AMB",
            )
            if st.get("ok") and st.get("engine") == "qtwebview2" and self._webview is None:
                self._try_embed()
        except Exception as exc:
            self._engine_row.set_value(f"ERROR · {type(exc).__name__}", "AMB")
            self._status.setText(str(exc)[:240])

    def _navigate(self) -> None:
        url = (self._url.text() or "").strip()
        if not url:
            return
        if "://" not in url:
            url = "https://" + url
            self._url.setText(url)
        if self._webview is not None:
            for meth in ("navigate", "load", "setUrl", "set_url"):
                fn = getattr(self._webview, meth, None)
                if callable(fn):
                    try:
                        fn(url)
                        if hasattr(self._win, "write_log"):
                            self._win.write_log(f"Browser embed navigate: {url}")
                        return
                    except Exception:
                        pass
            # Widget present but no navigate API — recreate with URL.
            self._try_embed()
            return
        # Honest external fallback when embed unavailable (Linux / missing package).
        self._open_external()
        if hasattr(self._win, "write_log"):
            self._win.write_log(f"Browser navigate requested: {url} (external — embed unavailable)")

    def _open_external(self) -> None:
        url = (self._url.text() or "").strip()
        if not url:
            return
        if "://" not in url:
            url = "https://" + url
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices

        QDesktopServices.openUrl(QUrl(url))


class WebOSPage(_BasePage):
    """Desktop host for the packaged Web OS (dashboard/static/os) — EXE-2."""

    def __init__(self, win, parent=None):
        super().__init__(
            "WEB OS HOST",
            "Local FastAPI + packaged dashboard/static/os — desktop application surface",
            parent,
        )
        self._win = win
        self._url_lbl = DataRow("LOCAL OS URL", "not started")
        self._health = DataRow("API HEALTH", "UNKNOWN")
        self._os_path = DataRow("STATIC /os/", "UNKNOWN")
        self._browser = DataRow("WEBVIEW EMBED", "UNKNOWN")
        panel = HoloPanel("WEB OS HOST", "127.0.0.1 · dual-surface with /os/")
        panel.body.addWidget(self._url_lbl)
        panel.body.addWidget(self._health)
        panel.body.addWidget(self._os_path)
        panel.body.addWidget(self._browser)
        panel.body.addWidget(
            _lbl(
                "EXE-2: main publishes the dashboard URL here when the server starts. "
                "TRY EMBED uses qtwebview2 on Windows; otherwise OPEN SYSTEM BROWSER is honest fallback.",
                10,
                C.TEXT_DIM,
            )
        )
        row = QHBoxLayout()
        row.addWidget(_btn("REFRESH STATUS", self.refresh, primary=True))
        row.addWidget(_btn("OPEN /os/ IN SYSTEM BROWSER", self._open_os))
        row.addWidget(_btn("TRY EMBED /os/", self._try_embed))
        panel.body.addLayout(row)
        self.body.addWidget(panel)

        pack = HoloPanel("WINDOWS EXE CHECKLIST", "packaging/build_windows.ps1")
        self._pack_box = QVBoxLayout()
        pack.body.addLayout(self._pack_box)
        self.body.addWidget(pack)

        self._embed_host = QWidget()
        self._embed_host.setMinimumHeight(220)
        self._embed_host.setStyleSheet(f"background:{C.PANEL2}; border:1px solid {C.BORDER};")
        self._embed_lay = QVBoxLayout(self._embed_host)
        self._embed_lay.setContentsMargins(0, 0, 0, 0)
        self._embed_placeholder = _lbl("Embed host idle.", 11, C.TEXT_DIM)
        self._embed_lay.addWidget(self._embed_placeholder)
        self.body.addWidget(self._embed_host, 1)

    def _base_url(self) -> str:
        url = str(getattr(self._win, "_web_os_url", "") or "").rstrip("/")
        if url:
            return url
        # Fallback probe for local dashboard (HTTP or HTTPS loopback)
        import urllib.request
        for cand in (
            "http://127.0.0.1:8000",
            "http://127.0.0.1:8001",
            "https://127.0.0.1:8001",
            "http://127.0.0.1:18765",
        ):
            try:
                with urllib.request.urlopen(cand + "/api/health", timeout=0.8) as resp:
                    if resp.status == 200:
                        self._win._web_os_url = cand
                        return cand
            except Exception:
                continue
        return ""

    def _clear_embed(self) -> None:
        while self._embed_lay.count():
            it = self._embed_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()

    def _try_embed(self) -> None:
        base = self._base_url()
        target = (base + "/os/") if base else "http://127.0.0.1:8000/os/"
        try:
            from core.desktop_browser import try_create_qt_webview

            res = try_create_qt_webview(parent=self._embed_host, url=target)
            self._browser.set_value(
                f"{res.get('status')} · {res.get('engine') or 'none'}",
                "GREEN" if res.get("ok") else "AMB",
            )
            self._clear_embed()
            if not res.get("ok") or res.get("widget") is None:
                self._embed_placeholder = _lbl(str(res.get("note") or "Embed unavailable"), 11, C.AMB)
                self._embed_lay.addWidget(self._embed_placeholder)
                return
            self._embed_lay.addWidget(res["widget"])
        except Exception as exc:
            self._clear_embed()
            self._embed_placeholder = _lbl(f"Embed error: {type(exc).__name__}: {exc}", 11, C.AMB)
            self._embed_lay.addWidget(self._embed_placeholder)

    def refresh(self) -> None:
        while self._pack_box.count():
            it = self._pack_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        checks = [
            ("Web OS static", (root / "dashboard/static/os/index.html").is_file()),
            ("PyInstaller spec", (root / "packaging/ayat.spec").is_file()),
            ("Windows build script", (root / "packaging/build_windows.ps1").is_file()),
            ("Companion portrait", (root / "gui/companion_portrait.py").is_file()),
        ]
        for label, ok in checks:
            self._pack_box.addWidget(DataRow(label, "READY" if ok else "MISSING", "GREEN" if ok else "AMB"))
        import sys
        self._pack_box.addWidget(
            DataRow(
                "This host",
                "WINDOWS" if sys.platform == "win32" else f"{sys.platform} · EXE smoke blocked here",
                "GREEN" if sys.platform == "win32" else "AMB",
            )
        )

        url = self._base_url()
        self._url_lbl.set_value(url or "not started", "GREEN" if url else "AMB")
        if not url:
            self._health.set_value("IDLE", "AMB")
            self._os_path.set_value("waiting for dashboard", "AMB")
        else:
            try:
                import urllib.request
                import ssl

                ctx = ssl._create_unverified_context()
                with urllib.request.urlopen(url + "/api/health", timeout=2, context=ctx) as resp:
                    ok = resp.status == 200
                self._health.set_value("OK" if ok else f"HTTP {resp.status}", "GREEN" if ok else "AMB")
            except Exception as exc:
                self._health.set_value(f"UNAVAILABLE · {type(exc).__name__}", "AMB")
            try:
                import urllib.request
                import ssl

                ctx = ssl._create_unverified_context()
                with urllib.request.urlopen(url + "/os/", timeout=2, context=ctx) as resp:
                    self._os_path.set_value(f"HTTP {resp.status}", "GREEN" if resp.status == 200 else "AMB")
            except Exception as exc:
                self._os_path.set_value(f"UNAVAILABLE · {type(exc).__name__}", "AMB")
        try:
            from core.desktop_browser import webview2_status

            st = webview2_status()
            self._browser.set_value(
                f"{st.get('status')} · {st.get('engine') or 'none'}",
                "GREEN" if st.get("ok") else "AMB",
            )
        except Exception as exc:
            self._browser.set_value(f"UNAVAILABLE · {type(exc).__name__}", "AMB")

    def _open_os(self) -> None:
        url = self._base_url()
        if not url:
            if hasattr(self._win, "write_log"):
                self._win.write_log("Web OS host not started yet")
            return
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices

        QDesktopServices.openUrl(QUrl(url.rstrip("/") + "/os/"))
