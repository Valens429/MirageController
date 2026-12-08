"""Bandeja del sistema y cierre de la app."""

import os
import socket
import threading
from tkinter import messagebox

from mirage.constants import ICON_FILE
from mirage.optional import pystray, Image, ImageDraw, HAS_TRAY


class TrayMixin:
    """Bandeja del sistema y cierre de la app."""

    def _make_tray_icon_image(self):
        try:
            if os.path.exists(ICON_FILE):
                return Image.open(ICON_FILE).convert("RGBA").resize((64, 64))
            img = Image.new("RGB", (64, 64), color="#0B0E14")
            draw = ImageDraw.Draw(img)
            draw.ellipse([8, 8, 56, 56], fill="#00F0FF")
            draw.text((20, 18), "M", fill="#0B0E14")
            return img
        except Exception:
            return None

    def minimizar_a_bandeja(self):
        if not HAS_TRAY:
            self.root.iconify()
            self.log_sys("pystray/Pillow no instalados. Minimizando normalmente.", "warn")
            return

        self.root.withdraw()

        def mostrar(icon, item):
            icon.stop()
            self._tray_icon = None
            self.root.after(0, self.root.deiconify)

        def salir(icon, item):
            icon.stop()
            self._tray_icon = None
            self.root.after(0, self._cerrar_app)

        menu = pystray.Menu(
            pystray.MenuItem(self.t["tray_show"], mostrar, default=True),
            pystray.MenuItem(self.t["tray_quit"], salir),
        )
        img = self._make_tray_icon_image()
        if img is None:
            self.root.deiconify()
            return

        self._tray_icon = pystray.Icon("MirageController", img, "Mirage Controller", menu)
        threading.Thread(target=self._tray_icon.run, daemon=True).start()
        self.log_sys("Mirage Controller minimizado a la bandeja del sistema.", "sys")

    def _on_close(self):
        if not HAS_TRAY:
            self._cerrar_app()
            return
        resp = messagebox.askyesnocancel(
            "Mirage Controller",
            "¿Qué querés hacer?\n\n[Sí] → Minimizar a la bandeja\n[No] → Cerrar el programa\n[Cancelar] → Volver"
        )
        if resp is True:
            self.minimizar_a_bandeja()
        elif resp is False:
            self._cerrar_app()

    def _cerrar_app(self):
        try:
            self.web_stop(sync=True)
        except Exception:
            pass
        self.is_running = False
        if self.sock:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
        if self._tray_icon:
            try: self._tray_icon.stop()
            except Exception: pass
        self.root.destroy()
