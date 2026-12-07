"""Ventanas emergentes: editor de comandos, ajustes de overlays y listas de protección."""

import os
import re
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from mirage.commands.registry import (ACTION_CMD, ACTION_POPUP, ACTION_PS, ACTION_URL,
                                      DANGEROUS_ACTIONS, ROLE_KEYS, action_i18n_key,
                                      normalize_action)
from mirage.constants import ICON_FILE
from mirage.protections import MotorProtecciones
from mirage.ui import theme as T
from mirage.ui.components import button, entry, label, segmented, slider, switch
from mirage.ui.rows import CommandRow
from mirage.ui.specs import OVERLAY_SPECS


class Dialog(ctk.CTkToplevel):
    """Ventana modal centrada sobre la principal."""

    def __init__(self, app, title, width, height):
        super().__init__(app.root, fg_color=T.BG)
        self.app = app
        self.title(title)
        self.resizable(False, False)
        x = app.root.winfo_rootx() + (app.root.winfo_width() - width) // 2
        y = app.root.winfo_rooty() + (app.root.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{max(0, x)}+{max(0, y)}")
        self.transient(app.root)
        self.attributes("-topmost", True)
        self._grab_tries = 0
        self.after(80, self._grab)
        self.after(300, self._set_icon)
        self.bind("<Escape>", lambda e: self.destroy())

    def _set_icon(self):
        # CTkToplevel pone su ícono por defecto tras ~200 ms; lo reemplazamos por el de Mirage.
        try:
            if self.winfo_exists() and os.path.exists(ICON_FILE):
                self.iconbitmap(ICON_FILE)
        except tk.TclError:
            pass

    def _grab(self):
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            self._grab_tries += 1
            if self._grab_tries < 20 and self.winfo_exists():
                self.after(50, self._grab)

    def footer(self):
        bar = ctk.CTkFrame(self, fg_color=T.SIDEBAR, corner_radius=0, height=68)
        bar.pack(side="bottom", fill="x")
        bar.pack_propagate(False)
        return bar

    def section(self, parent, text, first=False):
        label(parent, text, 12, "bold", color=T.MUTED, anchor="w").pack(
            anchor="w", pady=(0 if first else 16, 6))


# ======================================================================================
# Editor de comandos (crear / editar)
# ======================================================================================
class CommandEditor(Dialog):
    HINTS = {ACTION_URL: ("ui_arg_url", "ui_hint_url"), ACTION_POPUP: ("ui_arg_popup", "ui_hint_popup"),
             ACTION_CMD: ("ui_arg_cmd", "ui_hint_cmd"), ACTION_PS: ("ui_arg_ps", "ui_hint_ps")}

    def __init__(self, app, name=None, points_default=False, on_created=None):
        self.name = name
        self.on_created = on_created
        self.is_new = name is None
        self.is_builtin = (not self.is_new) and name in app.mis_comandos
        t = app.t
        cfg = {} if self.is_new else dict(app.command_cfg(name))
        title = t["ui_ed_title_new"] if self.is_new else t["ui_ed_title_edit"].format(cmd=name)
        super().__init__(app, title, 540, 500 if self.is_builtin else 700)

        # Pie con botones (se crea primero para que quede abajo)
        bar = self.footer()
        if not self.is_new and not self.is_builtin:
            button(bar, t["ui_ed_delete"], self._delete, "danger_ghost", width=90).pack(side="left", padx=(22, 4), pady=16)
            button(bar, t["ui_ed_export"], lambda: app.export_custom_command(self.name), "ghost",
                   width=90).pack(side="left", padx=4, pady=16)
        button(bar, t["ui_ed_save"] if not self.is_new else t["ui_ed_create"], self._save,
               "primary", width=150).pack(side="right", padx=(6, 22), pady=16)
        button(bar, t["ui_ed_cancel"], self.destroy, "ghost", width=90).pack(side="right", pady=16)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(24, 0))

        label(body, title, 22, "bold", anchor="w").pack(anchor="w", pady=(0, 14))

        if self.is_builtin:
            label(body, app.command_desc(name), 13, color=T.TEXT, anchor="w", justify="left",
                  wraplength=480).pack(anchor="w")
            label(body, t["ui_ed_builtin_note"], 12, color=T.MUTED, anchor="w", justify="left",
                  wraplength=480).pack(anchor="w", pady=(6, 0))
        else:
            self._build_name_and_action(body, cfg)

        self.section(body, t["ui_ed_who"])
        self.role_var = tk.StringVar(value=app.role_label(cfg.get("role", "all")))
        segmented(body, [app.role_label(k) for k in ROLE_KEYS], variable=self.role_var).pack(fill="x")

        self.section(body, t["ui_ed_cd"])
        cd = int(cfg.get("cooldown", 10 if self.is_new else 0))
        top = max(120, cd)
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x")
        self.cd_label = label(row, t["ui_ed_cd_val"].format(n=cd), 13, "bold", color=T.ACCENT, width=64, anchor="e")
        self.cd_label.pack(side="right")
        self.cd_slider = slider(row, 0, top, command=self._on_cd)
        self.cd_slider.set(cd)
        self.cd_slider.pack(side="left", fill="x", expand=True, padx=(0, 12))

        self.section(body, t["ui_ed_points_title"])
        prow = ctk.CTkFrame(body, fg_color="transparent")
        prow.pack(fill="x")
        self.pts_var = tk.BooleanVar(value=bool(cfg.get("points_only", points_default and self.is_new)))
        switch(prow, self.pts_var).pack(side="left")
        label(prow, t["ui_ed_points"], 13, anchor="w").pack(side="left", padx=8)

        self.err = label(body, "", 12, color=T.DANGER, anchor="w", justify="left", wraplength=480)
        self.err.pack(anchor="w", pady=(14, 0))

    # -- construcción de partes ------------------------------------------------------
    def _build_name_and_action(self, body, cfg):
        app, t = self.app, self.app.t
        self.section(body, t["ui_ed_name"], first=True)
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x")
        label(row, "%", 20, "bold", color=T.ACCENT).pack(side="left", padx=(0, 8))
        self.name_var = tk.StringVar(value=self.name or "")
        self.name_entry = entry(row, textvariable=self.name_var, width=240)
        self.name_entry.pack(side="left")
        if not self.is_new:
            self.name_entry.configure(state="disabled")
        label(body, t["ui_ed_name_hint"], 11, color=T.FAINT, anchor="w").pack(anchor="w", pady=(4, 0))

        self.section(body, t["ui_ed_what"])
        current = normalize_action(cfg.get("action", ACTION_URL))
        actions = [a for a in (ACTION_URL, ACTION_POPUP, ACTION_CMD, ACTION_PS)
                   if app.advanced_mode or a not in DANGEROUS_ACTIONS or a == current]
        self.action_by_label = {t[action_i18n_key(a)]: a for a in actions}
        self.action_var = tk.StringVar(value=t[action_i18n_key(current)])
        segmented(body, list(self.action_by_label), variable=self.action_var,
                  command=lambda v: self._on_action()).pack(fill="x")

        self.arg_title = label(body, "", 12, "bold", color=T.MUTED, anchor="w")
        self.arg_title.pack(anchor="w", pady=(16, 6))
        self.arg_var = tk.StringVar(value=cfg.get("args", ""))
        entry(body, textvariable=self.arg_var).pack(fill="x")
        self.arg_hint = label(body, "", 11, color=T.FAINT, anchor="w", justify="left", wraplength=480)
        self.arg_hint.pack(anchor="w", pady=(4, 0))
        self.danger_note = label(body, t["ui_ed_danger_note"], 11, color=T.DANGER, anchor="w",
                                 justify="left", wraplength=480)
        self._on_action()

    def _on_action(self):
        action = self.action_by_label.get(self.action_var.get(), ACTION_URL)
        title_key, hint_key = self.HINTS[action]
        self.arg_title.configure(text=self.app.t[title_key])
        self.arg_hint.configure(text=self.app.t[hint_key])
        if action in DANGEROUS_ACTIONS:
            self.danger_note.pack(anchor="w", pady=(8, 0), after=self.arg_hint)
        else:
            self.danger_note.pack_forget()

    def _on_cd(self, value):
        self.cd_label.configure(text=self.app.t["ui_ed_cd_val"].format(n=int(round(value))))

    # -- acciones --------------------------------------------------------------------
    def _fail(self, text):
        self.err.configure(text=text)

    def _save(self):
        app, t = self.app, self.app.t
        role = app.role_key_from_label(self.role_var.get())
        cooldown = int(round(self.cd_slider.get()))
        points = bool(self.pts_var.get())
        toast = t["ui_toast_saved"]

        if self.is_builtin:
            app.mis_comandos[self.name].update(role=role, cooldown=cooldown, points_only=points)
        else:
            action = self.action_by_label[self.action_var.get()]
            args = self.arg_var.get().strip()
            if self.is_new:
                nombre = self.name_var.get().strip().lower().lstrip("%")
                if not nombre or not re.match(r"^[a-z0-9_-]+$", nombre):
                    return self._fail(t["custom_err_name"])
                if nombre in app.mis_comandos or nombre in app.custom_commands:
                    return self._fail(t["custom_err_dup"])
            else:
                nombre = self.name
            if not args:
                return self._fail(t["custom_err_args"])

            danger = action in DANGEROUS_ACTIONS
            data = {"action": action, "args": args, "role": role, "cooldown": cooldown,
                    "danger": danger, "points_only": points}
            if self.is_new:
                data["enabled"] = True
                app.custom_commands[nombre] = data
                app.vars[nombre] = tk.BooleanVar(value=not danger)
                app.last_used[nombre] = 0.0
                toast = t["ui_toast_created_off" if danger else "ui_toast_created"].format(cmd=nombre)
            else:
                app.custom_commands[nombre].update(data)
                if danger and not app.command_is_danger(nombre):
                    app.vars[nombre].set(False)

        app.guardar_config()
        self.destroy()
        app.refresh_ui()
        app.toast(toast)
        if self.is_new and self.on_created:
            self.on_created(nombre)

    def _delete(self):
        app, t = self.app, self.app.t
        if not messagebox.askyesno(t["ui_ed_delete"], t["ui_ed_confirm_delete"].format(cmd=self.name), parent=self):
            return
        app.custom_commands.pop(self.name, None)
        app.vars.pop(self.name, None)
        app.last_used.pop(self.name, None)
        app.reward_bindings = {k: v for k, v in app.reward_bindings.items() if v != self.name}
        app.guardar_config()
        self.destroy()
        app.refresh_ui()
        app.toast(t["ui_toast_deleted"].format(cmd=self.name), "warn")


