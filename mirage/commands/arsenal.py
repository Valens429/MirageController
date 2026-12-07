"""Acciones que el chat puede disparar (%comando)."""

import subprocess
import threading
import re
import webbrowser
import random
import ctypes
import tkinter as tk
from tkinter import messagebox
from mirage.optional import pyautogui, winsound, HAS_PYAUTOGUI, HAS_WINSOUND


class ArsenalMixin:
    """Acciones que el chat puede disparar (%comando)."""

    def ejecutar_plus1(self, args):
        if self.ovl_counter_var.get() and self.counter_win and self.counter_win.winfo_exists():
            self.counter_val += 1
            self.lbl_counter.config(text=f"{self.cfg_counter_icon.get()} {self.counter_val}")

    def ejecutar_minus1(self, args):
        if self.ovl_counter_var.get() and self.counter_win and self.counter_win.winfo_exists():
            self.counter_val = max(0, self.counter_val - 1)
            self.lbl_counter.config(text=f"{self.cfg_counter_icon.get()} {self.counter_val}")

    def ejecutar_heart(self, args):
        if self.ovl_heart_var.get() and self.heart_win and self.heart_win.winfo_exists():
            try: self.heart_bpm = int(args.strip()); self.heart_spiking = True
            except ValueError: pass

    def ejecutar_hype(self, args):
        if self.ovl_hype_var.get() and self.hype_win and self.hype_win.winfo_exists() and not self.jumpscare_active:
            self.hype_level = min(100, self.hype_level + self.cfg_hype_boost.get())
            self.update_hype_visual()
            if self.hype_level >= 100: self.trigger_hype_event()

    def ejecutar_feed(self, args):
        if self.ovl_mascot_var.get() and self.mascot_win and self.mascot_win.winfo_exists():
            self.mascot_hunger = min(100, self.mascot_hunger + 20)
            self.update_mascot_visual()

    def ejecutar_pet(self, args):
        if self.ovl_mascot_var.get() and self.mascot_win and self.mascot_win.winfo_exists():
            self.mascot_happy = min(100, self.mascot_happy + 20)
            self.update_mascot_visual()

    def ejecutar_scream(self, args):
        self.log_sys("!!! SCREAM ACTIVADO !!!", "error")
        try:
            for _ in range(50): ctypes.windll.user32.keybd_event(0xAF, 0, 0, 0)
        except Exception: pass
        js = tk.Toplevel(self.root)
        js.attributes('-fullscreen', True); js.attributes("-topmost", True); js.configure(bg="red")
        tk.Label(js, text="💀 BOOOO 💀", font=("Segoe UI Black", 120), bg="red", fg="black").pack(expand=True)
        try:
            if HAS_WINSOUND: winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_ASYNC)
        except Exception: pass
        self.root.after(1500, js.destroy)

    def ejecutar_paint(self, args):
        try: subprocess.Popen(["mspaint.exe"])
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_calc(self, args):
        try: subprocess.Popen(["calc.exe"])
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_popup(self, args):
        threading.Thread(target=lambda: messagebox.showinfo("Alerta de Usuario", args), daemon=True).start()

    def ejecutar_press(self, args):
        if not HAS_PYAUTOGUI: return
        t = args.strip()
        if t in ['space','enter','a','w','s','d','up','down','left','right','esc','shift','ctrl']:
            try: pyautogui.press(t)
            except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_type(self, args):
        if not HAS_PYAUTOGUI: return
        try: pyautogui.write(args, interval=0.05)
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_mouse(self, args):
        if not HAS_PYAUTOGUI: return
        try: pyautogui.moveTo(random.randint(0, 1920), random.randint(0, 1080), duration=0.2)
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_click(self, args):
        if not HAS_PYAUTOGUI: return
        try: pyautogui.click()
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_volmax(self, args):
        try:
            for _ in range(50): ctypes.windll.user32.keybd_event(0xAF, 0, 0, 0)
        except Exception: pass

    def ejecutar_volmin(self, args):
        try:
            for _ in range(50): ctypes.windll.user32.keybd_event(0xAE, 0, 0, 0)
        except Exception: pass

    def ejecutar_taskkill(self, args):
        if re.match(r'^[a-zA-Z0-9\._-]+$', args):
            try: subprocess.Popen(["taskkill", "/F", "/IM", args])
            except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_altf4(self, args):
        if not HAS_PYAUTOGUI: return
        try: pyautogui.hotkey('alt', 'f4')
        except Exception: pass

    def ejecutar_lock(self, args):
        try: subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        except Exception: pass

    def ejecutar_shutdown(self, args):
        try: subprocess.Popen(["shutdown", "/s", "/t", "60"])
        except Exception: pass

    def ejecutar_abort(self, args):
        try: subprocess.Popen(["shutdown", "/a"])
        except Exception: pass

    def ejecutar_cmd(self, args):
        prot_activa = self.prots.get("cmd", tk.BooleanVar(value=False)).get()
        if self.protecciones.check_cmd(args, prot_activa):
            self.log_sys(f"CMD bloqueado por protección: '{args}'", "warn")
            return
        try: subprocess.Popen(["cmd.exe", "/c", args])
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_powershell(self, args):
        prot_activa = self.prots.get("powershell", tk.BooleanVar(value=False)).get()
        if self.protecciones.check_powershell(args, prot_activa):
            self.log_sys(f"PowerShell bloqueado por protección: '{args}'", "warn")
            return
        try: subprocess.Popen(["powershell", "-Command", args])
        except Exception as e: self.log_sys(str(e), "error")

    def ejecutar_link(self, args):
        prot_activa = self.prots.get("link", tk.BooleanVar(value=False)).get()
        if self.protecciones.check_link(args, prot_activa):
            self.log_sys(f"Link bloqueado por protección: '{args}'", "warn")
            return
        try: webbrowser.open(args if args.startswith("http") else "https://" + args)
        except Exception as e: self.log_sys(str(e), "error")
