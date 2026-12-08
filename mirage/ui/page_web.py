"""Pantalla del panel web: encender el túnel, compartir el link, acceso y terminal opcional."""

import os
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import button, card, chip, entry, label, page_header, segmented, switch
from mirage.ui.dialogs import Dialog
from mirage.web import tunnel as tun

SHELLS = ("PowerShell", "CMD")
TERM_MODES = ("free", "list")



def _short_path(path):
    """Muestra la carpeta personal como ~ para no exponer el usuario de Windows si la app sale en stream."""
    home = os.path.expanduser("~")
    if path and os.path.normcase(path).startswith(os.path.normcase(home)):
        return "~" + path[len(home):]
    return path

class WebPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent", scrollbar_button_color=T.HOVER,
                         scrollbar_button_hover_color=T.HOVER_STRONG)
        self.app = app
        t = app.t
        cfg = app.web_cfg
        self.grid_columnconfigure(0, weight=1)

        header = page_header(self, t["ui_web_title"], t["ui_web_sub"])
        header.pack(fill="x", pady=(0, 16))
        chip(header.actions, t["ui_rw_beta"], T.WARN, T.WARN_DIM).pack(side="left")

        # --- Instalación (solo si falta cloudflared) ---------------------------------------
        self.setup = card(self, border_color=T.ACCENT_SOLID)
        label(self.setup, "🧩  " + t["ui_web_setup_title"], 18, "bold", anchor="w").pack(
            anchor="w", padx=26, pady=(24, 6))
        label(self.setup, t["ui_web_setup_body"], 13, color=T.MUTED, anchor="w", justify="left",
              wraplength=640).pack(anchor="w", padx=26)
        self.setup_btn = button(self.setup, t["ui_web_setup_btn"], self._install, "primary", height=46,
                                font=T.font(15, "bold"), text_color_disabled=T.ON_ACCENT)
        self.setup_btn.pack(fill="x", padx=26, pady=(20, 10))
        self.setup_bar = ctk.CTkProgressBar(self.setup, height=12, corner_radius=6, progress_color=T.ACCENT,
                                            fg_color=T.HOVER)
        self.setup_bar.set(0)
        self.setup_lbl = label(self.setup, "", 12, color=T.MUTED, anchor="w")
        label(self.setup, "🔒  " + t["ui_web_setup_note"], 11, color=T.FAINT, anchor="w", justify="left",
              wraplength=640).pack(side="bottom", anchor="w", padx=26, pady=(6, 22))
        self._installing = False

        # Todo lo demás vive en `body`, que se oculta mientras falte instalar.
        self.body = ctk.CTkFrame(self, fg_color="transparent")

        # --- Estado y link ---------------------------------------------------------------
        box = card(self.body)
        box.pack(fill="x", pady=(0, 16))
        top = ctk.CTkFrame(box, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 6))
        self.st_dot = label(top, "●", 18, color=T.FAINT)
        self.st_dot.pack(side="left", padx=(0, 10))
        texts = ctk.CTkFrame(top, fg_color="transparent")
        texts.pack(side="left", fill="x", expand=True)
        self.st_title = label(texts, "", 16, "bold", anchor="w")
        self.st_title.pack(anchor="w")
        self.st_sub = label(texts, "", 12, color=T.MUTED, anchor="w", justify="left", wraplength=470)
        self.st_sub.pack(anchor="w")
        self.main_btn = button(top, "", self._toggle, "primary", width=170, height=40)
        self.main_btn.pack(side="right")

        self.link_row = ctk.CTkFrame(box, fg_color="transparent")
        self.link_var = tk.StringVar()
        self.link_entry = entry(self.link_row, textvariable=self.link_var, state="readonly", font=T.mono(13))
        self.link_entry.pack(side="left", fill="x", expand=True)
        for text_key, cmd in (("ui_web_copy", self._copy), ("ui_web_open", self._open),
                              ("ui_web_announce", self._announce)):
            button(self.link_row, t[text_key], cmd, "ghost", width=96).pack(side="left", padx=(8, 0))

        label(box, "🔒  " + t["ui_web_privacy"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=680).pack(anchor="w", padx=22, pady=(10, 18))

        # --- Cómo entran ------------------------------------------------------------------
        info = card(self.body, fg_color=T.CARD_ALT)
        info.pack(fill="x", pady=(0, 16))
        label(info, t["ui_web_how_title"], 14, "bold", anchor="w").pack(anchor="w", padx=22, pady=(16, 4))
        label(info, t["ui_web_how"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=680).pack(anchor="w", padx=22, pady=(0, 16))

        # --- Acceso -----------------------------------------------------------------------
        box = self._group(t["ui_web_access"])
        def pw_controls(parent):
            right = ctk.CTkFrame(parent, fg_color="transparent")
            # Sin textvariable: CTkEntry no muestra el placeholder si tiene una variable asociada.
            e = entry(right, show="•", width=180, placeholder_text=t["ui_web_pw_ph"])
            if cfg.get("password"):
                e.insert(0, cfg["password"])
            self.pw_entry = e
            e.pack(side="left")
            e.bind("<Return>", lambda ev: self._save_pw())
            button(right, t["ui_btn_save"], self._save_pw, "ghost", width=90).pack(side="left", padx=(8, 0))
            return right

        self._row(box, t["ui_web_pw"], t["ui_web_pw_sub"], pw_controls)
        self.announce_var = tk.BooleanVar(value=bool(cfg.get("announce", True)))
        self._row(box, t["ui_web_auto"], t["ui_web_auto_sub"],
                  lambda p: switch(p, self.announce_var, command=lambda: self._set("announce", self.announce_var.get())))
        self.danger_var = tk.BooleanVar(value=bool(cfg.get("show_danger", False)))
        self._row(box, t["ui_web_danger"], t["ui_web_danger_sub"],
                  lambda p: switch(p, self.danger_var, command=self._on_danger), last=True)

        # --- Terminal ---------------------------------------------------------------------
        box = card(self.body, border_color=T.DANGER_BORDER)
        box.pack(fill="x", pady=(0, 16))
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", padx=22, pady=(16, 4))
        label(head, t["ui_web_term"], 15, "bold").pack(side="left")
        chip(head, t["ui_web_term_chip"], T.DANGER, T.DANGER_DIM).pack(side="left", padx=10)
        self.term_var = tk.BooleanVar(value=app.web_terminal_on)
        switch(head, self.term_var, command=self._on_terminal).pack(side="right")

        warn = ctk.CTkFrame(box, fg_color=T.DANGER_DIM, corner_radius=10)
        warn.pack(fill="x", padx=22, pady=(6, 10))
        label(warn, t["ui_web_term_warn"], 12, color="#FECDD3", anchor="w", justify="left",
              wraplength=650).pack(anchor="w", padx=16, pady=12)

        self.shell_var = tk.StringVar(value=cfg.get("term_shell", "PowerShell"))
        self._row(box, t["ui_web_shell"], t["ui_web_shell_sub"],
                  lambda p: segmented(p, list(SHELLS), variable=self.shell_var, command=self._on_shell))

        self._row(box, t["ui_web_who"], t["ui_web_who_hint"], lambda p: self._groups_picker(p, "term_groups"))

        self.users_var = tk.StringVar(value=cfg.get("term_users", ""))
        self._row(box, t["ui_web_users"], t["ui_web_users_sub"],
                  lambda p: self._text_field(p, self.users_var, "term_users", 260, t["ui_web_users_ph"]))

        def numbers(parent):
            right = ctk.CTkFrame(parent, fg_color="transparent")
            self.cd_var = tk.StringVar(value=str(cfg.get("term_cooldown", 5)))
            self.to_var = tk.StringVar(value=str(cfg.get("term_timeout", 30)))
            for text_key, var, key in (("ui_web_cd", self.cd_var, "term_cooldown"),
                                       ("ui_web_timeout", self.to_var, "term_timeout")):
                label(right, t[text_key], 12, color=T.MUTED).pack(side="left", padx=(10, 6))
                e = entry(right, textvariable=var, width=60, justify="center")
                e.pack(side="left")
                e.bind("<FocusOut>", lambda ev, v=var, k=key: self._save_int(v, k))
                e.bind("<Return>", lambda ev, v=var, k=key: self._save_int(v, k))
            return right

        self._row(box, t["ui_web_limits"], t["ui_web_limits_sub"], numbers)

        mode_labels = {m: t[f"ui_web_mode_{m}"] for m in TERM_MODES}
        self._mode_from_label = {v: k for k, v in mode_labels.items()}
        self.mode_var = tk.StringVar(value=mode_labels.get(cfg.get("term_mode", "free")))
        self._row(box, t["ui_web_mode"], t["ui_web_mode_sub"],
                  lambda p: segmented(p, list(mode_labels.values()), variable=self.mode_var,
                                      command=lambda v: self._set("term_mode", self._mode_from_label[v])))
        self.allowed_var = tk.StringVar(value=cfg.get("term_allowed", ""))
        self._row(box, t["ui_web_allowed"], t["ui_web_allowed_sub"],
                  lambda p: self._text_field(p, self.allowed_var, "term_allowed", 300, ""))
        self.filters_var = tk.BooleanVar(value=bool(cfg.get("term_filters", True)))
        self._row(box, t["ui_web_filters"], t["ui_web_filters_sub"],
                  lambda p: switch(p, self.filters_var, command=self._on_filters))

        actions = ctk.CTkFrame(box, fg_color="transparent")
        actions.pack(fill="x", padx=22, pady=(6, 18))
        button(actions, t["ui_web_reset"], self._reset_term, "ghost", width=170).pack(side="left")
        button(actions, "⛔  " + t["ui_web_kill"], self._emergency, "danger", width=200).pack(side="right")

        # --- Archivos ---------------------------------------------------------------------
        box = card(self.body, border_color=T.DANGER_BORDER)
        box.pack(fill="x", pady=(0, 16))
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.pack(fill="x", padx=22, pady=(16, 4))
        label(head, t["ui_web_fs"], 15, "bold").pack(side="left")
        chip(head, t["ui_web_term_chip"], T.DANGER, T.DANGER_DIM).pack(side="left", padx=10)
        self.fs_var = tk.BooleanVar(value=app.web_files_on)
        switch(head, self.fs_var, command=self._on_files).pack(side="right")

        warn = ctk.CTkFrame(box, fg_color=T.DANGER_DIM, corner_radius=10)
        warn.pack(fill="x", padx=22, pady=(6, 10))
        label(warn, t["ui_web_fs_warn"], 12, color="#FECDD3", anchor="w", justify="left",
              wraplength=650).pack(anchor="w", padx=16, pady=12)

        self._row(box, t["ui_web_who"], t["ui_web_who_hint"], lambda p: self._groups_picker(p, "fs_groups"))
        self.fs_users_var = tk.StringVar(value=cfg.get("fs_users", ""))
        self._row(box, t["ui_web_users"], t["ui_web_users_sub"],
                  lambda p: self._text_field(p, self.fs_users_var, "fs_users", 260, t["ui_web_users_ph"]))

        scope_labels = {"all": t["ui_web_fs_scope_all"], "folder": t["ui_web_fs_scope_folder"]}
        self._scope_from_label = {v: k for k, v in scope_labels.items()}
        self.fs_scope_var = tk.StringVar(value=scope_labels.get(cfg.get("fs_scope", "all")))
        self._row(box, t["ui_web_fs_scope"], t["ui_web_fs_scope_sub"],
                  lambda p: segmented(p, list(scope_labels.values()), variable=self.fs_scope_var,
                                      command=self._on_fs_scope))

        def folder_controls(parent):
            right = ctk.CTkFrame(parent, fg_color="transparent")
            self.fs_root_lbl = label(right, _short_path(cfg.get("fs_root", "")), 12, color=T.MUTED, wraplength=230, justify="right")
            self.fs_root_lbl.pack(side="left", padx=(0, 10))
            button(right, t["ui_web_fs_pick"], self._pick_root, "ghost", width=110).pack(side="left")
            return right

        self._row(box, t["ui_web_fs_root"], t["ui_web_fs_root_sub"], folder_controls)

        # Opciones avanzadas: qué puede hacer cada viewer con los archivos
        self.adv_btn = button(box, "", self._toggle_adv, "ghost", height=34)
        self.adv_btn.pack(fill="x", padx=22, pady=(8, 18))
        self.adv_box = ctk.CTkFrame(box, fg_color=T.CARD_ALT, corner_radius=12)
        label(self.adv_box, t["ui_web_fs_perms_sub"], 12, color=T.MUTED, anchor="w", justify="left",
              wraplength=640).pack(anchor="w", padx=18, pady=(14, 8))
        grid = ctk.CTkFrame(self.adv_box, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=(0, 6))
        grid.grid_columnconfigure((0, 1, 2), weight=1, uniform="perm")
        self.perm_vars = {}
        perms = cfg.get("fs_perms", {})
        for i, perm in enumerate(("preview", "download", "run", "mkdir", "upload", "delete")):
            var = tk.BooleanVar(value=bool(perms.get(perm)))
            self.perm_vars[perm] = var
            risky = perm in ("run", "delete", "upload")
            ctk.CTkCheckBox(grid, text=t[f"ui_web_perm_{perm}"], variable=var, font=T.font(13, "bold"),
                            text_color=T.DANGER if risky else T.TEXT, fg_color=T.DANGER if risky else T.ACCENT_SOLID,
                            hover_color=T.HOVER_STRONG, border_color=T.BORDER, checkbox_width=20, checkbox_height=20,
                            corner_radius=6, command=lambda p=perm: self._on_perm(p)).grid(
                row=i // 3, column=i % 3, sticky="w", padx=8, pady=7)

        lim = ctk.CTkFrame(self.adv_box, fg_color="transparent")
        lim.pack(fill="x", padx=18, pady=(4, 16))
        label(lim, t["ui_web_fs_max"], 12, color=T.MUTED).pack(side="left", padx=(0, 6))
        self.fs_max_var = tk.StringVar(value=str(cfg.get("fs_max_mb", 100)))
        e = entry(lim, textvariable=self.fs_max_var, width=64, justify="center")
        e.pack(side="left", padx=(0, 10))
        e.bind("<FocusOut>", lambda ev: self._save_int(self.fs_max_var, "fs_max_mb"))
        e.bind("<Return>", lambda ev: self._save_int(self.fs_max_var, "fs_max_mb"))
        label(lim, t["ui_web_fs_max_sub"], 11, color=T.FAINT).pack(side="left")
        self._adv_open = False
        self._toggle_adv(initial=True)

        self.refresh_status()

    # ------------------------------------------------------------------ helpers de layout
    def _group(self, title):
        box = card(self.body)
        box.pack(fill="x", pady=(0, 16))
        label(box, title, 15, "bold", anchor="w").pack(anchor="w", padx=22, pady=(16, 6))
        return box

    def _row(self, box, title, subtitle, make, last=False):
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(8, 16 if last else 8))
        text = ctk.CTkFrame(row, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        label(text, title, 14, "bold", anchor="w").pack(anchor="w")
        label(text, subtitle, 12, color=T.MUTED, anchor="w", justify="left", wraplength=330).pack(anchor="w")
        make(row).pack(side="right", padx=(12, 0))

    def _text_field(self, parent, var, key, width, placeholder):
        e = entry(parent, width=width, placeholder_text=placeholder or None)
        if var.get():
            e.insert(0, var.get())
        e.bind("<FocusOut>", lambda ev: self._set(key, e.get().strip()))
        e.bind("<Return>", lambda ev: self._set(key, e.get().strip(), toast=True))
        return e

    # ------------------------------------------------------------------ estado
    def refresh(self):
        self.refresh_status()

    def _show_setup(self, needed):
        if needed:
            self.body.pack_forget()
            if not self.setup.winfo_ismapped():
                self.setup.pack(fill="x", pady=(0, 16))
        else:
            self.setup.pack_forget()
            if not self.body.winfo_ismapped():
                self.body.pack(fill="both", expand=True)

    def refresh_status(self):
        app, t = self.app, self.app.t
        self._show_setup(self._installing or tun.find_cloudflared() is None)
        state = app.web_state
        if state == "online":
            dot, title, sub = T.SAFE, t["ui_web_st_on"], t["ui_web_st_on_sub"]
        elif state == "starting":
            dot, title, sub = T.WARN, t["ui_web_st_starting"], t["ui_web_st_starting_sub"]
        elif state == "error":
            dot, title = T.DANGER, t["ui_web_st_error"]
            sub = {"cloudflared": t["ui_web_err_cf"], "tunnel": t["ui_web_err_tunnel"]}.get(
                app.web_error, app.web_error)
        else:
            dot, title, sub = T.FAINT, t["ui_web_st_off"], t["ui_web_st_off_sub"]
        self.st_dot.configure(text_color=dot)
        self.st_title.configure(text=title)
        self.st_sub.configure(text=sub)
        running = state in ("starting", "online")
        if running:
            self.main_btn.configure(text=t["ui_web_stop"], fg_color="transparent", hover_color=T.DANGER_DIM,
                                    text_color=T.DANGER, border_width=1, border_color=T.DANGER_BORDER)
        else:
            self.main_btn.configure(text=t["ui_web_start"], fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER,
                                    text_color=T.ON_ACCENT, border_width=0)
        if state == "online" and app.web_url:
            self.link_var.set(app.web_url)
            self.link_row.pack(fill="x", padx=22, pady=(10, 0), after=self.main_btn.master)
        else:
            self.link_row.pack_forget()
        if self.term_var.get() != app.web_terminal_on:
            self.term_var.set(app.web_terminal_on)
        if hasattr(self, "fs_var") and self.fs_var.get() != app.web_files_on:
            self.fs_var.set(app.web_files_on)

    # ------------------------------------------------------------------ acciones
    def _toggle(self):
        app = self.app
        if app.web_state in ("starting", "online"):
            app.web_stop()
            return
        if app.conn_state != "connected":
            app.toast(app.t["ui_web_need_twitch"], "warn")
        app.web_start()

    def _copy(self):
        if self.app.web_url:
            self.clipboard_clear()
            self.clipboard_append(self.app.web_url)
            self.app.toast(self.app.t["ui_web_copied"])

    def _open(self):
        if self.app.web_url:
            webbrowser.open(self.app.web_url)

    def _announce(self):
        ok = self.app.web_announce()
        self.app.toast(self.app.t["ui_web_announced"] if ok else self.app.t["ui_web_need_twitch"],
                       "ok" if ok else "warn")

    def _install(self):
        """Un clic: descarga cloudflared con barra de progreso y deja el panel listo para usar."""
        if self._installing:
            return
        t = self.app.t
        self._installing = True
        self.setup_btn.configure(state="disabled", text=t["ui_web_setup_working"])
        self.setup_bar.set(0)
        self.setup_bar.pack(fill="x", padx=26, pady=(4, 6))
        self.setup_lbl.configure(text=t["ui_web_setup_start"], text_color=T.MUTED)
        self.setup_lbl.pack(anchor="w", padx=26)

        def progress(done_bytes, total_bytes):
            if total_bytes:
                frac = done_bytes / total_bytes
                text = t["ui_web_setup_progress"].format(p=int(frac * 100), d=done_bytes / 1048576,
                                                         tot=total_bytes / 1048576)
            else:  # el servidor no dijo el tamaño: barra aproximada (~60 MB)
                frac = min(0.97, done_bytes / (60 * 1048576))
                text = t["ui_web_setup_progress_nosize"].format(d=done_bytes / 1048576)
            self.after(0, lambda: (self.setup_bar.set(frac), self.setup_lbl.configure(text=text)))

        def work():
            try:
                tun.download_cloudflared(progress)
                self.after(0, done, None)
            except Exception as e:
                self.after(0, done, str(e))

        def done(err):
            self._installing = False
            if not self.winfo_exists():
                return
            if err:
                self.setup_btn.configure(state="normal", text=t["ui_web_setup_retry"])
                self.setup_lbl.configure(text=t["ui_web_dl_fail"].format(e=err), text_color=T.DANGER)
                return
            self.setup_bar.set(1)
            self.setup_bar.pack_forget()
            self.setup_lbl.pack_forget()
            self.setup_btn.configure(state="normal", text=t["ui_web_setup_btn"])
            self.app.toast(t["ui_web_dl_ok"])
            if self.app.web_state == "error":
                self.app.web_state, self.app.web_error = "off", ""
            self.refresh_status()

        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------------ ajustes
    def _set(self, key, value, toast=False):
        app = self.app
        if app.web_cfg.get(key) == value:
            return
        app.web_cfg[key] = value
        app.guardar_config()
        if app.web_terminal:
            app.web_set_terminal(app.web_terminal_on, quiet=True)
        if toast:
            app.toast(app.t["ui_web_saved"])

    def _save_pw(self):
        self._set("password", self.pw_entry.get().strip())
        self.app.toast(self.app.t["ui_web_saved"])

    def _save_int(self, var, key):
        try:
            value = max(0, min(3600, int(var.get().strip())))
        except ValueError:
            value = self.app.web_cfg.get(key, 0)
        var.set(str(value))
        self._set(key, value)

    def _on_danger(self):
        t = self.app.t
        if self.danger_var.get() and not messagebox.askyesno(t["ui_web_danger"], t["ui_web_danger_confirm"], parent=self):
            self.danger_var.set(False)
            return
        self._set("show_danger", bool(self.danger_var.get()))

    def _on_shell(self, value):
        self._set("term_shell", value)

    def _groups_picker(self, parent, key):
        """Casillas para marcar varios grupos a la vez (Mods, VIPs, Subs, Todos)."""
        t = self.app.t
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        current = set(self.app.web_cfg.get(key) or [])
        boxes = {}

        def changed(group):
            var = boxes[group]
            if group == "all" and var.get():
                what = t["ui_web_term"] if key.startswith("term") else t["ui_web_fs"]
                msg = t["ui_web_all_confirm"] if key.startswith("term") else t["ui_web_fs_all_confirm"]
                if not messagebox.askyesno(what, msg, parent=self):
                    var.set(False)
                    return
            self._set(key, [g for g in ("mod", "vip", "sub", "all") if boxes[g].get()])

        for group in ("mod", "vip", "sub", "all"):
            var = tk.BooleanVar(value=group in current)
            boxes[group] = var
            danger = group == "all"
            ctk.CTkCheckBox(frame, text=t[f"ui_web_grp_{group}"], variable=var, font=T.font(13, "bold"),
                            text_color=T.DANGER if danger else T.TEXT,
                            fg_color=T.DANGER if danger else T.ACCENT_SOLID, hover_color=T.HOVER_STRONG,
                            border_color=T.BORDER, checkbox_width=20, checkbox_height=20, corner_radius=6,
                            width=0, command=lambda g=group: changed(g)).pack(side="left", padx=(12, 0))
        return frame

    def _toggle_adv(self, initial=False):
        t = self.app.t
        if not initial:
            self._adv_open = not self._adv_open
        if self._adv_open:
            self.adv_box.pack(fill="x", padx=22, pady=(0, 18), after=self.adv_btn)
            self.adv_btn.pack_configure(pady=(8, 8))
        else:
            self.adv_box.pack_forget()
            self.adv_btn.pack_configure(pady=(8, 18))
        self.adv_btn.configure(text=("▾  " if self._adv_open else "▸  ") + t["ui_web_fs_adv"])

    def _on_perm(self, perm):
        t = self.app.t
        var = self.perm_vars[perm]
        if var.get() and perm in ("run", "delete"):
            if not messagebox.askyesno(t[f"ui_web_perm_{perm}"], t[f"ui_web_perm_{perm}_confirm"], parent=self):
                var.set(False)
                return
        self._set("fs_perms", {p: bool(v.get()) for p, v in self.perm_vars.items()})

    def _on_filters(self):
        t = self.app.t
        if not self.filters_var.get() and not messagebox.askyesno(t["ui_web_filters"], t["ui_filters_off_confirm"], parent=self):
            self.filters_var.set(True)
            return
        self._set("term_filters", bool(self.filters_var.get()))

    def _on_files(self):
        app, t = self.app, self.app.t
        if not self.fs_var.get():
            app.web_set_files(False)
            return
        self.fs_var.set(False)
        TerminalConsent(app, on_accept=lambda: app.web_set_files(True),
                        title=t["ui_web_fs"], heading=t["ui_web_fs_consent_title"],
                        body=t["ui_web_fs_consent_body"], ok_text=t["ui_web_fs_consent_ok"])

    def _on_fs_scope(self, value):
        self._set("fs_scope", self._scope_from_label[value])
        self._reload_files()

    def _pick_root(self):
        from tkinter import filedialog
        path = filedialog.askdirectory(parent=self, initialdir=self.app.web_cfg.get("fs_root") or None,
                                       title=self.app.t["ui_web_fs_root"])
        if not path:
            return
        path = os.path.normpath(path)
        self.fs_root_lbl.configure(text=_short_path(path))
        self._set("fs_root", path)
        if self.app.web_cfg.get("fs_scope") != "folder":
            self.fs_scope_var.set(self.app.t["ui_web_fs_scope_folder"])
            self._set("fs_scope", "folder")
        self._reload_files()

    def _reload_files(self):
        """Aplica el cambio de carpeta al momento si los archivos web ya están encendidos."""
        if self.app.web_files_on:
            self.app.web_set_files(True, quiet=True)

    def _on_terminal(self):
        app = self.app
        if not self.term_var.get():
            app.web_set_terminal(False)
            return
        self.term_var.set(False)
        TerminalConsent(app, on_accept=lambda: app.web_set_terminal(True))

    def _reset_term(self):
        if self.app.web_terminal:
            self.app.web_terminal.reset()
        self.app.toast(self.app.t["ui_web_reset_done"])

    def _emergency(self):
        self.app.web_emergency_stop()
        self.app.toast(self.app.t["ui_web_killed"], "warn")


class TerminalConsent(Dialog):
    """Hay que escribir la palabra de confirmación para encender la terminal o los archivos web."""

    def __init__(self, app, on_accept, title=None, heading=None, body=None, ok_text=None):
        t = app.t
        super().__init__(app, title or t["ui_web_term"], 560, 500)
        self.on_accept = on_accept
        self.word = t["ui_web_consent_word"]
        text = body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=26, pady=(22, 0))
        label(body, "⚠  " + (heading or t["ui_web_consent_title"]), 18, "bold", color=T.DANGER,
              anchor="w").pack(anchor="w")
        label(body, text or t["ui_web_consent_body"], 13, color=T.TEXT, anchor="w", justify="left",
              wraplength=500).pack(anchor="w", pady=(10, 12))
        ok_text = ok_text or t["ui_web_consent_ok"]
        label(body, t["ui_web_consent_type"].format(w=self.word), 12, "bold", color=T.MUTED,
              anchor="w").pack(anchor="w", pady=(4, 6))
        self.var = tk.StringVar()
        self.var.trace_add("write", lambda *a: self._check())
        e = entry(body, textvariable=self.var)
        e.pack(fill="x")
        e.after(150, e.focus_set)
        bar = self.footer()
        self.ok = button(bar, ok_text, self._accept, "danger", width=200, state="disabled")
        self.ok.pack(side="right", padx=20, pady=16)
        button(bar, t["ui_btn_cancel"], self.destroy, "ghost", width=110).pack(side="right", pady=16)

    def _check(self):
        self.ok.configure(state="normal" if self.var.get().strip().upper() == self.word.upper() else "disabled")

    def _accept(self):
        if self.var.get().strip().upper() != self.word.upper():
            return
        self.destroy()
        self.on_accept()
