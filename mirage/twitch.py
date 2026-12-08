"""Conexión con Twitch: OAuth local y loop del chat IRC."""

import codecs
import hmac
import secrets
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


_TAG_UNESCAPE = {"s": " ", ":": ";", "\\": "\\", "r": "\r", "n": "\n"}


def _unescape(value):
    out, i = [], 0
    while i < len(value):
        c = value[i]
        if c == "\\" and i + 1 < len(value):
            out.append(_TAG_UNESCAPE.get(value[i + 1], value[i + 1]))
            i += 2
            continue
        if c != "\\":
            out.append(c)
        i += 1
    return "".join(out)


def parse_tags(raw):
    """'@a=1;b=x\\sy' -> {'a': '1', 'b': 'x y'} (formato IRCv3)."""
    tags = {}
    for part in raw.lstrip("@").split(";"):
        if not part:
            continue
        key, _, value = part.partition("=")
        tags[key] = _unescape(value)
    return tags


def parse_badges(value):
    """'broadcaster/1,subscriber/12' -> {'broadcaster', 'subscriber'}"""
    return {b.split("/", 1)[0] for b in value.split(",") if b}


class TwitchMixin:
    """Conexión con Twitch: OAuth local y loop del chat IRC."""

    def start_oauth(self):
        # `state` aleatorio: solo se acepta el token que vuelve de ESTA autorización, no uno que
        # otra página o programa le mande al puerto local.
        self._oauth_state = secrets.token_urlsafe(24)
        try:
            webbrowser.open(f"{TWITCH_AUTH_URL}?client_id={self.client_id}&redirect_uri={REDIRECT_URI}"
                            f"&response_type=token&scope=chat:read+chat:edit&state={self._oauth_state}")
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
                if self.path.startswith("/token"):
                    q = urlparse.parse_qs(urlparse.urlparse(self.path).query)
                    expected = getattr(parent, "_oauth_state", None)
                    got = (q.get("state") or [""])[0]
                    if not expected or not hmac.compare_digest(got.encode(), expected.encode()) or "access_token" not in q:
                        self.wfile.write(b"<html><body>Mirage: invalid login response. Try again from the app.</body></html>")
                        return
                    parent._oauth_state = None
                    parent.token = q["access_token"][0]
                    threading.Thread(target=parent.get_user, daemon=True).start()
                    self.wfile.write(b"<html><body>Mirage: connected. You can close this tab.</body></html>")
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
                # Decodificador incremental: un emoji partido entre dos paquetes no se pierde.
                decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
                while self.is_running:
                    raw = self.sock.recv(4096)
                    if not raw: break
                    buffer += decoder.decode(raw)
                    if len(buffer) > 65536 and "\r\n" not in buffer:
                        buffer = ""   # línea absurda: se descarta en vez de crecer sin fin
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
                        reward_id = None
                        if prefijo.startswith("@"):
                            if " :" not in prefijo: continue
                            raw_tags, user_sin = prefijo.split(" :", 1)
                            tags = parse_tags(raw_tags)
                            badges = parse_badges(tags.get("badges", ""))
                            # Se lee cada tag por su nombre exacto. Antes se buscaba texto suelto ("mod=1"),
                            # y tags que escribe el viewer (client-nonce, reply-parent-msg-body) podían colarlo.
                            is_broadcaster = "broadcaster" in badges
                            is_mod = is_broadcaster or tags.get("mod") == "1" or "moderator" in badges
                            is_sub = tags.get("subscriber") == "1" or "subscriber" in badges or "founder" in badges
                            is_vip = "vip" in badges or "vip" in tags
                            reward_id = tags.get("custom-reward-id") or None
                        else:
                            is_mod = is_broadcaster = is_sub = is_vip = False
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

    def send_chat(self, text):
        """Manda un mensaje al chat del canal con la cuenta conectada. Devuelve True si salió."""
        sock = self.sock
        if not (sock and self.is_running and self.channel_name and self.conn_state == "connected"):
            return False
        text = text.replace("\r", " ").replace("\n", " ")[:480]
        try:
            sock.send(f"PRIVMSG #{self.channel_name} :{text}\r\n".encode("utf-8"))
            return True
        except Exception as e:
            self.log_sys(f"No se pudo escribir en el chat: {e}", "warn")
            return False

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
