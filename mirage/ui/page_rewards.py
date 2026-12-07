"""Pantalla de recompensas: vincular canjes de puntos del canal con comandos."""

import tkinter as tk

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import button, card, chip, label, page_header, section_title
from mirage.ui.reward_wizard import RewardWizard


class RewardsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        t = app.t
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, t["ui_rw_title"], t["ui_rw_sub"])
        header.grid(row=0, column=0, sticky="ew")
        chip(header.actions, t["ui_rw_beta"], T.WARN, T.WARN_DIM).pack(side="left", padx=(0, 10))
        button(header.actions, t["ui_rw_new"], lambda: RewardWizard(app), "primary", width=150).pack(side="left")

        info = card(self, fg_color=T.CARD_ALT)
        info.grid(row=1, column=0, sticky="ew", pady=(16, 16))
        label(info, "💎  " + t["ui_rw_how"], 13, color=T.MUTED, anchor="w", justify="left",
              wraplength=640).pack(anchor="w", padx=20, pady=16)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", scrollbar_button_color=T.HOVER,
                                             scrollbar_button_hover_color=T.HOVER_STRONG)
        self.scroll.grid(row=2, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)
        self.refresh()

    # ------------------------------------------------------------------------------
    def refresh(self):
        app, t = self.app, self.app.t
        for child in self.scroll.winfo_children():
            child.destroy()
        pending = [r for r in app.captured_rewards if r not in app.reward_bindings]
        linked = list(app.reward_bindings.items())

        self._block(t["ui_rw_pending"], len(pending), t["ui_rw_none_pending"])
        for reward_id in pending:
            self._pending_row(reward_id)
        self._block(t["ui_rw_linked"], len(linked), t["ui_rw_none_linked"], top=18)
        for reward_id, cmd in linked:
            self._linked_row(reward_id, cmd)

    def _block(self, title, count, empty_text, top=0):
        section_title(self.scroll, title, count).pack(anchor="w", pady=(top, 8))
        if not count:
            label(self.scroll, empty_text, 12, color=T.FAINT, anchor="w", justify="left",
                  wraplength=600).pack(anchor="w", pady=(0, 4))

    def _pending_row(self, reward_id):
        app, t = self.app, self.app.t
        row = card(self.scroll, corner_radius=12)
        row.pack(fill="x", pady=3)
        label(row, f"ID {reward_id[:8]}…", 13, "bold", anchor="w").pack(side="left", padx=18, pady=14)
        choice = tk.StringVar(value=t["ui_rw_pick"])
        ctk.CTkOptionMenu(row, values=[f"%{n}" for n in app.all_command_names()], variable=choice,
                          width=190, height=34, corner_radius=10, font=T.font(12), dropdown_font=T.font(12),
                          fg_color=T.HOVER, button_color=T.HOVER_STRONG, button_hover_color=T.ACCENT_SOLID,
                          dropdown_fg_color=T.CARD, dropdown_hover_color=T.HOVER,
                          text_color=T.TEXT).pack(side="left", padx=8)
        button(row, t["ui_rw_link"], lambda: self._link(reward_id, choice.get()), "primary",
               width=100, height=34).pack(side="right", padx=18)

    def _link(self, reward_id, picked):
        app, t = self.app, self.app.t
        if not picked.startswith("%"):
            app.toast(t["ui_rw_need_cmd"], "warn")
            return
        cmd = picked[1:]
        app.reward_bindings[reward_id] = cmd
        app.guardar_config()
        self.refresh()
        app.toast(t["ui_rw_linked_toast"].format(cmd=cmd))

    def _linked_row(self, reward_id, cmd):
        t = self.app.t
        row = card(self.scroll, corner_radius=12)
        row.pack(fill="x", pady=3)
        label(row, f"ID {reward_id[:8]}…", 13, anchor="w", color=T.MUTED).pack(side="left", padx=18, pady=14)
        label(row, "→", 14, color=T.FAINT).pack(side="left")
        chip(row, f"%{cmd}", T.ACCENT, T.ACCENT_DIM).pack(side="left", padx=10)
        button(row, t["ui_rw_unlink"], lambda: self._unlink(reward_id), "danger_ghost",
               width=90, height=32).pack(side="right", padx=18)

    def _unlink(self, reward_id):
        self.app.reward_bindings.pop(reward_id, None)
        self.app.guardar_config()
        self.refresh()
