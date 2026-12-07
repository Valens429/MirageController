"""Pantalla de overlays: tarjetas con interruptor y ajustes."""

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import badge, button, card, chip, label, page_header, switch
from mirage.ui.dialogs import OverlaySettingsDialog
from mirage.ui.specs import OVERLAY_SPECS


class OverlaysPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent", scrollbar_button_color=T.HOVER,
                         scrollbar_button_hover_color=T.HOVER_STRONG)
        self.app = app
        t = app.t
        self.grid_columnconfigure((0, 1), weight=1, uniform="ovl")

        page_header(self, t["ui_ovl_title"], t["ui_ovl_sub"]).grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 18))

        for i, (key, spec) in enumerate(OVERLAY_SPECS.items()):
            row, col = divmod(i, 2)
            self._overlay_card(key, spec).grid(row=row + 1, column=col, sticky="nsew",
                                               padx=(0 if col == 0 else 8, 8 if col == 0 else 0), pady=(0, 16))

        move = card(self)
        move.grid(row=3, column=0, columnspan=2, sticky="ew")
        move.grid_columnconfigure(0, weight=1)
        label(move, t["ui_move_title"], 15, "bold", anchor="w").grid(row=0, column=0, sticky="sw", padx=22, pady=(18, 0))
        label(move, t["ui_move_sub"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=560).grid(row=1, column=0, sticky="nw", padx=22, pady=(2, 18))
        self.move_btn = button(move, "", app.toggle_edit_mode, "ghost", width=190, height=40)
        self.move_btn.grid(row=0, column=1, rowspan=2, padx=22)
        self.refresh_edit_button()

    def _overlay_card(self, key, spec):
        app, t = self.app, self.app.t
        box = card(self)
        box.grid_columnconfigure(1, weight=1)

        badge(box, spec["icon"], 48, T.TEXT, T.HOVER, 22).grid(row=0, column=0, rowspan=2, padx=(20, 12), pady=(20, 0))
        label(box, t[spec["title"]], 16, "bold", anchor="w").grid(row=0, column=1, sticky="sw", pady=(20, 0))
        switch(box, getattr(app, spec["var"]), command=lambda: self._toggle(spec)).grid(
            row=0, column=2, rowspan=2, padx=(0, 20), pady=(20, 0))
        label(box, t[spec["desc"]], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=340).grid(row=2, column=0, columnspan=3, sticky="w", padx=20, pady=(12, 8))

        chips = ctk.CTkFrame(box, fg_color="transparent")
        chips.grid(row=3, column=0, columnspan=3, sticky="w", padx=20, pady=(0, 14))
        label(chips, t["ui_chat_uses"], 11, color=T.FAINT).pack(side="left", padx=(0, 6))
        for cmd in spec["commands"]:
            chip(chips, f"%{cmd}", T.ACCENT, T.ACCENT_DIM).pack(side="left", padx=2)

        button(box, t["ui_btn_settings"], lambda: OverlaySettingsDialog(app, key), "ghost").grid(
            row=4, column=0, columnspan=3, sticky="ew", padx=20, pady=(0, 20))
        return box

    def _toggle(self, spec):
        getattr(self.app, spec["toggle"])()
        self.app.refresh_stats()

    def refresh_edit_button(self):
        t = self.app.t
        if self.app.edit_mode:
            self.move_btn.configure(text=t["ui_btn_lock"], fg_color=T.WARN, hover_color="#FCD34D",
                                    text_color="#1A1300", border_width=0)
        else:
            self.move_btn.configure(text=t["ui_btn_move"], fg_color="transparent", hover_color=T.HOVER,
                                    text_color=T.TEXT, border_width=1, border_color=T.BORDER)

    def refresh(self):
        self.refresh_edit_button()
