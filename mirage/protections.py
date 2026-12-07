"""Motor de protecciones: listas de palabras, caracteres y dominios bloqueados."""

import ipaddress
import urllib.parse as urlparse


class MotorProtecciones:
    """
    Gestiona las listas de palabras bloqueadas para CMD, PowerShell y Links.
    """

    DEFAULTS = {
        "cmd": ["del", "format", "rmdir", "shutdown", "powershell", "reg"],
        "powershell": ["remove-item", "format-volume", "stop-computer", "set-executionpolicy"],
        "links": ["pornhub", "xvideos", "xnxx", "hentai", "rule34", "bit.ly",
                  "goo.gl", "tiny.cc", "t.co", "onlyfans"],
        "cmd_chars": ["&", "|", ";", ">", "<", "^"],
        "ps_chars":  ["&", "|", ";", ">", "<", "^"],
    }

    def __init__(self):
        self.listas = {k: list(v) for k, v in self.DEFAULTS.items()}

    def cargar(self, data: dict):
        for key in self.listas:
            if key in data:
                self.listas[key] = list(data[key])

    def guardar_en(self, data: dict):
        data["protecciones"] = {k: list(v) for k, v in self.listas.items()}

    def check_cmd(self, args: str, prot_activa: bool) -> bool:
        if not prot_activa:
            return False
        chars = self.listas["cmd_chars"]
        palabras = self.listas["cmd"]
        if any(c in args for c in chars):
            return True
        if any(p in args.lower() for p in palabras):
            return True
        return False

    def check_powershell(self, args: str, prot_activa: bool) -> bool:
        if not prot_activa:
            return False
        chars = self.listas["ps_chars"]
        palabras = self.listas["powershell"]
        if any(c in args for c in chars):
            return True
        if any(p in args.lower() for p in palabras):
            return True
        return False

    def check_link(self, url: str, prot_activa: bool) -> bool:
        if not prot_activa:
            return False
        try:
            full_url = url if url.startswith("http") else "https://" + url
            hostname = urlparse.urlparse(full_url).hostname
            if not hostname:
                return True
            try:
                ipaddress.ip_address(hostname)
                return True  # IPs puras bloqueadas siempre
            except ValueError:
                pass
            return any(bad in hostname for bad in self.listas["links"])
        except Exception:
            return True
