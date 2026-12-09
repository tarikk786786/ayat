"""tools/test_screen_matrix.py — Smoke that Jarvis cockpit surfaces exist in tree."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_web_sections_and_plugins_export():
    app = (ROOT / "dashboard/web/src/App.tsx").read_text(encoding="utf-8")
    for needle in (
        "CommandCenter",
        "OrganisationOffice",
        "PluginsPanel",
        "ConversationPanel",
        "AvatarStudioPanel",
        "DesktopManagerPanel",
        "section === 'plugins'",
        "section === 'office'",
        "section === 'core'",
        "section === 'avatar'",
        "section === 'desktop'",
    ):
        assert needle in app, f"missing {needle}"
    op = (ROOT / "dashboard/web/src/components/OperationalPanels.tsx").read_text(encoding="utf-8")
    assert "export const PluginsPanel" in op
    assert "export const AvatarStudioPanel" in op
    assert "export const DesktopManagerPanel" in op
    app = (ROOT / "dashboard/web/src/App.tsx").read_text(encoding="utf-8")
    assert "IslamicKnowledgePanel" in app and "ResearchReportsPanel" in app
    assert "'islamic'" in app and "'research'" in app
    print("PASS  web cockpit sections + PluginsPanel + AvatarStudio + Desktop + Islamic/Research")


def test_gui_office_plugins_pages():
    pages = (ROOT / "gui/pages.py").read_text(encoding="utf-8")
    assert "class OrganisationOfficePage" in pages
    assert "class PluginsPage" in pages
    ops = (ROOT / "gui/ops_pages.py").read_text(encoding="utf-8")
    for cls in (
        "NewsPage", "LogsPage", "DevicesPage", "MusicPage",
        "SmartHomePage", "PerceptionPage", "EvolvePage",
        "TerminalPage", "FilesPage", "CapabilitiesPage",
        "ApiMarketPage", "AlertsPage", "DiscoverPage",
    ):
        assert f"class {cls}" in ops, cls
    win = (ROOT / "gui/window.py").read_text(encoding="utf-8")
    for key in (
        '"office"', '"plugins"', '"news"', '"music"', '"smarthome"',
        '"evolve"', '"perception"', '"terminal"', '"files"',
        '"capabilities"', '"marketplace"', '"alerts"', '"discover"',
    ):
        assert key in win, key
    pages = (ROOT / "gui/pages.py").read_text(encoding="utf-8")
    assert "RELATIONSHIPS" in pages
    assert "CompanionPortraitWidget" in pages
    office = (ROOT / "dashboard/web/src/components/OrganisationOffice.tsx").read_text(encoding="utf-8")
    assert "Relationships" in office
    assert "Collaborates with" in office or "Reports to" in office
    print("PASS  gui Office + Plugins + world ops dual-surface")


def test_api_plugins_route_defined():
    server = (ROOT / "dashboard/server.py").read_text(encoding="utf-8")
    assert '/api/plugins' in server
    assert "api_plugins_toggle" in server or "plugins/{name}/toggle" in server
    assert '/api/dev/session' in server
    assert 'approved=approved' in server or 'approved = bool(body.get("approved"' in server
    print("PASS  /api/plugins + /api/dev/session + terminal approved path")


def test_reports_exist():
    for rel in (
        "docs/AYAT_JARVIS_PERSONAL_OS_PLAN.md",
        "docs/AYAT_SCREEN_COMPLETION_REPORT.md",
        "docs/AYAT_INTEGRATION_COMPLETION_REPORT.md",
        "docs/AYAT_REFERENCE_INTEGRATION_MAP.md",
    ):
        assert (ROOT / rel).is_file(), rel
    print("PASS  plan + completion reports on disk")


def test_companion_persona_markers():
    prompt = (ROOT / "core/prompt.txt").read_text(encoding="utf-8")
    assert "[RELATIONSHIP]" in prompt
    assert "girlfriend" in prompt.lower() or "Girlfriend" in prompt
    companion = (ROOT / "agents/companion.md").read_text(encoding="utf-8")
    assert "girlfriend" in companion.lower()
    app = (ROOT / "dashboard/web/src/App.tsx").read_text(encoding="utf-8")
    assert "AUTH REQUIRED" in app
    assert "/api/dev/session" in app
    assert "SupportOrb" in app and "AyatCore3D" in app
    portrait = (ROOT / "dashboard/web/src/visual/ModestCompanionPortrait.tsx").read_text(encoding="utf-8")
    assert "modest-humanoid" in portrait
    assert (ROOT / "gui/companion_portrait.py").is_file()
    cc = (ROOT / "gui/pages.py").read_text(encoding="utf-8")
    assert "AYAT HUMANOID COMPANION" in cc
    assert "CompanionPortraitWidget" in cc
    print("PASS  girlfriend-companion persona + auth honesty + orb support + humanoid dual-surface")


if __name__ == "__main__":
    test_web_sections_and_plugins_export()
    test_gui_office_plugins_pages()
    test_api_plugins_route_defined()
    test_reports_exist()
    test_companion_persona_markers()
    print("\nALL SCREEN MATRIX CHECKS PASSED")
