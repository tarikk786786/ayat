"""core/brand.py — Central Brand Configuration for AYAT (AYYAT).

Single source of truth for product name, creator attribution, tagline,
palette tokens, and asset paths.
"""
from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

BRAND_NAME = "AYAT"
BRAND_ALT_NAME = "AYYAT"
BRAND_FULL_TITLE = "AYAT — Personal AI Companion"
BRAND_CREATOR = "Created by Tarik Islam"
BRAND_TAGLINE = "Your world, understood."

COLORS = {
    "emerald": "#103B36",
    "champagne_gold": "#C5A46D",
    "warm_ivory": "#F7F2E7",
    "charcoal": "#171A1E",
    "emerald_surface": "#122422",
    "jade_accent": "#38B889",
}

ICON_ICO_PATH = BASE_DIR / "config" / "ayat.ico"
LOGO_SVG_PATH = BASE_DIR / "assets" / "ayat_logo.svg"
FAVICON_SVG_PATH = BASE_DIR / "dashboard" / "static" / "favicon.svg"
