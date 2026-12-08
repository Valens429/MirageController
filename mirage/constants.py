"""Constantes globales y rutas."""

import os
import sys

APP_VERSION = "14.0"
REDIRECT_URI = "http://localhost:17563"
TWITCH_AUTH_URL = "https://id.twitch.tv/oauth2/authorize"
TWITCH_API_USERS = "https://api.twitch.tv/helix/users"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Raíz del proyecto (la carpeta que contiene main.py), no la del paquete.
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG_FILE = os.path.join(BASE_DIR, "mirage_config.json")

# Los recursos empaquetados viven en la carpeta temporal de PyInstaller (_MEIPASS).
RESOURCE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
ICON_FILE = os.path.join(RESOURCE_DIR, "assets", "mirage.ico")
