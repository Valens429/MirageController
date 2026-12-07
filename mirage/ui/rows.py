"""Fila de comando: interruptor, nombre, descripción, etiquetas y botón de editar."""

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import button, chip, label, role_chip, switch


class CommandRow(ctk.CTkFrame):
    def __init__(self, master, app, name, on_edit, wrap=360):
        danger = app.command_is_danger(name)
        cfg = app.command_cfg(name)
        super().__init__(master, corner_radius=12, border_width=1,
                         fg_color=T.DANGER_DIM if danger else T.CARD,
                         border_color=T.DANGER_BORDER if danger else T.BORDER)
        self.grid_columnconfigure(1, weight=1)

        # Los comandos "solo por puntos" no se controlan desde acá: se disparan únicamente
        # con el canje, así que el interruptor se deshabilita para no confundir.
        points_only = bool(cfg.get("points_only"))
        sw = switch(self, app.vars[name], command=lambda: app.on_command_toggle(name))
        if points_only and not danger:
            sw.configure(state="disabled", progress_color=T.HOVER_STRONG, button_color=T.FAINT,
                         button_hover_color=T.FAINT)
        sw.grid(row=0, column=0, rowspan=2, padx=(14, 10), pady=12)

        title = ("⚠ " if danger else "") + f"%{name}"
        title_color = T.DANGER if danger else T.TEXT
        label(self, title, 14, "bold", color=T.MUTED if points_only and not danger else title_color, anchor="w").grid(
            row=0, column=1, sticky="sw", pady=(12, 1))
        label(self, app.command_desc(name), 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=wrap).grid(row=1, column=1, sticky="nw", pady=(0, 12))

        chips = ctk.CTkFrame(self, fg_color="transparent")
        chips.grid(row=0, column=2, rowspan=2, padx=8)
        role_chip(chips, app.role_label(cfg.get("role", "all")), cfg.get("role", "all")).pack(side="left", padx=2)
        chip(chips, app.t["ui_cd_chip"].format(n=cfg.get("cooldown", 0))).pack(side="left", padx=2)
        if cfg.get("points_only"):
            chip(chips, app.t["ui_chip_points"], T.ACCENT, T.ACCENT_DIM).pack(side="left", padx=2)

        button(self, app.t["ui_btn_edit"], lambda: on_edit(name), kind="ghost",
               width=74, height=32).grid(row=0, column=3, rowspan=2, padx=(4, 14))
