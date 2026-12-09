"""tools/test_companion_portrait.py — Dual-surface humanoid companion smoke (no display needed beyond offscreen)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def run() -> None:
    web = (ROOT / "dashboard/web/src/visual/ModestCompanionPortrait.tsx").read_text(encoding="utf-8")
    assert "data-ayat-portrait" in web
    assert "hijab" in web.lower()
    assert "speaking" in web

    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from gui.companion_portrait import CompanionPortraitWidget

    w = CompanionPortraitWidget(240, 300)
    w.set_state("listening", 0.4)
    w.set_look(hijab=True, gesture="salaam")
    w.set_state("speaking", 0.7)
    w.set_look(gesture="namaste")
    # Force a paint without showing a window
    pix = w.grab()
    assert pix.width() >= 200 and pix.height() >= 250
    print("PASS  ModestCompanionPortrait.tsx present")
    print("PASS  CompanionPortraitWidget paints offscreen")
    print("ALL COMPANION PORTRAIT CHECKS PASSED")
    app.quit()


if __name__ == "__main__":
    run()
