"""Guardado/carga de mirage_config.json, perfiles rápidos y exportación/importación."""

import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox

from mirage.constants import BASE_DIR, CONFIG_FILE


class ConfigMixin:
    """Persistencia de la configuración y de los comandos personalizados."""

    def _persisted_vars(self):
        """Variables de Tk que se guardan en 'estados_botones' (clave del JSON -> variable)."""
        return {
            "ovl_counter": self.ovl_counter_var, "ovl_heart": self.ovl_heart_var,
            "ovl_hype": self.ovl_hype_var, "ovl_mascot": self.ovl_mascot_var,
            "always_on_top": self.always_on_top_var,
            "pos_counter_x": self.pos_counter_x, "pos_counter_y": self.pos_counter_y,
            "pos_heart_x": self.pos_heart_x, "pos_heart_y": self.pos_heart_y,
            "pos_hype_x": self.pos_hype_x, "pos_hype_y": self.pos_hype_y,
            "pos_mascot_x": self.pos_mascot_x, "pos_mascot_y": self.pos_mascot_y,
            "cfg_counter_icon": self.cfg_counter_icon, "cfg_heart_move": self.cfg_heart_move,
            "cfg_hype_boost": self.cfg_hype_boost, "cfg_hype_decay": self.cfg_hype_decay,
            "cfg_mascot_decay": self.cfg_mascot_decay,
        }

    def _snapshot(self):
        """Arma el diccionario completo que se guarda en disco o se exporta como preset."""
        data = {
            "idioma": self.current_lang,
            "modo_avanzado": self.advanced_mode,
            "client_id": self.client_id,
            "reward_bindings": self.reward_bindings,
            "mis_comandos": {cmd: {"role": d["role"], "cooldown": d["cooldown"], "points_only": d["points_only"]}
                             for cmd, d in self.mis_comandos.items()},
            "estados_botones": {cmd: var.get() for cmd, var in self.vars.items()},
        }
        self.protecciones.guardar_en(data)
        data["custom_commands"] = {k: dict(v) for k, v in self.custom_commands.items()}
        data["web"] = self.web_dump()
        for key, var in self._persisted_vars().items():
            try:
                data["estados_botones"][key] = var.get()
            except Exception:
                pass
        return data

    # ------------------------------------------------------------------ disco
    def cargar_config(self):
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("idioma") in ("es", "en"):
                self.current_lang = data["idioma"]
            self.advanced_mode = bool(data.get("modo_avanzado", False))
            self.reward_bindings = data.get("reward_bindings", {})
            self.client_id = data.get("client_id", self.client_id)
            for cmd, cfg in data.get("mis_comandos", {}).items():
                if cmd in self.mis_comandos:
                    self.mis_comandos[cmd].update(cfg)
            self.estados_guardados = data.get("estados_botones", {})
            if "protecciones" in data:
                self.protecciones.cargar(data["protecciones"])
            for nombre, cfg in data.get("custom_commands", {}).items():
                self.custom_commands[nombre] = cfg
            self.web_load(data.get("web"))
            for key, var in self._persisted_vars().items():
                if key in self.estados_guardados:
                    try:
                        var.set(self.estados_guardados[key])
                    except Exception:
                        pass
        except Exception as e:
            print(f"[cargar_config] Error: {e}")

    def guardar_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self._snapshot(), f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[guardar_config] Error: {e}")

    # ------------------------------------------------------------------ perfiles rápidos
    def aplicar_preset(self, modo):
        if modo == "caos":
            if not messagebox.askyesno("🔥 " + self.t["ui_prof_chaos"].upper(), self.t["ui_chaos_confirm"]):
                return
        for cmd, data in self.mis_comandos.items():
            if modo == "seguro":
                data["role"] = "mod" if not data["danger"] else "broadcaster"
                data["cooldown"] = 30 if not data["danger"] else 60
                data["points_only"] = False
                if cmd in self.prots:
                    self.prots[cmd].set(True)
            elif modo == "interactivo":
                if cmd in ["+1", "-1", "heart", "hype", "feed", "pet", "paint", "calc", "popup", "mouse", "click"]:
                    data["role"] = "all"
                    data["cooldown"] = 5
                elif cmd in ["altf4", "shutdown", "cmd", "powershell", "taskkill", "lock"]:
                    data["role"] = "broadcaster"
                    data["cooldown"] = 60
                else:
                    data["role"] = "sub"
                    data["cooldown"] = 15
            elif modo == "caos":
                if cmd not in ["cmd", "powershell", "shutdown"]:
                    data["role"] = "all"
                    data["cooldown"] = 2
                    data["points_only"] = False
        self.guardar_config()
        self.refresh_ui()
        self.log_sys(f"Perfil aplicado: {modo.upper()}", "sys")

    # ------------------------------------------------------------------ configuración completa
    def exportar_preset(self):
        """Exporta TODA la configuración (incluye comandos personalizados)."""
        fp = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")],
                                          initialdir=BASE_DIR, parent=self.root)
        if not fp:
            return
        try:
            data = self._snapshot()
            data.get("web", {}).pop("password", None)  # la contraseña del panel no viaja en presets
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            self.log_sys("Configuración exportada.", "success")
            self.toast(self.t["ui_toast_exported"])
        except Exception as e:
            self.log_sys(f"Error exportando: {e}", "error")
            self.toast(str(e), "error")

    def importar_preset(self):
        """Importa una configuración completa. Los comandos personalizados nuevos entran DESACTIVADOS."""
        fp = filedialog.askopenfilename(filetypes=[("JSON", "*.json")], initialdir=BASE_DIR, parent=self.root)
        if not fp:
            return
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "reward_bindings" in data:
                self.reward_bindings = data["reward_bindings"]
            if "client_id" in data:
                self.client_id = data["client_id"]
            for cmd, cfg in data.get("mis_comandos", {}).items():
                if cmd in self.mis_comandos:
                    self.mis_comandos[cmd].update(cfg)
            if "estados_botones" in data:
                self.estados_guardados = data["estados_botones"]
                for cmd, val in self.estados_guardados.items():
                    if cmd in self.vars:
                        self.vars[cmd].set(val)
            if "protecciones" in data:
                self.protecciones.cargar(data["protecciones"])
            nuevos = 0
            for nombre, cfg in data.get("custom_commands", {}).items():
                if nombre not in self.mis_comandos and nombre not in self.custom_commands:
                    self.custom_commands[nombre] = cfg
                    self.vars[nombre] = tk.BooleanVar(value=False)
                    self.last_used[nombre] = 0.0
                    nuevos += 1
            self.guardar_config()
            self.refresh_ui()
            self.log_sys("Configuración importada.", "success")
            self.toast(self.t["ui_imp_ok"].format(n=nuevos) if nuevos else self.t["ui_toast_imported"])
        except Exception as e:
            self.log_sys(f"Error importando: {e}", "error")
            self.toast(self.t["ui_imp_bad"], "error")

    # ------------------------------------------------------------------ comandos sueltos
    def export_custom_command(self, nombre):
        cfg = self.custom_commands.get(nombre)
        if not cfg:
            return
        fp = filedialog.asksaveasfilename(defaultextension=".json", initialfile=f"mirage_cmd_{nombre}.json",
                                          filetypes=[("JSON", "*.json")], initialdir=BASE_DIR, parent=self.root)
        if not fp:
            return
        try:
            with open(fp, "w", encoding="utf-8") as f:
                json.dump({"mirage_custom_commands": {nombre: dict(cfg)}}, f, indent=4, ensure_ascii=False)
            self.toast(self.t["ui_toast_exported"])
        except Exception as e:
            self.toast(str(e), "error")

    def import_custom_commands(self):
        """Importa comandos exportados por otras personas. Entran siempre DESACTIVADOS para que se revisen."""
        fp = filedialog.askopenfilename(filetypes=[("JSON", "*.json")], initialdir=BASE_DIR, parent=self.root)
        if not fp:
            return
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            cmds = data.get("mirage_custom_commands", data.get("custom_commands"))
            if not isinstance(cmds, dict):
                raise ValueError("formato")
            nuevos = 0
            for nombre, cfg in cmds.items():
                if not isinstance(cfg, dict) or not cfg.get("args"):
                    continue
                if nombre in self.mis_comandos or nombre in self.custom_commands:
                    continue
                cfg = dict(cfg)
                cfg.setdefault("action", "Abrir URL/Programa")
                cfg.setdefault("role", "all")
                cfg.setdefault("cooldown", 10)
                cfg["danger"] = cfg["action"] in ("CMD", "PowerShell")
                cfg["enabled"] = True
                self.custom_commands[nombre] = cfg
                self.vars[nombre] = tk.BooleanVar(value=False)
                self.last_used[nombre] = 0.0
                nuevos += 1
            if not nuevos:
                self.toast(self.t["ui_imp_none"], "warn")
                return
            self.guardar_config()
            self.refresh_ui()
            self.toast(self.t["ui_imp_ok"].format(n=nuevos), "warn")
        except Exception:
            self.toast(self.t["ui_imp_bad"], "error")
