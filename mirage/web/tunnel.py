"""Túnel rápido de Cloudflare (cloudflared, sin cuenta).

La PC solo abre una conexión SALIENTE hacia Cloudflare: no se abren puertos y los viewers
nunca ven la IP del streamer, solo un link https://<random>.trycloudflare.com.
"""

import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request

from mirage.constants import BASE_DIR

DOWNLOAD_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
BIN_DIR = os.path.join(BASE_DIR, "bin")
LOCAL_EXE = os.path.join(BIN_DIR, "cloudflared.exe")
_URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
_NO_WINDOW = 0x08000000 if sys.platform.startswith("win") else 0


def find_cloudflared():
    """Devuelve la ruta a cloudflared (carpeta bin/ de la app o PATH) o None."""
    if os.path.exists(LOCAL_EXE):
        return LOCAL_EXE
    return shutil.which("cloudflared")


def download_cloudflared(progress=None):
    """Baja el ejecutable oficial desde el GitHub de Cloudflare a bin/. Devuelve la ruta."""
    os.makedirs(BIN_DIR, exist_ok=True)
    tmp = LOCAL_EXE + ".part"
    req = urllib.request.Request(DOWNLOAD_URL, headers={"User-Agent": "MirageController"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(256 * 1024)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    if os.path.getsize(tmp) < 5 * 1024 * 1024:
        os.remove(tmp)
        raise RuntimeError("descarga incompleta")
    os.replace(tmp, LOCAL_EXE)
    return LOCAL_EXE


def probe(url, path="/api/ping", timeout=8):
    """Pide `path` al link del túnel sin depender del DNS local.

    El DNS de la PC (o del router) suele tardar minutos en resolver un subdominio recién creado,
    así que nos conectamos al borde de Cloudflare (la IP de trycloudflare.com) y pedimos el host
    por SNI. Devuelve el cuerpo si respondió 200, o None.
    """
    host = urllib.parse.urlparse(url).hostname
    try:
        ip = socket.getaddrinfo("trycloudflare.com", 443, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
        ctx = ssl.create_default_context()
        with socket.create_connection((ip, 443), timeout=timeout) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as s:
                s.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: MirageController\r\n"
                           "Connection: close\r\n\r\n").encode())
                data = b""
                while len(data) < 65536:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    data += chunk
    except Exception:
        return None
    head, _, body = data.partition(b"\r\n\r\n")
    status = head.split(b"\r\n", 1)[0]
    return body if b" 200 " in status + b" " else None


class QuickTunnel:
    """Lanza `cloudflared tunnel --url http://127.0.0.1:PORT` y avisa cuando hay link."""

    def __init__(self, port, on_url, on_exit):
        self.port = port
        self.on_url = on_url
        self.on_exit = on_exit
        self.proc = None
        self.url = None
        self._stopping = False

    def start(self):
        exe = find_cloudflared()
        if not exe:
            raise FileNotFoundError("cloudflared")
        # Config vacía propia: si el usuario ya tiene ~/.cloudflared/config.yml (otro túnel suyo),
        # sus reglas de ingress pisarían a --url y el link respondería 404.
        empty_cfg = os.path.join(tempfile.gettempdir(), "mirage_cloudflared_empty.yml")
        with open(empty_cfg, "w", encoding="utf-8") as f:
            f.write("# Mirage Controller: quick tunnel sin configuración\n")
        self.proc = subprocess.Popen(
            [exe, "tunnel", "--config", empty_cfg, "--no-autoupdate", "--url", f"http://127.0.0.1:{self.port}"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            creationflags=_NO_WINDOW,
        )
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        proc = self.proc
        try:
            for raw in proc.stdout:
                line = raw.decode("utf-8", errors="replace")
                if not self.url:
                    m = _URL_RE.search(line)
                    if m and "api.trycloudflare.com" not in m.group(0):
                        self.url = m.group(0)
                        self.on_url(self.url)
        except Exception:
            pass
        proc.wait()
        if not self._stopping:
            self.on_exit(proc.returncode)

    def stop(self):
        self._stopping = True
        proc, self.proc = self.proc, None
        if proc and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
