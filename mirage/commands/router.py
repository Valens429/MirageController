"""Recibe mensajes del chat, valida permisos/cooldown y despacha."""

import subprocess
import threading
import webbrowser
import time
import tkinter as tk
from tkinter import messagebox


class CommandRouterMixin:
    """Recibe mensajes del chat, valida permisos/cooldown y despacha."""

    def _check_perm_and_cd(self, cmd_base, cfg, is_mod, is_broadcaster, is_sub, is_vip, is_reward_bound):
        points_only = cfg.get("points_only", False)
        if points_only and not is_reward_bound:
            return False
        # Los comandos por puntos (no peligrosos) tienen el interruptor deshabilitado en la UI,
        # así que el canje los dispara sin depender de él. Los peligrosos siguen requiriéndolo.
        if not (points_only and is_reward_bound and not cfg.get("danger", False)) and not self.vars.get(cmd_base, tk.BooleanVar(value=False)).get():
            return False
        if not is_reward_bound:
            role = cfg.get("role", "all")
            perm = (role == "all" or
                    (role == "sub"         and (is_sub or is_vip or is_mod or is_broadcaster)) or
                    (role == "mod"         and (is_mod or is_broadcaster)) or
                    (role == "broadcaster" and is_broadcaster))
            if not perm:
                return False
            if (time.time() - self.last_used.get(cmd_base, 0)) < cfg.get("cooldown", 0):
                return False
        return True

    def run_command(self, user, msg, is_mod, is_broadcaster, is_sub, is_vip, is_reward_bound=False):
        msg = msg.lower().strip()
        if not msg.startswith("%"): return
        partes   = msg.split(" ", 1)
        cmd_base = partes[0][1:]
        argumentos = partes[1] if len(partes) > 1 else ""

        # --- 1. Comandos del sistema (built-in) ---
        if cmd_base in self.mis_comandos:
            cfg      = self.mis_comandos[cmd_base]
            if not self._check_perm_and_cd(cmd_base, cfg, is_mod, is_broadcaster, is_sub, is_vip, is_reward_bound):
                return
            func_name = "plus1" if cmd_base == "+1" else "minus1" if cmd_base == "-1" else cmd_base
            funcion   = getattr(self, f"ejecutar_{func_name}", None)
            if funcion:
                try:
                    self.log_sys(f"@{user} usó %{cmd_base}", "success")
                    self.last_used[cmd_base] = time.time()
                    self.ui_command_fired(user, cmd_base)
                    funcion(argumentos)
                except Exception as e:
                    self.log_sys(f"Error ejecutando {cmd_base}: {e}", "error")
            return

        # --- 2. Comandos personalizados ---
        if cmd_base in self.custom_commands:
            cfg = self.custom_commands[cmd_base]
            if not self._check_perm_and_cd(cmd_base, cfg, is_mod, is_broadcaster, is_sub, is_vip, is_reward_bound):
                return
            try:
                self.log_sys(f"@{user} usó %{cmd_base}", "success")
                self.last_used[cmd_base] = time.time()
                self.ui_command_fired(user, cmd_base)
                self._ejecutar_custom(cmd_base, cfg, argumentos)
            except Exception as e:
                self.log_sys(f"Error en comando custom {cmd_base}: {e}", "error")

    def _ejecutar_custom(self, nombre, cfg, args_chat):
        accion    = cfg.get("action", "CMD")
        plantilla = cfg.get("args", "")
        argumento_final = plantilla.replace("{args}", args_chat) if args_chat else plantilla

        if accion == "CMD":
            prot_activa = self.prots.get("cmd", tk.BooleanVar(value=True)).get()
            if self.protecciones.check_cmd(argumento_final, prot_activa):
                self.log_sys(f"Custom CMD bloqueado por protección: '{argumento_final}'", "warn")
                return
            try: subprocess.Popen(["cmd.exe", "/c", argumento_final])
            except Exception as e: self.log_sys(str(e), "error")

        elif accion == "PowerShell":
            prot_activa = self.prots.get("powershell", tk.BooleanVar(value=True)).get()
            if self.protecciones.check_powershell(argumento_final, prot_activa):
                self.log_sys(f"Custom PS bloqueado por protección: '{argumento_final}'", "warn")
                return
            try: subprocess.Popen(["powershell", "-Command", argumento_final])
            except Exception as e: self.log_sys(str(e), "error")

        elif accion == "Popup":
            threading.Thread(
                target=lambda: messagebox.showinfo(f"%{nombre}", argumento_final),
                daemon=True
            ).start()

        elif accion in ("Abrir URL/Programa", "Open URL/Program"):
            if argumento_final.startswith("http"):
                prot_activa = self.prots.get("link", tk.BooleanVar(value=True)).get()
                if self.protecciones.check_link(argumento_final, prot_activa):
                    self.log_sys(f"Custom link bloqueado: '{argumento_final}'", "warn")
                    return
                try: webbrowser.open(argumento_final)
                except Exception as e: self.log_sys(str(e), "error")
            else:
                try: subprocess.Popen([argumento_final])
                except Exception as e: self.log_sys(str(e), "error")
