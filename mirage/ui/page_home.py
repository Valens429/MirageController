"""Pantalla de inicio: conectar con Twitch, resumen y actividad en vivo."""

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import badge, button, card, label


class HomePage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        t = app.t
        for col in range(3):
            self.grid_columnconfigure(col, weight=1, uniform="home")
        self.grid_rowconfigure(2, weight=1)

        # --- Tarjeta principal de conexión ---------------------------------------
        hero = card(self)
        hero.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 16))
        hero.grid_columnconfigure(1, weight=1)
        self.hero_icon = badge(hero, "⚡", 64, T.ACCENT, T.ACCENT_DIM, 26)
        self.hero_icon.grid(row=0, column=0, rowspan=2, padx=(24, 18), pady=24)
        self.hero_title = label(hero, "", 22, "bold", anchor="w")
        self.hero_title.grid(row=0, column=1, sticky="sw", pady=(24, 0))
        self.hero_sub = label(hero, "", 13, color=T.MUTED, anchor="w", justify="left", wraplength=400)
        self.hero_sub.grid(row=1, column=1, sticky="nw", pady=(2, 24))
        self.hero_btn = button(hero, "", None, "primary", width=200, height=46, font=T.font(14, "bold"))
        self.hero_btn.grid(row=0, column=2, rowspan=2, padx=24)

        # --- Resumen -----------------------------------------------------------------
        self.stats = {}
        for i, (key, title_key) in enumerate((("active", "ui_stat_active"), ("last", "ui_stat_last"),
                                              ("ovl", "ui_stat_ovl"))):
            box = card(self)
            box.grid(row=1, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0 if i == 2 else 8), pady=(0, 16))
            label(box, t[title_key], 12, color=T.MUTED, anchor="w").pack(anchor="w", padx=20, pady=(16, 0))
            self.stats[key] = label(box, "—", 20, "bold", anchor="w")
            self.stats[key].pack(anchor="w", padx=20, pady=(2, 16))

        # --- Actividad en vivo --------------------------------------------------------
        feed_card = card(self)
        feed_card.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=(0, 8))
        label(feed_card, t["ui_feed_title"], 15, "bold", anchor="w").pack(anchor="w", padx=20, pady=(16, 8))
        self.feed = ctk.CTkTextbox(feed_card, fg_color=T.CARD_ALT, text_color=T.TEXT, font=T.mono(12),
                                   corner_radius=10, border_width=0, wrap="word", state="disabled")
        self.feed.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        # --- Cómo empezar --------------------------------------------------------------
        steps = card(self)
        steps.grid(row=2, column=2, sticky="nsew", padx=(8, 0))
        label(steps, t["ui_steps_title"], 15, "bold", anchor="w").pack(anchor="w", padx=20, pady=(16, 10))
        self.step_marks = []
        for i, key in enumerate(("ui_step_1", "ui_step_2", "ui_step_3"), start=1):
            row = ctk.CTkFrame(steps, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=6)
            mark = badge(row, str(i), 28, T.MUTED, T.HOVER, 12)
            mark.pack(side="left", anchor="n")
            label(row, t[key], 13, anchor="w", justify="left", wraplength=165).pack(
                side="left", padx=10, anchor="n")
            self.step_marks.append(mark)

        app.attach_feed(self.feed)
        self.update_connection()
        self.update_stats()

    # ------------------------------------------------------------------------------
    def _icon(self, symbol, fg, bg):
        self.hero_icon.configure(fg_color=bg)
        self.hero_icon.symbol.configure(text=symbol, text_color=fg)

    def update_connection(self):
        app, t = self.app, self.app.t
        state = app.conn_state
        name = app.channel_name or ""
        if state == "connected":
            self._icon("✓", T.SAFE, T.SAFE_DIM)
            self.hero_title.configure(text=t["ui_home_on_title"].format(name=name))
            self.hero_sub.configure(text=t["ui_home_on_sub"])
            self.hero_btn.configure(text=t["ui_btn_disconnect"], command=app.disconnect, state="normal",
                                    fg_color="transparent", hover_color=T.DANGER_DIM, text_color=T.DANGER,
                                    border_width=1, border_color=T.DANGER_BORDER)
        elif state == "authorizing":
            self._icon("…", T.WARN, T.WARN_DIM)
            self.hero_title.configure(text=t["ui_home_auth_title"])
            self.hero_sub.configure(text=t["ui_home_auth_sub"])
            self.hero_btn.configure(text=t["ui_btn_cancel"], command=app.disconnect, state="normal",
                                    fg_color="transparent", hover_color=T.HOVER, text_color=T.TEXT,
                                    border_width=1, border_color=T.BORDER)
        else:
            self._icon("⚡", T.ACCENT, T.ACCENT_DIM)
            self.hero_title.configure(text=t["ui_home_off_title"])
            self.hero_sub.configure(text=t["ui_home_off_sub"])
            self.hero_btn.configure(text=t["ui_btn_connect"], command=app.start_oauth, state="normal",
                                    fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER, text_color=T.ON_ACCENT,
                                    border_width=0)
        done = state == "connected"
        mark = self.step_marks[0]
        mark.configure(fg_color=T.SAFE_DIM if done else T.HOVER)
        mark.symbol.configure(text="✓" if done else "1", text_color=T.SAFE if done else T.MUTED)

    def update_stats(self):
        app = self.app
        active = sum(1 for var in app.vars.values() if var.get())
        overlays = sum(1 for v in (app.ovl_counter_var, app.ovl_heart_var, app.ovl_hype_var,
                                   app.ovl_mascot_var) if v.get())
        self.stats["active"].configure(text=str(active))
        self.stats["ovl"].configure(text=str(overlays))
        self.stats["last"].configure(text=app.last_action or app.t["ui_stat_none"])

    def refresh(self):
        self.update_stats()