# ======================================================================================
# Ajustes de cada overlay
# ======================================================================================
class OverlaySettingsDialog(Dialog):
    def __init__(self, app, key):
        spec = OVERLAY_SPECS[key]
        t = app.t
        name = t[spec["title"]]
        height = {"counter": 470, "heart": 390, "hype": 500, "mascot": 440}[key]
        super().__init__(app, t["ui_ovs_title"].format(name=name), 560, height)
        self.key = key

        bar = self.footer()
        button(bar, t["ui_ovs_done"], self._done, "primary", width=130).pack(side="right", padx=22, pady=16)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(24, 0))
        label(body, f"{spec['icon']}  {name}", 22, "bold", anchor="w").pack(anchor="w", pady=(0, 14))

        if key == "counter":
            self.section(body, t["ui_ovs_icon"], first=True)
            entry(body, textvariable=app.cfg_counter_icon, width=120).pack(anchor="w")
            label(body, t["ui_ovs_icon_hint"], 11, color=T.FAINT).pack(anchor="w", pady=(4, 0))
        elif key == "heart":
            self.section(body, t["ui_ovs_shake"], first=True)
            switch(body, app.cfg_heart_move).pack(anchor="w")
        elif key == "hype":
            self._slider_row(body, t["ui_ovs_boost"], app.cfg_hype_boost, 1, 100, 1, "{n}%", first=True)
            self._slider_row(body, t["ui_ovs_decay"], app.cfg_hype_decay, 500, 10000, 100, "{n} ms")
        elif key == "mascot":
            self._slider_row(body, t["ui_ovs_mdecay"], app.cfg_mascot_decay, 500, 20000, 500, "{n} ms", first=True)

        self.section(body, t["ui_ovs_cmds"])
        for name_cmd in spec["commands"]:
            CommandRow(body, app, name_cmd, on_edit=lambda n: CommandEditor(app, n), wrap=190).pack(fill="x", pady=3)

    def _slider_row(self, parent, text, var, lo, hi, step, fmt, first=False):
        self.section(parent, text, first=first)
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x")
        value = label(row, fmt.format(n=var.get()), 13, "bold", color=T.ACCENT, width=84, anchor="e")
        value.pack(side="right")

        def on_change(v):
            n = int(round(v / step) * step)
            var.set(n)
            value.configure(text=fmt.format(n=n))

        sl = slider(row, lo, hi, on_change, steps=max(1, (hi - lo) // step))
        sl.set(min(hi, max(lo, var.get())))
        sl.pack(side="left", fill="x", expand=True, padx=(0, 12))

    def _done(self):
        app = self.app
        if self.key == "counter":
            lbl = getattr(app, "lbl_counter", None)
            if lbl is not None and app.counter_win and app.counter_win.winfo_exists():
                lbl.config(text=f"{app.cfg_counter_icon.get()} {app.counter_val}")
        app.guardar_config()
        self.destroy()
        app.toast(app.t["ui_toast_saved"])


# ======================================================================================
# Listas de bloqueo (modo avanzado de seguridad)
# ======================================================================================
class ProtectionsDialog(Dialog):
    LISTS = [("cmd", "ui_pt_cmd"), ("cmd_chars", "ui_pt_cmd_chars"), ("powershell", "ui_pt_ps"),
             ("ps_chars", "ui_pt_ps_chars"), ("links", "ui_pt_links")]

    def __init__(self, app):
        t = app.t
        super().__init__(app, t["ui_pt_title"], 620, 560)
        self.listboxes = {}

        bar = self.footer()
        button(bar, t["ui_btn_save"], self._save, "primary", width=130).pack(side="right", padx=22, pady=16)
        button(bar, t["ui_btn_reset"], self._reset, "danger_ghost", width=150).pack(side="left", padx=22, pady=16)

        label(self, t["ui_pt_title"], 22, "bold", anchor="w").pack(anchor="w", padx=28, pady=(24, 2))
        label(self, t["ui_pt_info"], 12, color=T.MUTED, anchor="w").pack(anchor="w", padx=28, pady=(0, 12))

        tabs = ctk.CTkTabview(self, fg_color=T.CARD, border_width=1, border_color=T.BORDER,
                              segmented_button_fg_color=T.CARD_ALT, segmented_button_selected_color=T.ACCENT_SOLID,
                              segmented_button_selected_hover_color="#06B6D4",
                              segmented_button_unselected_color=T.HOVER,
                              segmented_button_unselected_hover_color=T.HOVER_STRONG, text_color="#FFFFFF")
        tabs.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        for key, title_key in self.LISTS:
            self._build_list(tabs.add(t[title_key]), key)

    def _build_list(self, tab, key):
        t = self.app.t
        wrap = ctk.CTkFrame(tab, fg_color="transparent")
        wrap.pack(fill="both", expand=True)
        lb = tk.Listbox(wrap, bg=T.CARD_ALT, fg=T.TEXT, selectbackground=T.ACCENT_SOLID, selectforeground="white",
                        font=("Consolas", 11), bd=0, highlightthickness=0, relief="flat", exportselection=False)
        sb = ctk.CTkScrollbar(wrap, command=lb.yview)
        lb.configure(yscrollcommand=sb.set)
        lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for item in self.app.protecciones.listas[key]:
            lb.insert(tk.END, item)
        self.listboxes[key] = lb

        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", pady=(10, 0))
        var = tk.StringVar()
        e = entry(row, textvariable=var, placeholder_text=t["ui_pt_add_ph"])
        e.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def add(event=None):
            value = var.get().strip()
            if value and value not in self.app.protecciones.listas[key]:
                self.app.protecciones.listas[key].append(value)
                lb.insert(tk.END, value)
                var.set("")

        def remove():
            sel = lb.curselection()
            if not sel:
                return
            value = lb.get(sel[0])
            if value in self.app.protecciones.listas[key]:
                self.app.protecciones.listas[key].remove(value)
            lb.delete(sel[0])

        e.bind("<Return>", add)
        button(row, t["ui_btn_add"], add, "subtle", width=90).pack(side="left", padx=(0, 6))
        button(row, t["ui_btn_remove"], remove, "danger_ghost", width=150).pack(side="left")

    def _reset(self):
        t = self.app.t
        if not messagebox.askyesno(t["ui_btn_reset"], t["ui_pt_reset_confirm"], parent=self):
            return
        self.app.protecciones.listas = {k: list(v) for k, v in MotorProtecciones.DEFAULTS.items()}
        for key, lb in self.listboxes.items():
            lb.delete(0, tk.END)
            for item in self.app.protecciones.listas[key]:
                lb.insert(tk.END, item)

    def _save(self):
        self.app.guardar_config()
        self.destroy()
        self.app.toast(self.app.t["ui_toast_saved"])
