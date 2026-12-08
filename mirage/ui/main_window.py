"""Ventana principal: barra lateral, navegación entre pantallas, avisos y actividad en vivo."""

import datetime
import os
import platform
import subprocess
import tkinter as tk
import urllib.request
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from mirage.constants import APP_VERSION, BASE_DIR
from mirage.i18n import LANG
from mirage.ui import theme as T
from mirage.ui.components import label
from mirage.ui.page_commands import CommandsPage
from mirage.ui.page_home import HomePage
from mirage.ui.page_overlays import OverlaysPage
from mirage.ui.page_rewards import RewardsPage
from mirage.ui.page_settings import SettingsPage
from mirage.ui.page_web import WebPage

PAGES = {"home": HomePage, "commands": CommandsPage, "overlays": OverlaysPage,
         "rewards": RewardsPage, "web": WebPage, "settings": SettingsPage}
NAV = [("home", "🏠", "ui_nav_home"), ("commands", "💬", "ui_nav_commands"),
       ("overlays", "📺", "ui_nav_overlays"), ("rewards", "💎", "ui_nav_rewards"),
       ("web", "🌐", "ui_nav_web"), ("settings", "⚙️", "ui_nav_settings")]
FEED_COLORS = {"info": T.MUTED, "success": T.SAFE, "warn": T.WARN, "error": T.DANGER,
               "sys": T.ACCENT, "time": T.FAINT}


class NavItem(ctk.CTkFrame):
    """Elemento del menú lateral con el ícono en una columna de ancho fijo (siempre alineado)."""

    def __init__(self, master, icon, text, command):
        super().__init__(master, fg_color="transparent", corner_radius=10, height=44, cursor="hand2")
        self.pack_propagate(False)
        self.active = False
        self.icon = label(self, icon, 16, color=T.MUTED, width=30)
        self.icon.pack(side="left", padx=(14, 6))
        self.text = label(self, text, 14, "bold", color=T.MUTED)
        self.text.pack(side="left")
        for widget in (self, self.icon, self.text):
            widget.bind("<Button-1>", lambda e: command())
            widget.bind("<Enter>", lambda e: self._hover(True))
            widget.bind("<Leave>", lambda e: self._hover(False))

    def _hover(self, inside):
        if not self.active:
            self.configure(fg_color=T.HOVER if inside else "transparent")

    def set_active(self, active):
        self.active = active
        color = T.ACCENT if active else T.MUTED
        self.configure(fg_color=T.CARD if active else "transparent")
        self.icon.configure(text_color=color)
        self.text.configure(text_color=color)


