"""gui/support_orb.py — Compact voice-state orb for desktop EXE (mirrors web SupportOrb)."""
from __future__ import annotations

import math
import time

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QColor, QPainter, QRadialGradient, QPen
from PyQt6.QtWidgets import QWidget

from gui.look import LOOK
from gui.theme import C


_STATE_ACCENT = {
    "idle": C.PRI,
    "listening": C.GREEN,
    "thinking": C.ACC2,
    "speaking": C.WHITE,
    "executing": C.PRI,
    "error": C.RED,
    "responding": C.GREEN,
}


class SupportOrbWidget(QWidget):
    """Bounded companion chrome — never full-window particles."""

    def __init__(self, diameter: int = 88, parent=None):
        super().__init__(parent)
        self._state = "idle"
        self._level = 0.0
        self._t0 = time.monotonic()
        self.setFixedSize(diameter, diameter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self._tmr = QTimer(self)
        self._tmr.timeout.connect(self.update)
        self._tmr.start(33 if LOOK.motion > 0 else 250)

    def set_state(self, state: str, level: float = 0.0) -> None:
        self._state = (state or "idle").lower()
        self._level = max(0.0, min(1.0, float(level)))
        self.update()

    def paintEvent(self, _ev) -> None:
        p = QPainter(self)
        if not p.isActive():
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        t = time.monotonic() - self._t0
        amp = self._level
        motion = LOOK.motion
        accent = QColor(_STATE_ACCENT.get(self._state, C.PRI))
        breath = (math.sin(t * (4.0 if self._state == "thinking" else 2.2)) * 0.04 * motion)
        r = min(w, h) * (0.28 + breath + amp * 0.08)

        g = QRadialGradient(cx, cy, r * 1.8)
        ac = QColor(accent)
        ac.setAlpha(180)
        em = QColor(C.PANEL2)
        em.setAlpha(140)
        g.setColorAt(0.0, ac)
        g.setColorAt(0.45, em)
        g.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(int(cx - r * 1.75), int(cy - r * 1.75), int(r * 3.5), int(r * 3.5))

        # Organic rim
        from PyQt6.QtGui import QPainterPath
        path = QPainterPath()
        n = 28
        for i in range(n + 1):
            a = (i / n) * math.tau
            wobble = 0.0
            if motion > 0:
                wobble = (
                    math.sin(a * 3 + t * (6 if self._state == "speaking" else 2.5)) * (2.2 + amp * 6)
                    + math.cos(a * 5 - t * 1.7) * (1.2 + amp * 3)
                ) * motion
            rr = r + wobble
            x = cx + math.cos(a) * rr
            y = cy + math.sin(a) * rr
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        path.closeSubpath()
        core = QRadialGradient(cx - r * 0.2, cy - r * 0.25, r * 1.2)
        core.setColorAt(0.0, QColor(C.WHITE))
        core.setColorAt(0.35, accent)
        core.setColorAt(1.0, QColor(C.PANEL2))
        p.setBrush(core)
        p.drawPath(path)

        if self._state == "listening" and motion > 0:
            for k in range(2):
                prog = (t * 0.7 + k * 0.5) % 1.0
                pen = QPen(QColor(C.GREEN))
                pen.setWidthF(1.4)
                c = QColor(C.GREEN)
                c.setAlpha(int((1 - prog) * 110))
                pen.setColor(c)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                rr = r * (1.2 + prog * 0.9)
                p.drawEllipse(int(cx - rr), int(cy - rr), int(rr * 2), int(rr * 2))
        p.end()
