"""gui/companion_portrait.py — Modest humanoid companion for desktop EXE (mirrors web ModestCompanionPortrait).

SupportOrb remains support chrome only. This widget is the Command Center / Avatar hero.
"""
from __future__ import annotations

import math
import time

from PyQt6.QtCore import QTimer, Qt, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen, QBrush, QPainterPath
from PyQt6.QtWidgets import QWidget

from gui.look import LOOK
from gui.theme import C


_STATE_ACCENT = {
    "idle": C.PRI,
    "calm": C.PRI,
    "listening": C.GREEN,
    "thinking": C.ACC2,
    "speaking": C.WHITE,
    "responding": C.GREEN,
    "executing": C.PRI,
    "happy": C.GREEN,
    "concerned": C.AMB,
    "interrupted": C.AMB,
    "error": C.RED,
    "completed": C.GREEN,
}


class CompanionPortraitWidget(QWidget):
    """Painted modest female companion — hijab, blink, lip aperture, gestures."""

    def __init__(self, width: int = 280, height: int = 340, parent=None):
        super().__init__(parent)
        self._state = "idle"
        self._level = 0.0
        self._hijab = True
        self._gesture = "idle"
        self._blink = False
        self._t0 = time.monotonic()
        self.setMinimumSize(220, 280)
        self.setFixedSize(width, height)
        self._tmr = QTimer(self)
        self._tmr.timeout.connect(self._tick)
        self._tmr.start(33 if LOOK.motion > 0 else 250)
        self._blink_at = self._t0 + 2.8

    def set_state(self, state: str, level: float = 0.0) -> None:
        self._state = (state or "idle").lower()
        self._level = max(0.0, min(1.0, float(level)))
        self.update()

    def set_look(self, *, hijab: bool | None = None, gesture: str | None = None) -> None:
        if hijab is not None:
            self._hijab = bool(hijab)
        if gesture is not None:
            self._gesture = (gesture or "idle").lower()
        self.update()

    def _tick(self) -> None:
        now = time.monotonic()
        if now >= self._blink_at:
            self._blink = True
            self._blink_at = now + 3.0 + (now % 1.7)
            QTimer.singleShot(140, self._unblink)
        self.update()

    def _unblink(self) -> None:
        self._blink = False
        self.update()

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        t = time.monotonic() - self._t0
        accent = QColor(_STATE_ACCENT.get(self._state, C.PRI))
        speaking = (
            max(0.12, min(1.0, self._level * 1.5 + 0.25))
            if self._state == "speaking"
            else (0.08 if self._state == "happy" else 0.02)
        )
        tilt = 6 if self._gesture in ("salaam", "namaste") else (2 if self._state == "listening" else 0)
        brow = 6 if self._state == "concerned" else (-4 if self._state in ("thinking", "happy") else 0)
        gaze = 3 if self._state == "listening" else (-3 if self._state == "thinking" else 0)

        # Stage wash
        p.fillRect(0, 0, w, h, QColor(C.BG))
        ring = QColor(accent)
        ring.setAlpha(40)
        p.setPen(QPen(ring, 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        margin = int(min(w, h) * 0.08)
        p.drawEllipse(margin, margin, w - 2 * margin, h - 2 * margin)

        p.translate(w / 2, h / 2)
        if LOOK.motion > 0:
            p.rotate(tilt + math.sin(t * 0.7) * 1.2)
        sx = min(w, h) / 360.0
        p.scale(sx, sx)

        # Shoulders / abaya
        body = QPainterPath()
        body.moveTo(-100, 150)
        body.cubicTo(-70, 70, -50, 40, 0, 35)
        body.cubicTo(50, 40, 70, 70, 100, 150)
        body.closeSubpath()
        p.setPen(QPen(QColor(C.PRI), 2))
        p.setBrush(QBrush(QColor("#103B36")))
        p.drawPath(body)
        p.setPen(QPen(QColor(C.PRI), 3))
        p.drawLine(-52, 70, 52, 70)

        # Neck
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor("#DDB494")))
        p.drawRoundedRect(QRectF(-12, 8, 24, 28), 8, 8)

        # Hijab / hair
        if self._hijab:
            p.setBrush(QBrush(QColor("#103B36")))
            p.setPen(QPen(QColor(C.PRI), 2.5))
            hijab = QPainterPath()
            hijab.addEllipse(QRectF(-78, -140, 156, 184))
            p.drawPath(hijab)
            p.setPen(QPen(QColor(C.PRI), 2))
            p.drawArc(QRectF(-54, -100, 108, 80), 20 * 16, 140 * 16)
        else:
            p.setBrush(QBrush(QColor("#1F1815")))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QRectF(-78, -140, 156, 184))

        # Face
        p.setBrush(QBrush(QColor("#DDB494")))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(-52, -98, 104, 124))

        # Brows
        p.setPen(QPen(QColor("#231D1A"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(-32, -48 + brow, -8, -52 + brow)
        p.drawLine(8, -52 + brow, 32, -48 + brow)

        # Eyes
        eye_h = 1.5 if self._blink else 7
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(C.WHITE)))
        p.drawEllipse(QRectF(-29 + gaze, -36 - eye_h / 2, 18, eye_h * 2))
        p.drawEllipse(QRectF(11 + gaze, -36 - eye_h / 2, 18, eye_h * 2))
        if not self._blink:
            p.setBrush(QBrush(QColor("#1B1918")))
            p.drawEllipse(QRectF(-22 + gaze, -34, 8, 8))
            p.drawEllipse(QRectF(18 + gaze, -34, 8, 8))

        # Nose
        p.setBrush(QBrush(QColor("#CFA180")))
        nose = QPainterPath()
        nose.moveTo(0, -28)
        nose.lineTo(-4, -10)
        nose.quadTo(0, -6, 4, -10)
        nose.closeSubpath()
        p.drawPath(nose)

        # Mouth
        mouth_h = 3 + speaking * 14
        mouth_w = 18 + (4 if self._state == "happy" else 0)
        p.setBrush(QBrush(QColor("#9E524D")))
        p.drawEllipse(QRectF(-mouth_w, 8 - mouth_h / 2, mouth_w * 2, mouth_h))
        if speaking > 0.15:
            p.setBrush(QBrush(QColor("#3a1f1d")))
            p.drawEllipse(QRectF(-10, 8 - speaking * 4, 20, speaking * 8))

        # Gesture hands
        p.setBrush(QBrush(QColor("#D8B092")))
        if self._gesture == "salaam":
            p.save()
            p.translate(-62, 90)
            p.rotate(-25)
            p.drawEllipse(QRectF(-14, -22, 28, 44))
            p.restore()
        elif self._gesture == "namaste":
            p.drawEllipse(QRectF(-34, 70, 24, 40))
            p.drawEllipse(QRectF(10, 70, 24, 40))

        # Caption
        p.resetTransform()
        p.setPen(QColor(C.PRI))
        p.drawText(QRectF(0, h - 22, w, 18), Qt.AlignmentFlag.AlignHCenter, f"AYAT · {self._state.upper()}")