class MainWindowMixin:
    """Arma la ventana y ofrece al motor (Twitch, comandos, overlays) los ganchos ui_*."""

    # ------------------------------------------------------------------ construcción
    def setup_ui(self, page="home"):
        ctk.set_appearance_mode("dark")
        root = self.root
        root.title("Mirage Controller")
        root.configure(fg_color=T.BG)
        root.minsize(980, 660)
        if not getattr(self, "_geometry_set", False):
            w, h = 1080, 720
            x = max(0, (root.winfo_screenwidth() - w) // 2)
            y = max(0, (root.winfo_screenheight() - h) // 2 - 20)
            root.geometry(f"{w}x{h}+{x}+{y}")
            self._geometry_set = True
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        root.attributes("-topmost", self.always_on_top_var.get())

        self.shell = ctk.CTkFrame(root, fg_color=T.BG, corner_radius=0)
        self.shell.pack(fill="both", expand=True)
        self.shell.grid_columnconfigure(1, weight=1)
        self.shell.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self.content = ctk.CTkFrame(self.shell, fg_color=T.BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=30, pady=26)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.pages = {}
        self.current_page = None
        self.show_page(page)
        self.ui_set_connection(self.conn_state)

    def _build_sidebar(self):
        t = self.t
        bar = ctk.CTkFrame(self.shell, width=232, fg_color=T.SIDEBAR, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ns")
        bar.pack_propagate(False)

        logo = ctk.CTkFrame(bar, fg_color="transparent")
        logo.pack(fill="x", padx=22, pady=(28, 26))
        label(logo, "⬡", 32, "bold", color=T.ACCENT).pack(side="left")
        names = ctk.CTkFrame(logo, fg_color="transparent")
        names.pack(side="left", padx=(10, 0))
        label(names, "Mirage", 21, "bold", anchor="w").pack(anchor="w")
        label(names, "CONTROLLER", 10, "bold", color=T.ACCENT, anchor="w").pack(anchor="w")

        self.nav_buttons = {}
        for key, icon, text_key in NAV:
            item = NavItem(bar, icon, t[text_key], lambda k=key: self.show_page(k))
            item.pack(fill="x", padx=14, pady=2)
            self.nav_buttons[key] = item

        label(bar, f"v{APP_VERSION}", 11, color=T.FAINT).pack(side="bottom", pady=(0, 16))

        pill = ctk.CTkFrame(bar, fg_color=T.CARD, corner_radius=12, border_width=1, border_color=T.BORDER,
                            cursor="hand2")
        pill.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        self.status_dot = label(pill, "●", 16, color=T.FAINT)
        self.status_dot.pack(side="left", padx=(14, 8), pady=12)
        texts = ctk.CTkFrame(pill, fg_color="transparent")
        texts.pack(side="left", fill="x", expand=True, pady=8)
        self.status_title = label(texts, "", 13, "bold", anchor="w")
        self.status_title.pack(anchor="w")
        self.status_sub = label(texts, "", 11, color=T.MUTED, anchor="w")
        self.status_sub.pack(anchor="w")
        for widget in (pill, self.status_dot, texts, self.status_title, self.status_sub):
            widget.bind("<Button-1>", lambda e: self.show_page("home"))

        # Aviso permanente mientras el panel web (y sobre todo la terminal) estén activos.
        self.web_banner = ctk.CTkFrame(bar, fg_color=T.ACCENT_DIM, corner_radius=12, cursor="hand2")
        self.web_banner_lbl = label(self.web_banner, "", 12, "bold", color=T.ACCENT, justify="left",
                                    anchor="w", wraplength=180)
        self.web_banner_lbl.pack(fill="x", padx=14, pady=10)
        for widget in (self.web_banner, self.web_banner_lbl):
            widget.bind("<Button-1>", lambda e: self.show_page("web"))
        self._web_banner_anchor = pill
        self._update_web_banner()

    def _update_web_banner(self):
        banner = getattr(self, "web_banner", None)
        if banner is None or not banner.winfo_exists():
            return
        t = self.t
        risky = [t["ui_web_banner_term"]] if self.web_terminal_on else []
        if self.web_files_on:
            risky.append(t["ui_web_banner_fs"])
        if risky and self.web_state in ("starting", "online"):
            banner.configure(fg_color=T.DANGER_DIM)
            self.web_banner_lbl.configure(text="⚠  " + "\n⚠  ".join(risky), text_color=T.DANGER)
        elif self.web_state == "online":
            banner.configure(fg_color=T.ACCENT_DIM)
            self.web_banner_lbl.configure(text="🌐  " + t["ui_web_banner_on"], text_color=T.ACCENT)
        elif self.web_state == "starting":
            banner.configure(fg_color=T.WARN_DIM)
            self.web_banner_lbl.configure(text="🌐  " + t["ui_web_st_starting"], text_color=T.WARN)
        else:
            banner.pack_forget()
            return
        if not banner.winfo_ismapped():
            banner.pack(side="bottom", fill="x", padx=14, pady=(0, 8), before=self._web_banner_anchor)

    # ------------------------------------------------------------------ navegación
    def show_page(self, key):
        if key not in self.pages:
            self.pages[key] = PAGES[key](self.content, self)
        for page in self.pages.values():
            page.grid_forget()
        self.pages[key].grid(row=0, column=0, sticky="nsew")
        self.current_page = key
        for k, item in self.nav_buttons.items():
            item.set_active(k == key)
        refresh = getattr(self.pages[key], "refresh", None)
        if refresh:
            refresh()

    def refresh_ui(self):
        for page in self.pages.values():
            if hasattr(page, "refresh"):
                page.refresh()

    def refresh_stats(self):
        home = self.pages.get("home")
        if home:
            home.update_stats()

    def set_language(self, lang):
        if lang == self.current_lang:
            return
        self.current_lang = lang
        self.t = LANG[lang]
        self.guardar_config()
        page = self.current_page

        def rebuild():
            self.shell.destroy()
            self.setup_ui(page)

        self.root.after(30, rebuild)

    def set_advanced(self, enabled):
        self.advanced_mode = bool(enabled)
        if not enabled:
            turned_off = False
            for name in self.all_command_names():
                if self.command_is_danger(name) and self.vars[name].get():
                    self.vars[name].set(False)
                    turned_off = True
            if turned_off:
                self.toast(self.t["ui_adv_off_toast"], "warn")
        self.guardar_config()
        self.refresh_ui()

    # ------------------------------------------------------------------ acciones de UI
    def on_command_toggle(self, name):
        t = self.t
        if self.command_is_danger(name) and self.vars[name].get():
            if not messagebox.askyesno(t["ui_danger_title"], t["ui_danger_confirm"].format(cmd=name)):
                self.vars[name].set(False)
                return
        self.guardar_config()
        self.refresh_stats()

    def toast(self, text, kind="ok"):
        color = {"ok": T.SAFE, "warn": T.WARN, "error": T.DANGER}.get(kind, T.SAFE)
        old = getattr(self, "_toast", None)
        if old is not None and old.winfo_exists():
            old.destroy()
        box = ctk.CTkFrame(self.shell, fg_color=T.HOVER, corner_radius=12, border_width=1, border_color=color)
        label(box, text, 13, "bold").pack(padx=20, pady=11)
        box.place(relx=0.58, rely=0.965, anchor="s")
        box.lift()
        self._toast = box
        self.root.after(2800, lambda: box.winfo_exists() and box.destroy())

    # ------------------------------------------------------------------ ganchos del motor
    def ui_set_connection(self, state):
        """state: 'disconnected' | 'authorizing' | 'connected'."""
        self.conn_state = state
        if not hasattr(self, "status_dot") or not self.status_dot.winfo_exists():
            return
        t = self.t
        dot, title, sub = {
            "disconnected": (T.FAINT, t["ui_st_off"], t["ui_st_off_sub"]),
            "authorizing": (T.WARN, t["ui_st_auth"], t["ui_st_auth_sub"]),
            "connected": (T.SAFE, t["ui_st_on"], f"@{self.channel_name or ''}"),
        }[state]
        self.status_dot.configure(text_color=dot)
        self.status_title.configure(text=title)
        self.status_sub.configure(text=sub)
        home = self.pages.get("home")
        if home:
            home.update_connection()

    def ui_command_fired(self, user, cmd):
        self.last_action = f"@{user} · %{cmd}"
        self.refresh_stats()

    def ui_rewards_changed(self):
        page = self.pages.get("rewards")
        if page:
            page.refresh()

    def ui_web_changed(self):
        try:
            self._update_web_banner()
            page = self.pages.get("web")
            if page and page.winfo_exists():
                page.refresh_status()
        except (tk.TclError, AttributeError):
            pass

    def ui_edit_mode_changed(self):
        page = self.pages.get("overlays")
        if page:
            page.refresh_edit_button()

    # ------------------------------------------------------------------ actividad en vivo
    def attach_feed(self, box):
        self.feed_box = box
        for tag, color in FEED_COLORS.items():
            box.tag_config(tag, foreground=color)
        if not self._log_history:
            box.configure(state="normal")
            box.insert("end", self.t["ui_feed_empty"] + "\n", "time")
            box.configure(state="disabled")
        for entry in self._log_history:
            self._feed_write(*entry)

    def _feed_write(self, hora, mensaje, nivel):
        box = getattr(self, "feed_box", None)
        try:
            if box is None or not box.winfo_exists():
                return
            box.configure(state="normal")
            if self._feed_has_placeholder:
                box.delete("1.0", "end")
                self._feed_has_placeholder = False
            box.insert("end", f"{hora}  ", "time")
            box.insert("end", mensaje + "\n", nivel)
            box.see("end")
            if int(box.index("end-1c").split(".")[0]) > 300:
                box.delete("1.0", "2.0")
            box.configure(state="disabled")
        except tk.TclError:
            pass

    def log_sys(self, mensaje, nivel="info"):
        hora = datetime.datetime.now().strftime("%H:%M:%S")

        def escribir():
            self._log_history.append((hora, mensaje, nivel))
            del self._log_history[:-300]
            self._feed_write(hora, mensaje, nivel)

        self.root.after(0, escribir)

    # ------------------------------------------------------------------ utilidades
    def toggle_always_on_top(self):
        self.root.attributes("-topmost", self.always_on_top_var.get())
        self.guardar_config()

    def open_web_manual(self, *args):
        try:
            ruta = os.path.join(BASE_DIR, "Manual Controller.html")
            if not os.path.exists(ruta):
                ruta = os.path.join(BASE_DIR, "Manual Pro.html")  # nombre anterior
            ruta = os.path.abspath(ruta)
            webbrowser.open("file:" + urllib.request.pathname2url(ruta))
        except Exception as e:
            self.log_sys(f"No se pudo abrir el manual: {e}", "error")

    def abrir_carpeta_guardado(self):
        try:
            if platform.system() == "Windows":
                subprocess.Popen(f'explorer "{BASE_DIR}"')
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", BASE_DIR])
            else:
                subprocess.Popen(["xdg-open", BASE_DIR])
        except Exception as e:
            self.log_sys(f"No se pudo abrir carpeta: {e}", "error")
