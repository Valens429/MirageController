"""Clase principal que junta todos los módulos."""

import tkinter as tk

from mirage.commands.arsenal import ArsenalMixin
from mirage.commands.registry import RegistryMixin
from mirage.commands.router import CommandRouterMixin
from mirage.config import ConfigMixin
from mirage.i18n import LANG
from mirage.protections import MotorProtecciones
from mirage.twitch import TwitchMixin
from mirage.ui.main_window import MainWindowMixin
from mirage.ui.overlays import OverlaysMixin
from mirage.ui.tray import TrayMixin
from mirage.web.server import WebPanelMixin


class MirageController(
    WebPanelMixin,
    ConfigMixin,
    TwitchMixin,
    RegistryMixin,
    CommandRouterMixin,
    ArsenalMixin,
    MainWindowMixin,
    TrayMixin,
    OverlaysMixin,
):
    """Ventana principal. La lógica vive en los mixins de cada módulo."""

    def __init__(self, root):
        self.root = root

        # --- Estado de conexión ---
        self.token = None
        self.channel_name = None
        self.current_lang = "es"
        self.conn_state = "disconnected"
        self.advanced_mode = False
        self.last_action = ""
        self.is_running = False
        self.sock = None

        # --- Estado de UI ---
        self.edit_mode = False
        self._log_history = []
        self._feed_has_placeholder = True

        # --- Recompensas ---
        self.captured_rewards = []
        self.reward_bindings = {}

        # --- Comandos personalizados {nombre: {action, args, role, cooldown, danger, enabled}} ---
        self.custom_commands = {}

        # --- Systray ---
        self._tray_icon = None

        # --- Overlays: inicializar a None para evitar AttributeError ---
        self.counter_win = None
        self.heart_win   = None
        self.hype_win    = None
        self.mascot_win  = None

        # --- Motor de protecciones ---
        self.protecciones = MotorProtecciones()

        # --- Panel web (servidor local + túnel). Nunca arranca solo al abrir la app. ---
        self.web_init()

        # --- Comandos built-in ---
        self.mis_comandos = {
            "+1":         {"prot": False, "danger": False, "role": "all",         "cooldown": 1,  "points_only": False},
            "-1":         {"prot": False, "danger": False, "role": "mod",         "cooldown": 1,  "points_only": False},
            "heart":      {"prot": False, "danger": False, "role": "all",         "cooldown": 2,  "points_only": False},
            "hype":       {"prot": False, "danger": False, "role": "all",         "cooldown": 1,  "points_only": False},
            "feed":       {"prot": False, "danger": False, "role": "all",         "cooldown": 2,  "points_only": False},
            "pet":        {"prot": False, "danger": False, "role": "all",         "cooldown": 2,  "points_only": False},
            "paint":      {"prot": False, "danger": False, "role": "all",         "cooldown": 10, "points_only": False},
            "calc":       {"prot": False, "danger": False, "role": "all",         "cooldown": 10, "points_only": False},
            "link":       {"prot": True,  "danger": False, "role": "sub",         "cooldown": 15, "points_only": False},
            "popup":      {"prot": False, "danger": False, "role": "all",         "cooldown": 10, "points_only": True},
            "press":      {"prot": False, "danger": False, "role": "sub",         "cooldown": 2,  "points_only": False},
            "type":       {"prot": False, "danger": False, "role": "sub",         "cooldown": 5,  "points_only": False},
            "mouse":      {"prot": False, "danger": False, "role": "all",         "cooldown": 5,  "points_only": True},
            "click":      {"prot": False, "danger": False, "role": "all",         "cooldown": 2,  "points_only": True},
            "scream":     {"prot": False, "danger": True,  "role": "mod",         "cooldown": 30, "points_only": False},
            "volmax":     {"prot": False, "danger": True,  "role": "mod",         "cooldown": 10, "points_only": False},
            "volmin":     {"prot": False, "danger": True,  "role": "mod",         "cooldown": 10, "points_only": False},
            "taskkill":   {"prot": False, "danger": True,  "role": "mod",         "cooldown": 5,  "points_only": False},
            "altf4":      {"prot": False, "danger": True,  "role": "mod",         "cooldown": 5,  "points_only": False},
            "lock":       {"prot": False, "danger": True,  "role": "mod",         "cooldown": 30, "points_only": False},
            "shutdown":   {"prot": True,  "danger": True,  "role": "broadcaster", "cooldown": 60, "points_only": False},
            "abort":      {"prot": False, "danger": True,  "role": "mod",         "cooldown": 0,  "points_only": False},
            "cmd":        {"prot": True,  "danger": True,  "role": "broadcaster", "cooldown": 5,  "points_only": False},
            "powershell": {"prot": True,  "danger": True,  "role": "broadcaster", "cooldown": 5,  "points_only": False},
        }

        self.overlay_cmds = ["+1", "-1", "heart", "hype", "feed", "pet"]
        self.estados_guardados = {}
        self.client_id = "7nohuds6432gda2pghkuf25wb8235g"

        # --- Variables de overlays ---
        self.ovl_counter_var = tk.BooleanVar(value=False)
        self.ovl_heart_var   = tk.BooleanVar(value=False)
        self.ovl_hype_var    = tk.BooleanVar(value=False)
        self.ovl_mascot_var  = tk.BooleanVar(value=False)
        self.always_on_top_var = tk.BooleanVar(value=True)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()

        self.pos_counter_x = tk.IntVar(value=50)
        self.pos_counter_y = tk.IntVar(value=50)
        self.pos_heart_x   = tk.IntVar(value=max(0, sw - 400))
        self.pos_heart_y   = tk.IntVar(value=50)
        self.pos_hype_x    = tk.IntVar(value=max(0, sw // 2 - 300))
        self.pos_hype_y    = tk.IntVar(value=20)
        self.pos_mascot_x  = tk.IntVar(value=max(0, sw - 350))
        self.pos_mascot_y  = tk.IntVar(value=max(0, sh - 250))

        self.cfg_counter_icon = tk.StringVar(value="💀")
        self.cfg_heart_move   = tk.BooleanVar(value=True)
        self.cfg_hype_boost   = tk.IntVar(value=5)
        self.cfg_hype_decay   = tk.IntVar(value=2000)
        self.cfg_mascot_decay = tk.IntVar(value=5000)

        self.cargar_config()
        self.last_used = {cmd: 0.0 for cmd in self.mis_comandos}
        # También inicializar last_used para custom_commands ya cargados
        for cmd in self.custom_commands:
            self.last_used.setdefault(cmd, 0.0)

        self.vars = {}
        for cmd, data in self.mis_comandos.items():
            default_val = False if data["danger"] else True
            self.vars[cmd] = tk.BooleanVar(value=self.estados_guardados.get(cmd, default_val))
        # Variables para custom commands
        for cmd, data in self.custom_commands.items():
            default_val = False if data.get("danger", False) else True
            self.vars[cmd] = tk.BooleanVar(value=self.estados_guardados.get(cmd, default_val))

        self.prots = {}
        for cmd, data in self.mis_comandos.items():
            if data["prot"]:
                self.prots[cmd] = tk.BooleanVar(value=True)

        # --- Estado de overlays ---
        self.counter_val    = 0
        self.heart_bpm      = 90.0
        self.heart_spiking  = False
        self.hype_level     = 0
        self.jumpscare_active = False
        self.mascot_hunger  = 80
        self.mascot_happy   = 80

        # --- Colores ---
        self.bg_color     = "#0B0E14"
        self.accent_color = "#00F0FF"
        self.danger_color = "#FF003C"
        self.safe_color   = "#00FF66"
        self.warn_color   = "#FFA500"
        self.text_color   = "#E0E0E0"

        self.t = LANG[self.current_lang]
        self.setup_ui()
        self._restore_overlays()

    def _restore_overlays(self):
        """Vuelve a mostrar los overlays que estaban activos al cerrar la app."""
        if self.ovl_counter_var.get():
            self.toggle_overlay_counter()
        if self.ovl_heart_var.get():
            self.toggle_overlay_heart()
        if self.ovl_hype_var.get():
            self.toggle_overlay_hype()
        if self.ovl_mascot_var.get():
            self.toggle_overlay_mascot()
