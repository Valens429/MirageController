"""Conexión con Twitch: OAuth local y loop del chat IRC."""

import socket
import threading
import json
import webbrowser
import time
import urllib.request
import urllib.parse as urlparse
from http.server import BaseHTTPRequestHandler
from tkinter import messagebox
from mirage.constants import REDIRECT_URI, TWITCH_AUTH_URL, TWITCH_API_USERS
from mirage.widgets import ReusableServer


class TwitchMixin:
    """Conexión con Twitch: OAuth local y loop del chat IRC."""

    def start_oauth(self):
        try:
            webbrowser.open(f"{TWITCH_AUTH_URL}?client_id={self.client_id}&redirect_uri={REDIRECT_URI}&response_type=token&scope=chat:read+chat:edit")
            self.ui_set_connection("authorizing")
            self.server = ReusableServer(('localhost', 17563), self.make_handler())
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
        except OSError:
            self.log_sys("ERROR: Puerto local 17563 ocupado.", "error")
            messagebox.showerror("Error de Red", "El puerto TCP local está atascado. Cerrá el programa completamente y reabrí.")

    def make_handler(self):
        parent = self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.end_headers()
                if "/token" in self.path:
                    try:
                        parent.token = urlparse.parse_qs(urlparse.urlparse(self.path).query)['access_token'][0]
                        threading.Thread(target=parent.get_user).start()
                    except Exception: pass
                    threading.Thread(target=lambda s=parent.server: (s.shutdown(), s.server_close()), daemon=True).start()
                else:
                    self.wfile.write(b"<html><script>window.location.href='/token?'+window.location.hash.substring(1);</script></html>")
            def log_message(self, format, *args): pass
        return Handler

    def get_user(self):
        try:
            req = urllib.request.Request(TWITCH_API_USERS,
                                          headers={'Authorization': f'Bearer {self.token}', 'Client-Id': self.client_id})
            with urllib.request.urlopen(req) as resp:
                self.channel_name = json.loads(resp.read().decode())['data'][0]['login']
            self.is_running = True
            threading.Thread(target=self.chat_loop, daemon=True).start()
        except Exception as e:
            self.log_sys(f"Error de autenticación Twitch: {e}", "error")
            self.root.after(0, lambda: self.ui_set_connection("disconnected"))

    def chat_loop(self):
        while self.is_running:
            # [FIX] Asegurarse de que no quede un socket anterior abierto al reconectar
            if self.sock:
                try: self.sock.close()
                except Exception: pass
                self.sock = None
            try:
                self.root.after(0, lambda: self.ui_set_connection("connected"))
                self.sock = socket.socket()
                self.sock.settimeout(300)
                self.sock.connect(("irc.chat.twitch.tv", 6667))
                self.sock.send(f"PASS oauth:{self.token}\r\nNICK {self.channel_name}\r\nJOIN #{self.channel_name}\r\nCAP REQ :twitch.tv/tags\r\n".encode('utf-8'))
                buffer = ""
                while self.is_running:
                    data = self.sock.recv(2048).decode('utf-8', errors="ignore")
                    if not data: break
                    buffer += data
                    lines = buffer.split("\r\n")
                    buffer = lines.pop()
                    for line in lines:
                        if line.startswith("PING"):
                            self.sock.send("PONG :tmi.twitch.tv\r\n".encode('utf-8')); continue
                        if "PRIVMSG" not in line: continue
                        partes = line.split(" PRIVMSG ", 1)
                        if len(partes) < 2: continue
                        prefijo, msg_crudo = partes
                        if " :" not in msg_crudo: continue
                        m = msg_crudo.split(" :", 1)[1]
                        is_mod = is_broadcaster = is_sub = is_vip = False
                        reward_id = None
                        if prefijo.startswith("@"):
                            tags, user_sin = prefijo.split(" :", 1)
                            if "mod=1" in tags or "badges=broadcaster" in tags: is_mod = True
                            if "badges=broadcaster" in tags: is_broadcaster = True
                            if "subscriber=1" in tags: is_sub = True
                            if "badges=vip" in tags: is_vip = True
                            for t in tags.split(";"):
                                if t.startswith("custom-reward-id="):
                                    reward_id = t.split("=")[1]
                        else:
                            user_sin = prefijo.lstrip(":")
                        try:
                            u = user_sin.split("!")[0]
                            if reward_id:
                                if reward_id in self.reward_bindings:
                                    self.root.after(0, self.run_command, u, f"%{self.reward_bindings[reward_id]} {m}", True, True, True, True, True)
                                elif reward_id not in self.captured_rewards:
                                    self.captured_rewards.append(reward_id)
                                    self.root.after(0, self.ui_rewards_changed)
                                    self.log_sys("💎 NUEVO CANJEO DETECTADO. Verifica Pestaña de Puntos.", "sys")
                            else:
                                self.root.after(0, self.run_command, u, m, is_mod, is_broadcaster, is_sub, is_vip, False)
                        except Exception:
                            pass
            except Exception as e:
                if self.is_running:
                    self.log_sys(f"Reconectando en 5s... ({e})", "warn")
                    time.sleep(5)
            if not self.is_running: break

    def disconnect(self):
        self.is_running = False
        if self.sock:
            try:
                # [FIX] Usar shutdown() para forzar el cierre del socket en timeout
                self.sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        # Cerrar también el servidor local de OAuth si quedó esperando (botón "Cancelar")
        srv = getattr(self, "server", None)
        if srv is not None:
            self.server = None
            threading.Thread(target=lambda: (srv.shutdown(), srv.server_close()), daemon=True).start()
        self.ui_set_connection("disconnected")
