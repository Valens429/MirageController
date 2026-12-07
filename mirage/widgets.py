"""Widgets y utilidades de bajo nivel reutilizables."""

from http.server import HTTPServer
import tkinter as tk


class ReusableServer(HTTPServer):
    allow_reuse_address = True


class ToolTip(object):
    def __init__(self, widget, text=''):
        self.widget = widget
        self.text = text
        self.tw = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.close)

    def enter(self, event=None):
        try:
            x, y, cx, cy = self.widget.bbox("insert")
        except Exception:
            x, y = 0, 0
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 10
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry("+%d+%d" % (x, y))
        self.tw.attributes("-topmost", True)
        lbl = tk.Label(self.tw, text=self.text, justify='left',
                       background="#161B22", foreground="#00F0FF",
                       relief='solid', borderwidth=1,
                       font=("Consolas", 9, "bold"), padx=5, pady=5)
        lbl.pack(ipadx=1)

    def close(self, event=None):
        if self.tw:
            self.tw.destroy()
            self.tw = None
