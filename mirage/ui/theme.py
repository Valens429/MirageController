"""Paleta, tipografías y medidas del diseño de Mirage."""

import sys

import customtkinter as ctk

# Superficies
BG = "#0B0F14"
SIDEBAR = "#080B10"
CARD = "#131922"
CARD_ALT = "#0E131A"
HOVER = "#1B2432"
HOVER_STRONG = "#243044"
BORDER = "#202938"

# Texto
TEXT = "#E8EEF5"
MUTED = "#8793A3"
FAINT = "#546074"

# Colores de acento
ACCENT = "#22D3EE"
ACCENT_HOVER = "#67E8F9"
ACCENT_DIM = "#0F3640"
ACCENT_SOLID = "#0891B2"
ON_ACCENT = "#04161B"
SAFE = "#34D399"
SAFE_DIM = "#12342A"
WARN = "#FBBF24"
WARN_DIM = "#3A2E10"
DANGER = "#F43F5E"
DANGER_DIM = "#3B1420"
DANGER_BORDER = "#5B1C2D"
PURPLE = "#C4B5FD"
PURPLE_DIM = "#2A2150"

RADIUS = 14
FONT_FAMILY = "Segoe UI" if sys.platform.startswith("win") else "Inter"

_fonts = {}


def font(size=13, weight="normal"):
    """Fuente cacheada (CTkFont necesita que ya exista la ventana raíz)."""
    key = (size, weight)
    if key not in _fonts:
        _fonts[key] = ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)
    return _fonts[key]


def mono(size=12):
    key = ("mono", size)
    if key not in _fonts:
        _fonts[key] = ctk.CTkFont(family="Consolas" if sys.platform.startswith("win") else "DejaVu Sans Mono",
                                  size=size)
    return _fonts[key]
