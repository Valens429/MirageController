"""Pantalla de ajustes: idioma, perfiles rápidos, seguridad y archivos."""

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import button, card, label, page_header, segmented, switch
from mirage.ui.dialogs import ProtectionsDialog

LANGS = {"Español": "es", "English": "en"}


class SettingsPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent", scrollbar_button_color=T.HOVER,
                         scrollbar_button_hover_color=T.HOVER_STRONG)
        self.app = app
        t = app.t
        self.grid_columnconfigure(0, weight=1)

        page_header(self, t["ui_set_title"], t["ui_set_sub"]).pack(fill="x", pady=(0, 16))

        # --- General -------------------------------------------------------------------
        box = self._group(t["ui_set_general"])
        lang_var = tk.StringVar(value=next(k for k, v in LANGS.items() if v == app.current_lang))
        self._row(box, t["ui_set_lang"], t["ui_set_lang_sub"],
                  lambda p: segmented(p, list(LANGS), variable=lang_var,
                                      command=lambda v: app.set_language(LANGS[v])))
        self._row(box, t["ui_set_ontop"], t["ui_set_ontop_sub"],
                  lambda p: switch(p, app.always_on_top_var, command=app.toggle_always_on_top))
        self._row(box, t["ui_set_tray"], t["ui_set_tray_sub"],
                  lambda p: button(p, t["ui_btn_minimize"], app.minimizar_a_bandeja, "ghost", width=120),
                  last=True)

        # --- Perfiles rápidos --------------------------------------------------------
        box = self._group(t["ui_set_profiles"], t["ui_set_profiles_sub"])
        profiles = ctk.CTkFrame(box, fg_color="transparent")
        profiles.pack(fill="x", padx=14, pady=(4, 16))
        profiles.grid_columnconfigure((0, 1, 2), weight=1, uniform="prof")
        for i, (mode, icon, key, kind) in enumerate((("seguro", "🛡️", "safe", "ghost"),
                                                      ("interactivo", "🎭", "inter", "ghost"),
                                                      ("caos", "🔥", "chaos", "danger_ghost"))):
            tile = card(profiles, fg_color=T.CARD_ALT, corner_radius=12)
            tile.grid(row=0, column=i, sticky="nsew", padx=6)
            label(tile, f"{icon}  {t[f'ui_prof_{key}']}", 14, "bold", anchor="w").pack(anchor="w", padx=16, pady=(14, 2))
            label(tile, t[f"ui_prof_{key}_d"], 12, color=T.MUTED, anchor="w", justify="left",
                  wraplength=170).pack(anchor="w", padx=16)
            button(tile, t["ui_btn_apply"], lambda m=mode, k=key: self._apply(m, k), kind, height=32).pack(
                fill="x", padx=16, pady=(12, 14))

        # --- Seguridad -------------------------------------------------------------------
        box = self._group(t["ui_set_security"])
        self.filters_var = tk.BooleanVar(value=all(v.get() for v in app.prots.values()))
        def filters_controls(parent):
            right = ctk.CTkFrame(parent, fg_color="transparent")
            button(right, t["ui_btn_lists"], lambda: ProtectionsDialog(app), "ghost",
                   width=120).pack(side="left", padx=(0, 12))
            switch(right, self.filters_var, command=self._on_filters).pack(side="left")
            return right

        self._row(box, t["ui_set_filters"], t["ui_set_filters_sub"], filters_controls)
        self.adv_var = tk.BooleanVar(value=app.advanced_mode)
        self._row(box, t["ui_set_adv"], t["ui_set_adv_sub"],
                  lambda p: switch(p, self.adv_var, command=self._on_advanced), last=True)

        # --- Archivos y ayuda ------------------------------------------------------------
        box = self._group(t["ui_set_files"])
        files = ctk.CTkFrame(box, fg_color="transparent")
        files.pack(fill="x", padx=14, pady=(4, 16))
        files.grid_columnconfigure((0, 1), weight=1, uniform="files")
        for i, (key, cmd) in enumerate((("ui_btn_export", app.exportar_preset),
                                        ("ui_btn_import_cfg", app.importar_preset),
                                        ("ui_btn_folder", app.abrir_carpeta_guardado),
                                        ("ui_btn_manual", app.open_web_manual))):
            button(files, t[key], cmd, "ghost").grid(row=i // 2, column=i % 2, sticky="ew", padx=6, pady=4)

    # ------------------------------------------------------------------------------
    def _group(self, title, subtitle=""):
        box = card(self)
        box.pack(fill="x", pady=(0, 16))
        label(box, title, 15, "bold", anchor="w").pack(anchor="w", padx=22, pady=(16, 0 if subtitle else 6))
        if subtitle:
            label(box, subtitle, 12, color=T.MUTED, anchor="w").pack(anchor="w", padx=22, pady=(2, 6))
        return box

    def _row(self, box, title, subtitle, make, last=False):
        """Fila con texto a la izquierda y un control a la derecha (make(parent) crea el control)."""
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(8, 16 if last else 8))
        text = ctk.CTkFrame(row, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        label(text, title, 14, "bold", anchor="w").pack(anchor="w")
        label(text, subtitle, 12, color=T.MUTED, anchor="w").pack(anchor="w")
        make(row).pack(side="right")

    def _apply(self, mode, key):
        t = self.app.t
        self.app.aplicar_preset(mode)
        self.app.toast(t["ui_prof_applied"].format(name=t[f"ui_prof_{key}"]))

    def _on_filters(self):
        app, t = self.app, self.app.t
        if not self.filters_var.get():
            if not messagebox.askyesno(t["ui_set_filters"], t["ui_filters_off_confirm"]):
                self.filters_var.set(True)
                return
        for var in app.prots.values():
            var.set(bool(self.filters_var.get()))
        app.guardar_config()

    def _on_advanced(self):
        self.app.set_advanced(self.adv_var.get())
