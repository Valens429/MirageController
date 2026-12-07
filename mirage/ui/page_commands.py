"""Pantalla de comandos: lista simple con interruptores, buscador y creación guiada."""

import customtkinter as ctk

from mirage.ui import theme as T
from mirage.ui.components import button, card, entry, label, page_header, section_title
from mirage.ui.dialogs import CommandEditor
from mirage.ui.rows import CommandRow


class CommandsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        t = app.t
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = page_header(self, t["ui_cmd_title"], t["ui_cmd_sub"])
        header.grid(row=0, column=0, sticky="ew")
        button(header.actions, t["ui_btn_import"], app.import_custom_commands, "ghost", width=100).pack(side="left", padx=6)
        button(header.actions, t["ui_btn_new"], lambda: CommandEditor(app), "primary", width=170).pack(side="left")

        self.search = entry(self, placeholder_text=t["ui_search"], height=40)
        self.search.grid(row=1, column=0, sticky="ew", pady=(16, 12))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", scrollbar_button_color=T.HOVER,
                                             scrollbar_button_hover_color=T.HOVER_STRONG)
        self.scroll.grid(row=2, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)
        self.refresh()

    # ------------------------------------------------------------------------------
    def _edit(self, name):
        CommandEditor(self.app, name)

    def _section(self, title, names, empty_text=None):
        wrap = ctk.CTkFrame(self.scroll, fg_color="transparent")
        wrap.pack(fill="x", pady=(0, 18))
        section_title(wrap, title, len(names)).pack(anchor="w", pady=(0, 8))
        if not names and empty_text:
            box = card(wrap, fg_color=T.CARD_ALT)
            box.pack(fill="x")
            label(box, empty_text, 13, color=T.MUTED, anchor="w", justify="left",
                  wraplength=560).pack(anchor="w", padx=20, pady=18)
        for name in names:
            CommandRow(wrap, self.app, name, self._edit).pack(fill="x", pady=3)

    def refresh(self):
        app, t = self.app, self.app.t
        for child in self.scroll.winfo_children():
            child.destroy()
        query = self.search.get().strip().lower().lstrip("%")

        def match(name):
            return not query or query in name.lower() or query in app.command_desc(name).lower()

        mine = [n for n in app.custom_commands if n not in app.mis_comandos and match(n)]
        basic = [n for n, c in app.mis_comandos.items()
                 if n not in app.overlay_cmds and not c["danger"] and match(n)]
        adv = [n for n, c in app.mis_comandos.items() if c["danger"] and match(n)]

        if not query or mine:
            self._section(t["ui_sec_mine"], mine, None if query else t["ui_mine_empty"])
        if basic:
            self._section(t["ui_sec_basic"], basic)
        if app.advanced_mode:
            if adv:
                self._section(t["ui_sec_adv"], adv)
        else:
            hidden = len([1 for c in app.mis_comandos.values() if c["danger"]])
            if hidden and not query:
                label(self.scroll, t["ui_adv_hidden"].format(n=hidden), 12, color=T.FAINT, anchor="w",
                      justify="left", wraplength=560).pack(anchor="w", pady=(0, 8))
        if query and not (mine or basic or adv):
            label(self.scroll, t["ui_no_results"], 13, color=T.MUTED).pack(pady=40)
        if not query:
            label(self.scroll, t["ui_ovl_note"], 12, color=T.FAINT, anchor="w", justify="left",
                  wraplength=560).pack(anchor="w", pady=(4, 12))
