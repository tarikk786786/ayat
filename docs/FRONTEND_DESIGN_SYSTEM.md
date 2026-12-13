# Frontend & Desktop Design System (Part K)

## Unified Dual-Surface Architecture

AYAT × Mark-LVIII runs one synchronized identity across two host surfaces backed by the same local FastAPI gateway and brain:

1. **Desktop PyQt6 HUD (`gui/window.py`, `gui/pages.py`, `gui/ops_pages.py`)**:
   - Retains the full PyQt6 native HUD (`MainWindow`) with dark emerald (`#103B36`), champagne gold (`#C5A46D`), warm ivory (`#F7F2E7`), and charcoal (`#171A1E`) palette.
   - Integrates `CommandCenterPage` (portrait-first `CompanionPortraitWidget` + `SupportOrbWidget`), `OrganisationOfficePage` (departments, relationships, coworker delegation), `PluginsPage`, `WebOSPage` (WebView2/pywebview host with honest fallbacks), and 13 dual-surface ops pages (`NewsPage`, `LogsPage`, `DevicesPage`, `MusicPage`, `SmartHomePage`, `PerceptionPage`, `EvolvePage`, `TerminalPage`, `FilesPage`, `CapabilitiesPage`, `ApiMarketPage`, `AlertsPage`, `DiscoverPage`).
2. **React/TypeScript + R3F Web & Mobile OS (`dashboard/web/` -> `dashboard/static/os/`)**:
   - Features `CommandCenter` + `AyatCore3D` (`mode="avatar"` portrait-first humanoid + GLSL core) + compact voice chrome `SupportOrb`, `ConversationPanel` (streaming turn cancellation, Always-Listening VAD), `OrganisationOffice`, `IntegrationsPanel`, `PluginCenterPanel`, `PluginsPanel`, `AvatarStudioPanel`, `DesktopManagerPanel`, `IslamicKnowledgePanel`, `ResearchReportsPanel`, `OsWorkspaces`, `EvolvePanel`, and floating windows (`Terminal`, `News`, `Logs`, `Devices`, `Backend Intel`, `Music Studio`, `Smart Home`, `API Marketplace`, `Capabilities`, `Perception`, `Plugins`, `Voice Lab`, `Integrations`, `Notifications`).
   - Supports keyboard Command Palette (`Ctrl+K`), workspace switching (`Workspace 1/2/3`), Light/Dark themes, and zero-dependency CSS motion (`MotionShell`).
