"""Overlays para OBS: contador, pulsómetro, hype y mascota."""

import time
import random
import tkinter as tk
from mirage.optional import winsound, HAS_WINSOUND


class OverlaysMixin:
    """Overlays para OBS: contador, pulsómetro, hype y mascota."""

    def toggle_edit_mode(self):
        self.edit_mode = not self.edit_mode
        if self.edit_mode:
            self.ui_edit_mode_changed()
            for wn in ["counter", "heart", "hype", "mascot"]:
                w = getattr(self, f"{wn}_win", None)
                if w and w.winfo_exists():
                    w.configure(bg="#222222")
                    try: w.attributes("-transparentcolor", "")
                    except: pass
                    for ch in w.winfo_children(): ch.configure(bg="#222222")
                    self.bind_drag(w, wn)
        else:
            self.ui_edit_mode_changed()
            for wn in ["counter", "heart", "hype", "mascot"]:
                w = getattr(self, f"{wn}_win", None)
                if w and w.winfo_exists():
                    w.configure(bg="#000001")
                    for ch in w.winfo_children(): ch.configure(bg="#000001")
                    try: w.attributes("-transparentcolor", "#000001")
                    except: pass
                    self.unbind_drag(w)
            self.guardar_config()

    def bind_drag(self, win, name):
        def start(e): win._dx = e.x; win._dy = e.y
        def drag(e):
            x = win.winfo_x() - win._dx + e.x
            y = win.winfo_y() - win._dy + e.y
            win.geometry(f"+{x}+{y}")
            getattr(self, f"pos_{name}_x").set(x)
            getattr(self, f"pos_{name}_y").set(y)
        win.bind("<Button-1>", start); win.bind("<B1-Motion>", drag)
        for ch in win.winfo_children():
            ch.bind("<Button-1>", start); ch.bind("<B1-Motion>", drag)

    def unbind_drag(self, win):
        win.unbind("<Button-1>"); win.unbind("<B1-Motion>")
        for ch in win.winfo_children():
            ch.unbind("<Button-1>"); ch.unbind("<B1-Motion>")

    def apply_edit_style_if_needed(self, win, name):
        if self.edit_mode:
            win.configure(bg="#222222")
            try: win.attributes("-transparentcolor", "")
            except: pass
            for ch in win.winfo_children(): ch.configure(bg="#222222")
            self.bind_drag(win, name)

    def toggle_overlay_counter(self, *args):
        self.guardar_config()
        if self.ovl_counter_var.get():
            if self.counter_win and self.counter_win.winfo_exists():
                self.counter_win.destroy()
            self.counter_win = tk.Toplevel(self.root)
            self.counter_win.overrideredirect(True)
            self.counter_win.attributes("-topmost", True)
            self.counter_win.configure(bg="#000001")
            try: self.counter_win.attributes("-transparentcolor", "#000001")
            except: pass
            self.counter_win.geometry(f"+{self.pos_counter_x.get()}+{self.pos_counter_y.get()}")
            self.lbl_counter = tk.Label(self.counter_win, text=f"{self.cfg_counter_icon.get()} {self.counter_val}",
                                         font=("Segoe UI Black", 40), bg="#000001", fg=self.safe_color, anchor="w")
            self.lbl_counter.pack()
            self.apply_edit_style_if_needed(self.counter_win, "counter")
        else:
            if self.counter_win and self.counter_win.winfo_exists():
                self.counter_win.destroy()
            self.counter_win = None

    def toggle_overlay_heart(self, *args):
        self.guardar_config()
        if self.ovl_heart_var.get():
            if self.heart_win and self.heart_win.winfo_exists():
                self.heart_win.destroy()
            self.heart_win = tk.Toplevel(self.root)
            self.heart_win.overrideredirect(True)
            self.heart_win.attributes("-topmost", True)
            self.heart_win.configure(bg="#000001")
            try: self.heart_win.attributes("-transparentcolor", "#000001")
            except: pass
            self.heart_win.geometry(f"+{self.pos_heart_x.get()}+{self.pos_heart_y.get()}")
            self.heart_spiking = False
            self.lbl_heart = tk.Label(self.heart_win, text=f"❤️ {self.heart_bpm} BPM",
                                       font=("Segoe UI Black", 40), bg="#000001", fg=self.danger_color, width=12, anchor="w")
            self.lbl_heart.pack()
            self.apply_edit_style_if_needed(self.heart_win, "heart")
            self.update_heartrate()
        else:
            if self.heart_win and self.heart_win.winfo_exists():
                self.heart_win.destroy()
            self.heart_win = None

    def update_heartrate(self):
        if not self.ovl_heart_var.get(): return
        if self.heart_win and self.heart_win.winfo_exists():
            if not self.heart_spiking:
                self.heart_bpm += random.randint(-3, 3)
                self.heart_bpm = max(80, min(110, self.heart_bpm))
                if not self.edit_mode:
                    self.heart_win.geometry(f"+{self.pos_heart_x.get()}+{self.pos_heart_y.get()}")
            else:
                diff = self.heart_bpm - 90
                decay = max(1, int(diff * 0.15))
                if self.heart_bpm > 115:
                    self.heart_bpm -= decay
                    if self.cfg_heart_move.get() and not self.edit_mode:
                        bx, by = self.pos_heart_x.get(), self.pos_heart_y.get()
                        self.heart_win.geometry(f"+{max(0,bx+random.randint(-20,20))}+{max(0,by+random.randint(-20,20))}")
                elif self.heart_bpm < 85:
                    self.heart_bpm += max(1, int((90 - self.heart_bpm) * 0.15))
                else:
                    self.heart_spiking = False
            color_fg = "#FFFFFF" if self.heart_bpm > 130 and int(time.time() * 10) % 2 == 0 else self.danger_color
            icono = "💓" if self.heart_bpm > 130 else "❤️"
            self.lbl_heart.config(text=f"{icono} {int(self.heart_bpm):4d} BPM", fg=color_fg)
            self.root.after(400, self.update_heartrate)

    def toggle_overlay_hype(self, *args):
        self.guardar_config()
        if self.ovl_hype_var.get():
            if self.hype_win and self.hype_win.winfo_exists():
                self.hype_win.destroy()
            self.hype_win = tk.Toplevel(self.root)
            self.hype_win.overrideredirect(True)
            self.hype_win.attributes("-topmost", True)
            self.hype_win.configure(bg="#000001")
            try: self.hype_win.attributes("-transparentcolor", "#000001")
            except: pass
            self.hype_win.geometry(f"+{self.pos_hype_x.get()}+{self.pos_hype_y.get()}")
            self.hype_level = 0
            self.lbl_hype = tk.Label(self.hype_win, text="", font=("Consolas", 30, "bold"),
                                      bg="#000001", fg="#FFA500")
            self.lbl_hype.pack()
            self.apply_edit_style_if_needed(self.hype_win, "hype")
            self.update_hype_visual()
            self.shake_hype()
            self.decay_hype()
        else:
            if self.hype_win and self.hype_win.winfo_exists():
                self.hype_win.destroy()
            self.hype_win = None

    def update_hype_visual(self):
        if not hasattr(self, 'lbl_hype') or not self.lbl_hype.winfo_exists(): return
        bloques = self.hype_level // 5
        barra = ("█" * bloques) + ("░" * (20 - bloques))
        color = "#00FF66" if self.hype_level < 50 else "#FFA500" if self.hype_level < 80 else "#FF003C"
        self.lbl_hype.config(text=f"🔥 HYPE [{barra}] {self.hype_level}%", fg=color)

    def shake_hype(self):
        if not self.ovl_hype_var.get() or not self.hype_win or not self.hype_win.winfo_exists(): return
        if self.hype_level >= 80 and not self.jumpscare_active and not self.edit_mode:
            ox, oy = self.pos_hype_x.get(), self.pos_hype_y.get()
            self.hype_win.geometry(f"+{ox+random.randint(-5,5)}+{oy+random.randint(-5,5)}")
        elif not self.edit_mode and not self.jumpscare_active:
            self.hype_win.geometry(f"+{self.pos_hype_x.get()}+{self.pos_hype_y.get()}")
        self.root.after(50, self.shake_hype)

    def decay_hype(self):
        if not self.ovl_hype_var.get(): return
        if self.hype_win and self.hype_win.winfo_exists() and not self.jumpscare_active:
            if self.hype_level > 0:
                self.hype_level -= 1
                self.update_hype_visual()
            try: delay = int(self.cfg_hype_decay.get())
            except ValueError: delay = 2000
            self.root.after(delay, self.decay_hype)

    def trigger_hype_event(self):
        self.jumpscare_active = True
        self.log_sys("!!! HYPE MÁXIMO ALCANZADO !!!", "success")
        rain_win = tk.Toplevel(self.root)
        rain_win.attributes('-fullscreen', True)
        rain_win.attributes("-topmost", True)
        rain_win.configure(bg="#000001")
        try: rain_win.attributes("-transparentcolor", "#000001")
        except: pass
        tk.Label(rain_win, text="🔥 HYPE MÁXIMO 🔥", font=("Segoe UI Black", 80),
                 bg="#000001", fg="#FFA500").place(relx=0.5, rely=0.5, anchor="center")
        emojis = ["🔥", "💯", "🚀", "🎉", "💀", "💎", "💸", "📈"]
        drops = []
        sw = self.root.winfo_screenwidth(); sh = self.root.winfo_screenheight()
        for _ in range(50):
            lbl = tk.Label(rain_win, text=random.choice(emojis),
                           font=("Segoe UI", random.randint(20, 50)), bg="#000001", fg="white")
            x = random.randint(0, sw); y = random.randint(-sh, 0); speed = random.randint(5, 18)
            lbl.place(x=x, y=y)
            drops.append({"lbl": lbl, "x": x, "y": y, "speed": speed})
        def animate():
            if not rain_win.winfo_exists(): return
            for d in drops:
                d["y"] += d["speed"]
                if d["y"] > sh: d["y"] = random.randint(-100, 0); d["x"] = random.randint(0, sw)
                d["lbl"].place(x=d["x"], y=d["y"])
            self.root.after(30, animate)
        animate()
        try:
            if HAS_WINSOUND: winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC)
        except: pass
        def kill():
            if rain_win.winfo_exists(): rain_win.destroy()
            self.hype_level = 0; self.jumpscare_active = False
            self.update_hype_visual(); self.decay_hype()
        self.root.after(5000, kill)

    def toggle_overlay_mascot(self, *args):
        self.guardar_config()
        if self.ovl_mascot_var.get():
            if self.mascot_win and self.mascot_win.winfo_exists():
                self.mascot_win.destroy()
            self.mascot_win = tk.Toplevel(self.root)
            self.mascot_win.overrideredirect(True)
            self.mascot_win.attributes("-topmost", True)
            self.mascot_win.configure(bg="#000001")
            try: self.mascot_win.attributes("-transparentcolor", "#000001")
            except: pass
            self.mascot_win.geometry(f"+{self.pos_mascot_x.get()}+{self.pos_mascot_y.get()}")
            self.mascot_hunger = 80; self.mascot_happy = 80
            self.lbl_mascot_speech = tk.Label(self.mascot_win, text="", font=("Consolas", 12, "bold"),
                                               bg="#000001", fg="white")
            self.lbl_mascot_speech.pack()
            self.lbl_mascot_face = tk.Label(self.mascot_win, text="( づ ◕‿◕ )づ",
                                             font=("Consolas", 45, "bold"), bg="#000001", fg="#00F0FF")
            self.lbl_mascot_face.pack()
            self.lbl_mascot_stats = tk.Label(self.mascot_win, text="🍔: 80%  |  ✨: 80%",
                                              font=("Segoe UI Bold", 12), bg="#000001", fg="gray")
            self.lbl_mascot_stats.pack()
            self.apply_edit_style_if_needed(self.mascot_win, "mascot")
            self.decay_mascot()
        else:
            if self.mascot_win and self.mascot_win.winfo_exists():
                self.mascot_win.destroy()
            self.mascot_win = None

    def decay_mascot(self):
        if not self.ovl_mascot_var.get(): return
        if self.mascot_win and self.mascot_win.winfo_exists():
            self.mascot_hunger = max(0, self.mascot_hunger - 1)
            self.mascot_happy  = max(0, self.mascot_happy - 1)
            self.update_mascot_visual()
            try: delay = int(self.cfg_mascot_decay.get())
            except ValueError: delay = 5000
            self.root.after(delay, self.decay_mascot)

    def update_mascot_visual(self):
        if not hasattr(self, 'lbl_mascot_face') or not self.lbl_mascot_face.winfo_exists(): return
        face = "( º _ º )"; color = "white"; dict_key = "ph_neut"
        if self.mascot_hunger == 0 or self.mascot_happy == 0:
            face = "( x _ x )"; color = self.danger_color; dict_key = "ph_dead"
        elif self.mascot_hunger < 30 or self.mascot_happy < 30:
            face = "( ╥ω╥ )";  color = self.warn_color;   dict_key = "ph_sad"
        elif self.mascot_hunger > 60 and self.mascot_happy > 60:
            face = "( づ ◕‿◕ )づ"; color = self.accent_color; dict_key = "ph_happy"
        self.lbl_mascot_face.config(text=face, fg=color)
        self.lbl_mascot_stats.config(text=f"🍔: {self.mascot_hunger}%  |  ✨: {self.mascot_happy}%")
        if random.random() > 0.6:
            self.lbl_mascot_speech.config(text=f"[{random.choice(self.t[dict_key])}]")
