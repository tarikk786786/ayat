"""gui/motion_fx.py — Desktop EXE motion helpers (dual-surface with web Motion).

Uses Qt property animations only. Honours LOOK.motion (full/calm/off).
"""
from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QParallelAnimationGroup
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QWidget

from gui.look import LOOK

# Keep strong refs so GC does not kill in-flight animations.
_ACTIVE: list = []


def _duration_ms(base: int = 220) -> int:
    m = LOOK.motion
    if m <= 0:
        return 0
    return max(0, int(base * (0.55 + 0.45 * m)))


def fade_in_widget(widget: QWidget, base_ms: int = 240) -> None:
    """Opacity 0→1 on a page/panel. No-op when motion is off."""
    dur = _duration_ms(base_ms)
    if dur <= 0 or widget is None:
        return
    eff = widget.graphicsEffect()
    if not isinstance(eff, QGraphicsOpacityEffect):
        eff = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(eff)
    eff.setOpacity(0.0)
    anim = QPropertyAnimation(eff, b"opacity", widget)
    anim.setDuration(dur)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _done():
        try:
            _ACTIVE.remove(anim)
        except ValueError:
            pass

    anim.finished.connect(_done)
    _ACTIVE.append(anim)
    anim.start()


def pulse_opacity(widget: QWidget, peaks: float = 0.55) -> None:
    """Brief attention pulse for status chips (listening/speaking)."""
    dur = _duration_ms(420)
    if dur <= 0 or widget is None:
        return
    eff = widget.graphicsEffect()
    if not isinstance(eff, QGraphicsOpacityEffect):
        eff = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(eff)
    anim = QPropertyAnimation(eff, b"opacity", widget)
    anim.setDuration(dur)
    anim.setKeyValueAt(0.0, 1.0)
    anim.setKeyValueAt(0.45, peaks)
    anim.setKeyValueAt(1.0, 1.0)
    anim.setEasingCurve(QEasingCurve.Type.InOutSine)

    def _done():
        try:
            _ACTIVE.remove(anim)
        except ValueError:
            pass

    anim.finished.connect(_done)
    _ACTIVE.append(anim)
    anim.start()
