"""Asistente para configurar una recompensa de puntos del canal paso a paso."""

import tkinter as tk

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import badge, button, card, label, switch
from mirage.ui.dialogs import CommandEditor, Dialog


class RewardWizard(Dialog):
    POLL_MS = 1000

    def __init__(self, app):
        t = app.t
        super().__init__(app, t["ui_rww_title"], 600, 640)
        self._ids = {}  # texto del menú -> id de recompensa
        self._seen = set(self._pending())

        bar = self.footer()
        self.link_btn = button(bar, t["ui_rw_link"], self._link, "primary", width=150)
        self.link_btn.pack(side="right", padx=(6, 22), pady=16)
        button(bar, t["ui_ed_cancel"], self.destroy, "ghost", width=90).pack(side="right", pady=16)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(22, 0))
        label(body, "💎  " + t["ui_rww_title"], 22, "bold", anchor="w").pack(anchor="w")
        label(body, t["ui_rww_intro"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=540).pack(anchor="w", pady=(4, 14))

        # --- Paso 1: crear la recompensa en Twitch --------------------------------
        box = self._step(body, 1, t["ui_rww_s1_title"])
        label(box, t["ui_rww_s1_body"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=500).pack(anchor="w", pady=(0, 2))

        # --- Paso 2: qué comando dispara -------------------------------------------
        box = self._step(body, 2, t["ui_rww_s2_title"])
        label(box, t["ui_rww_s2_body"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=500).pack(anchor="w", pady=(0, 8))
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x")
        self.cmd_var = tk.StringVar(value=t["ui_rw_pick"])
        self.cmd_menu = self._menu(row, [], self.cmd_var, 230)
        self.cmd_menu.pack(side="left")
        button(row, t["ui_rww_new_cmd"], self._new_command, "ghost", width=170, height=34).pack(
            side="left", padx=10)
        self._fill_commands()
        prow = ctk.CTkFrame(box, fg_color="transparent")
        prow.pack(fill="x", pady=(10, 0))
        self.only_var = tk.BooleanVar(value=True)
        switch(prow, self.only_var).pack(side="left")
        label(prow, t["ui_rww_only"], 12, anchor="w", justify="left", wraplength=420).pack(
            side="left", padx=8)

        # --- Paso 3: detectar el canje ----------------------------------------------
        box = self._step(body, 3, t["ui_rww_s3_title"])
        label(box, t["ui_rww_s3_body"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=500).pack(anchor="w", pady=(0, 8))
        self.rw_var = tk.StringVar(value="")
        self.rw_menu = self._menu(box, [], self.rw_var, 230)
        self.rw_menu.pack(anchor="w")
        self.status = label(box, "", 12, color=T.WARN, anchor="w", justify="left", wraplength=500)
        self.status.pack(anchor="w", pady=(8, 0))

        self.err = label(body, "", 12, color=T.DANGER, anchor="w", justify="left", wraplength=540)
        self.err.pack(anchor="w", pady=(10, 0))

        self._poll()

    # -- piezas ----------------------------------------------------------------------
    def _step(self, parent, number, title):
        wrap = card(parent, corner_radius=12)
        wrap.pack(fill="x", pady=(0, 10))
        head = ctk.CTkFrame(wrap, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(12, 6))
        badge(head, str(number), 26, T.ACCENT, T.ACCENT_DIM, 12).pack(side="left")
        label(head, title, 14, "bold", anchor="w").pack(side="left", padx=10)
        inner = ctk.CTkFrame(wrap, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=(0, 14))
        return inner

    def _menu(self, parent, values, var, width):
        return ctk.CTkOptionMenu(parent, values=values or [" "], variable=var, width=width, height=34,
                                 corner_radius=10, font=T.font(12), dropdown_font=T.font(12),
                                 fg_color=T.HOVER, button_color=T.HOVER_STRONG,
                                 button_hover_color=T.ACCENT_SOLID, dropdown_fg_color=T.CARD,
                                 dropdown_hover_color=T.HOVER, text_color=T.TEXT)

    def _commands(self):
        app = self.app
        return [n for n in app.all_command_names()
                if app.advanced_mode or not app.command_is_danger(n)]

    def _fill_commands(self, select=None):
        names = [f"%{n}" for n in self._commands()]
        self.cmd_menu.configure(values=names or [" "])
        if select and f"%{select}" in names:
            self.cmd_var.set(f"%{select}")

    def _new_command(self):
        def created(name):
            if self.winfo_exists():
                self._fill_commands(select=name)
        CommandEditor(self.app, points_default=True, on_created=created)

    def _pending(self):
        app = self.app
        return [r for r in app.captured_rewards if r not in app.reward_bindings]

    def _poll(self):
        if not self.winfo_exists():
            return
        t = self.app.t
        pending = self._pending()
        self._ids = {f"ID {r[:8]}…": r for r in pending}
        labels = list(self._ids)
        if labels:
            self.rw_menu.configure(values=labels, state="normal")
            new = [r for r in pending if r not in self._seen]
            if new:
                self._seen.update(new)
                self.rw_var.set(f"ID {new[-1][:8]}…")
            elif self.rw_var.get() not in self._ids:
                self.rw_var.set(labels[0])
            self.status.configure(text=t["ui_rww_detected"], text_color=T.SAFE)
        else:
            self.rw_menu.configure(values=[" "], state="disabled")
            self.rw_var.set(t["ui_rww_waiting_short"])
            self.status.configure(text=t["ui_rww_waiting"], text_color=T.WARN)
        self.after(self.POLL_MS, self._poll)

    # -- acción ----------------------------------------------------------------------
    def _link(self):
        app, t = self.app, self.app.t
        picked = self.cmd_var.get()
        if not picked.startswith("%"):
            self.err.configure(text=t["ui_rw_need_cmd"])
            return
        reward_id = self._ids.get(self.rw_var.get())
        if not reward_id:
            self.err.configure(text=t["ui_rww_need_reward"])
            return
        cmd = picked[1:]
        app.reward_bindings[reward_id] = cmd
        if self.only_var.get():
            app.command_cfg(cmd)["points_only"] = True
        app.guardar_config()
        self.destroy()
        app.refresh_ui()
        app.toast(t["ui_rw_linked_toast"].format(cmd=cmd))
