"""Servidor local del panel web + verificación por chat + ejecución desde la web.

Todo corre en la PC del streamer:
  - El servidor HTTP escucha SOLO en 127.0.0.1 (ni la red local lo ve).
  - El túnel de Cloudflare lo publica en un link aleatorio sin exponer la IP.
  - Los viewers prueban quiénes son escribiendo un código en el chat de Twitch.

Los hilos HTTP nunca tocan Tk: leen una foto del estado que arma el hilo de Tk y le pasan
los pedidos de ejecución por una cola.
"""

import hmac
import json
import os
import queue
import urllib.parse
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from mirage.i18n import LANG
from mirage.web.files import FileBrowser, FsError
from mirage.web.panel_page import PANEL_HTML
from mirage.web.terminal import SharedTerminal
from mirage.web.tunnel import QuickTunnel
from mirage.web.tunnel import probe as tunnel_probe

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_TTL = 300            # segundos para escribir el código en el chat
SESSION_TTL = 6 * 3600    # duración de una sesión verificada
MAX_SESSIONS = 3000
MAX_BODY = 4096
ARG_COMMANDS = {"heart", "link", "popup", "press", "type", "taskkill", "cmd", "powershell"}
ROLE_RANK = {"all": 0, "sub": 1, "mod": 2, "broadcaster": 3}

WEB_DEFAULTS = {
    "password": "",
    "show_danger": False,
    "announce": True,
    "term_shell": "PowerShell",
    "term_groups": [],            # además del streamer: "mod", "vip", "sub", "all" (varios a la vez)
    "term_users": "",
    "term_cooldown": 5,
    "term_timeout": 30,
    "term_mode": "free",          # free | list
    "term_allowed": "dir, ls, echo, whoami, hostname, ping, tasklist, ipconfig",
    "term_filters": True,
    "fs_groups": [],
    "fs_users": "",
    "fs_scope": "all",            # all = toda la PC | folder = solo fs_root
    "fs_root": os.path.expanduser("~"),
    "fs_perms": {"preview": True, "download": True, "mkdir": True, "upload": True,
                 "run": False, "delete": False},
    "fs_max_mb": 100,
}
GROUPS = ("mod", "vip", "sub", "all")
FS_PERMS = ("preview", "download", "run", "mkdir", "upload", "delete")
# Migración de configs viejas (un solo rol) a grupos
_OLD_ROLE_TO_GROUPS = {"broadcaster": [], "list": [], "mod": ["mod"], "sub": ["sub", "vip", "mod"], "all": ["all"]}


def _in_groups(flags, groups, user, users_csv):
    """El streamer siempre puede. Si no, alcanza con estar en CUALQUIERA de los grupos marcados
    o en la lista de usuarios."""
    if flags.get("broadcaster"):
        return True
    names = {u.strip().lstrip("@").lower() for u in str(users_csv or "").split(",") if u.strip()}
    if user and user.lower() in names:
        return True
    groups = set(groups or ())
    return ("all" in groups or (flags.get("mod") and "mod" in groups)
            or (flags.get("vip") and "vip" in groups) or (flags.get("sub") and "sub" in groups))


def _role_of(flags):
    if flags.get("broadcaster"):
        return "broadcaster"
    if flags.get("mod"):
        return "mod"
    if flags.get("sub") or flags.get("vip"):
        return "sub"
    return "all"


_BUSY_REPLY = "HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode()


class _BoundedServer(ThreadingHTTPServer):
    """Servidor con un tope de conexiones simultáneas: si se llena, las nuevas se cierran al toque
    en vez de abrir hilos sin fin. Así una ráfaga de pedidos no satura la PC ni el túnel."""
    daemon_threads = True
    request_queue_size = 64
    MAX_CONN = 48

    def __init__(self, *a, **kw):
        self._slots = threading.BoundedSemaphore(self.MAX_CONN)
        super().__init__(*a, **kw)

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            try:
                request.sendall(_BUSY_REPLY)
            except OSError:
                pass
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()


class WebPanelMixin:
    """Arranca/detiene el panel web y atiende a los viewers."""

    # ------------------------------------------------------------------ estado
    def web_init(self):
        self.web_cfg = dict(WEB_DEFAULTS)
        self.web_state = "off"           # off | starting | online | error
        self.web_url = None
        self.web_error = ""
        self.web_terminal_on = False     # nunca se restaura al abrir la app
        self.web_files_on = False        # ídem
        self.web_files = None
        self._web_server = None
        self._web_port = None
        self._web_tunnel = None
        self._web_sessions = {}
        self._web_codes = {}
        self._web_login_hits = {}
        self._web_lock = threading.Lock()
        self._web_jobs = queue.Queue(maxsize=64)
        self._web_snapshot = {"commands": [], "channel": "", "lang": "es"}
        self._web_term_last = {}
        self.web_terminal = None

    def web_load(self, data):
        if not isinstance(data, dict):
            return
        for key in WEB_DEFAULTS:
            if key in data:
                self.web_cfg[key] = data[key]
        for prefix in ("term", "fs"):
            if f"{prefix}_groups" not in data and f"{prefix}_role" in data:
                self.web_cfg[f"{prefix}_groups"] = list(_OLD_ROLE_TO_GROUPS.get(data[f"{prefix}_role"], []))
            groups = self.web_cfg.get(f"{prefix}_groups")
            self.web_cfg[f"{prefix}_groups"] = [g for g in groups if g in GROUPS] if isinstance(groups, list) else []
        perms = dict(WEB_DEFAULTS["fs_perms"])
        if isinstance(data.get("fs_perms"), dict):
            perms.update({k: bool(v) for k, v in data["fs_perms"].items() if k in FS_PERMS})
        elif "fs_upload" in data:
            perms["upload"] = perms["mkdir"] = bool(data["fs_upload"])
        self.web_cfg["fs_perms"] = perms

    def web_fs_perm(self, name):
        return bool(self.web_cfg.get("fs_perms", {}).get(name, False))

    def web_dump(self):
        return dict(self.web_cfg)

    # ------------------------------------------------------------------ arranque / parada
    def web_start(self):
        if self.web_state in ("starting", "online"):
            return
        self.web_error = ""
        try:
            srv = _BoundedServer(("127.0.0.1", 0), self._web_handler())
        except OSError as e:
            self._web_fail(str(e))
            return
        self._web_server = srv
        self._web_port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.web_state = "starting"
        self._web_tick()
        self._web_pump()
        try:
            self._web_tunnel = QuickTunnel(self._web_port,
                                           on_url=lambda url: self.root.after(0, self._web_on_url, url),
                                           on_exit=lambda code: self.root.after(0, self._web_on_tunnel_exit, code))
            self._web_tunnel.start()
        except FileNotFoundError:
            self.web_stop()
            self._web_fail("cloudflared")
            return
        except Exception as e:
            self.web_stop()
            self._web_fail(str(e))
            return
        self.log_sys(f"Panel web: servidor local en 127.0.0.1:{self._web_port}, abriendo túnel…", "sys")
        self.ui_web_changed()

    def _web_fail(self, msg):
        self.web_state = "error"
        self.web_error = msg
        self.ui_web_changed()

    def _web_on_url(self, url):
        """Cloudflare ya dio el link, pero tarda unos segundos en enrutarlo: esperamos a que responda."""
        if self.web_state != "starting":
            return

        def wait_ready():
            deadline = time.time() + 45
            while time.time() < deadline and self.web_state == "starting":
                body = tunnel_probe(url)
                if body and b"mirage" in body:
                    break
                time.sleep(1.5)
            self.root.after(0, self._web_go_online, url)

        threading.Thread(target=wait_ready, daemon=True).start()

    def _web_go_online(self, url):
        if self.web_state != "starting":
            return
        self.web_url = url
        self.web_state = "online"
        self.log_sys(f"🌐 Panel web en línea: {url}", "success")
        if self.web_cfg.get("announce"):
            self.web_announce()
        self.ui_web_changed()

    def _web_on_tunnel_exit(self, code):
        if self.web_state in ("starting", "online"):
            self.log_sys(f"El túnel de Cloudflare se cerró (código {code}).", "error")
            self.web_stop()
            self._web_fail("tunnel")

    def web_stop(self, sync=False):
        """sync=True al cerrar la app, para no dejar cloudflared huérfano."""
        if self._web_tunnel:
            tunnel, self._web_tunnel = self._web_tunnel, None
            if sync:
                tunnel.stop()
            else:
                threading.Thread(target=tunnel.stop, daemon=True).start()
        if self._web_server:
            srv, self._web_server = self._web_server, None
            threading.Thread(target=lambda: (srv.shutdown(), srv.server_close()), daemon=True).start()
        self.web_set_terminal(False, quiet=True)
        self.web_set_files(False, quiet=True)
        with self._web_lock:
            self._web_sessions.clear()
            self._web_codes.clear()
        was_on = self.web_state in ("starting", "online")
        self.web_state = "off"
        self.web_url = None
        if was_on:
            self.log_sys("Panel web detenido. Todas las sesiones se cerraron.", "sys")
        self.ui_web_changed()

    def web_emergency_stop(self):
        """Corte total: terminal, túnel y servidor."""
        if self.web_terminal:
            self.web_terminal.reset()
        self.web_set_files(False, quiet=True)
        self.web_stop()
        self.log_sys("⛔ Corte de emergencia del panel web.", "warn")

    # ------------------------------------------------------------------ terminal
    def web_set_terminal(self, on, quiet=False):
        on = bool(on)
        if on and not self.web_terminal:
            self.web_terminal = SharedTerminal(on_line=self._web_term_echo)
        if self.web_terminal:
            self.web_terminal.shell = self.web_cfg.get("term_shell", "PowerShell")
            self.web_terminal.timeout = max(3, int(self.web_cfg.get("term_timeout", 30) or 30))
        if not on and self.web_terminal:
            self.web_terminal.reset()
        if on != self.web_terminal_on:
            self.web_terminal_on = on
            if not quiet:
                self.log_sys("⚠ Terminal web ACTIVADA." if on else "Terminal web desactivada.", "warn" if on else "sys")
        self.ui_web_changed()

    # ------------------------------------------------------------------ archivos
    def web_set_files(self, on, quiet=False):
        on = bool(on)
        if on:
            root = None
            if self.web_cfg.get("fs_scope") == "folder":
                root = self.web_cfg.get("fs_root") or os.path.expanduser("~")
                if not os.path.isdir(root):
                    root = os.path.expanduser("~")
            self.web_files = FileBrowser(root)
        else:
            self.web_files = None
        if on != self.web_files_on:
            self.web_files_on = on
            if not quiet:
                self.log_sys("⚠ Archivos web ACTIVADOS." if on else "Archivos web desactivados.", "warn" if on else "sys")
        self.ui_web_changed()

    def _web_fs_allowed(self, sess):
        cfg = self.web_cfg
        return _in_groups(sess["flags"], cfg.get("fs_groups"), sess["user"], cfg.get("fs_users"))

    def _web_slot(self, sess, kind, limit):
        """Limita descargas/subidas simultáneas por viewer para no saturar el túnel."""
        key = "slots_" + kind
        with self._web_lock:
            if sess.get(key, 0) >= limit:
                return False
            sess[key] = sess.get(key, 0) + 1
            return True

    def _web_slot_free(self, sess, kind):
        key = "slots_" + kind
        with self._web_lock:
            sess[key] = max(0, sess.get(key, 0) - 1)

    def _web_fs_log(self, sess, action, path):
        self.log_sys(f"[archivos web] @{sess['user']} {action}: {path}", "warn")

    def _web_term_echo(self, kind, text):
        if kind == "cmd":
            self.log_sys(f"[terminal web] {text}", "warn")

    def _web_term_allowed(self, sess):
        cfg = self.web_cfg
        return _in_groups(sess["flags"], cfg.get("term_groups"), sess["user"], cfg.get("term_users"))

    def _web_term_check_line(self, line):
        cfg = self.web_cfg
        if cfg.get("term_mode") == "list":
            allowed = {c.strip().lower() for c in str(cfg.get("term_allowed", "")).split(",") if c.strip()}
            first = line.strip().split(" ", 1)[0].lower()
            if first not in allowed:
                return "not_listed"
        if cfg.get("term_filters", True):
            check = (self.protecciones.check_cmd if cfg.get("term_shell") == "CMD"
                     else self.protecciones.check_powershell)
            if check(line, True):
                return "filtered"
        return None

    # ------------------------------------------------------------------ chat
    def web_announce(self):
        if not self.web_url:
            return False
        text = (f"🌐 Panel de comandos: {self.web_url} — para entrar, escribí en el chat el código que te da la página."
                if self.current_lang == "es" else
                f"🌐 Command panel: {self.web_url} — to join, type the code the page gives you in chat.")
        return self.send_chat(text)

    def web_verify_chat(self, user, code, flags):
        """Un viewer escribió `%web CODIGO` en el chat. Devuelve True si el código era válido."""
        code = (code or "").strip().upper()[:12]
        if not code:
            return False
        now = time.time()
        with self._web_lock:
            sid = self._web_codes.pop(code, None)
            sess = self._web_sessions.get(sid) if sid else None
            if not sess or sess["code_exp"] < now:
                return False
            sess["user"] = user
            sess["flags"] = dict(flags)
            sess["expires"] = now + SESSION_TTL
            sess["code"] = None
        self.log_sys(f"🌐 @{user} entró al panel web.", "sys")
        return True

    # ------------------------------------------------------------------ hilo de Tk
    def _web_tick(self):
        """Foto del estado para los hilos HTTP (cada 1 s, mientras el panel esté activo)."""
        if not self._web_server:
            return
        cmds = []
        overlay_on = {
            "+1": self.ovl_counter_var.get(), "-1": self.ovl_counter_var.get(),
            "heart": self.ovl_heart_var.get(), "hype": self.ovl_hype_var.get(),
            "feed": self.ovl_mascot_var.get(), "pet": self.ovl_mascot_var.get(),
        }
        for name in self.all_command_names():
            cfg = self.command_cfg(name)
            danger = bool(cfg.get("danger", False))
            if danger and not self.web_cfg.get("show_danger"):
                continue
            # Los comandos de overlays no hacen nada si su overlay está cerrado: no los mostramos.
            if not self.is_custom(name) and overlay_on.get(name) is False:
                continue
            points = bool(cfg.get("points_only", False))
            var = self.vars.get(name)
            enabled = bool(var.get()) if var is not None else False
            if not enabled and not points:
                continue
            takes_args = name in ARG_COMMANDS or "{args}" in str(cfg.get("args", ""))
            cmds.append({
                "name": name,
                "desc": {lg: self.command_desc(name, LANG[lg]).replace("\n", " ") for lg in ("es", "en")},
                "kind": (name if name in ARG_COMMANDS else
                         ("custom" if takes_args else "")),
                "role": cfg.get("role", "all"),
                "cooldown": float(cfg.get("cooldown", 0) or 0),
                "last": float(self.last_used.get(name, 0) or 0),
                "points": points,
                "danger": danger,
                "args": takes_args,
                "custom": self.is_custom(name),
            })
        self._web_snapshot = {
            "commands": cmds,
            "channel": self.channel_name or "",
            "connected": self.conn_state == "connected",
            "lang": self.current_lang,
        }
        self._web_prune()
        self.root.after(1000, self._web_tick)

    def _web_pump(self):
        """Ejecuta en el hilo de Tk los pedidos que llegan desde la web."""
        if not self._web_server:
            return
        while True:
            try:
                job, holder, done = self._web_jobs.get_nowait()
            except queue.Empty:
                break
            try:
                holder["result"] = job()
            except Exception as e:
                holder["result"] = {"ok": False, "reason": "error", "detail": str(e)}
            done.set()
        self.root.after(80, self._web_pump)

    def _web_call(self, job, timeout=4.0):
        holder, done = {}, threading.Event()
        try:
            self._web_jobs.put_nowait((job, holder, done))
        except queue.Full:
            return {"ok": False, "reason": "busy"}
        if not done.wait(timeout):
            return {"ok": False, "reason": "busy"}
        return holder.get("result")

    def _web_run_job(self, sess, name, args):
        cfg = self.command_cfg(name)
        if not cfg or (cfg.get("danger") and not self.web_cfg.get("show_danger")):
            return {"ok": False, "reason": "unknown"}
        if cfg.get("points_only"):
            return {"ok": False, "reason": "points"}
        var = self.vars.get(name)
        if var is None or not var.get():
            return {"ok": False, "reason": "off"}
        flags = sess["flags"]
        if ROLE_RANK.get(_role_of(flags), 0) < ROLE_RANK.get(cfg.get("role", "all"), 0):
            return {"ok": False, "reason": "role"}
        left = float(cfg.get("cooldown", 0) or 0) - (time.time() - self.last_used.get(name, 0))
        if left > 0:
            return {"ok": False, "reason": "cooldown", "left": round(left, 1)}
        msg = f"%{name} {args}".strip()
        self.run_command(sess["user"], msg, flags.get("mod", False), flags.get("broadcaster", False),
                         flags.get("sub", False), flags.get("vip", False), False, via="web")
        return {"ok": True}

    # ------------------------------------------------------------------ sesiones
    def _web_prune(self):
        now = time.time()
        with self._web_lock:
            dead = [sid for sid, s in self._web_sessions.items()
                    if (s["user"] is None and s["code_exp"] < now) or (s["user"] and s["expires"] < now)]
            for sid in dead:
                s = self._web_sessions.pop(sid)
                if s.get("code"):
                    self._web_codes.pop(s["code"], None)
            for ip in [ip for ip, hits in self._web_login_hits.items() if not hits or hits[-1] < now - 120]:
                self._web_login_hits.pop(ip, None)

    def _web_new_session(self):
        now = time.time()
        with self._web_lock:
            if len(self._web_sessions) >= MAX_SESSIONS:
                return None
            sid = secrets.token_urlsafe(32)
            code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
            while code in self._web_codes:
                code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
            self._web_sessions[sid] = {"user": None, "flags": {}, "code": code, "code_exp": now + CODE_TTL,
                                       "expires": now + CODE_TTL, "last_run": 0.0}
            self._web_codes[code] = sid
            return sid, code

    def _web_session(self, sid):
        if not sid:
            return None
        with self._web_lock:
            return self._web_sessions.get(sid)

    def _web_login_allowed(self, ip):
        now = time.time()
        with self._web_lock:
            hits = [h for h in self._web_login_hits.get(ip, []) if h > now - 60]
            if len(hits) >= 8:
                self._web_login_hits[ip] = hits
                return False
            hits.append(now)
            self._web_login_hits[ip] = hits
            return True

    # ------------------------------------------------------------------ API pública (hilos HTTP)
    def _web_public_state(self, sess):
        snap = self._web_snapshot
        now = time.time()
        role = _role_of(sess["flags"]) if sess and sess["user"] else None
        cmds = []
        for c in snap["commands"]:
            left = max(0.0, c["cooldown"] - (now - c["last"]))
            item = {k: c[k] for k in ("name", "desc", "kind", "role", "cooldown", "points", "danger", "args")}
            item["left"] = round(left, 1)
            item["allowed"] = bool(role) and not c["points"] and ROLE_RANK.get(role, 0) >= ROLE_RANK.get(c["role"], 0)
            cmds.append(item)
        term = None
        if self.web_terminal_on:
            can = bool(sess and sess["user"] and self._web_term_allowed(sess))
            term = {"allowed": can, "shell": self.web_cfg.get("term_shell", "PowerShell"),
                    "groups": list(self.web_cfg.get("term_groups") or []),
                    "listed": bool(str(self.web_cfg.get("term_users", "")).strip()),
                    "cooldown": int(self.web_cfg.get("term_cooldown", 5) or 0),
                    "mode": self.web_cfg.get("term_mode", "free")}
            if can and self.web_cfg.get("term_mode") == "list":
                term["list"] = [c.strip() for c in str(self.web_cfg.get("term_allowed", "")).split(",") if c.strip()]
        files = None
        if self.web_files_on and self.web_files:
            can = bool(sess and sess["user"] and self._web_fs_allowed(sess))
            files = {"allowed": can, "groups": list(self.web_cfg.get("fs_groups") or []),
                     "listed": bool(str(self.web_cfg.get("fs_users", "")).strip()),
                     "perms": {p: self.web_fs_perm(p) for p in FS_PERMS} if can else {},
                     "upload": self.web_fs_perm("upload"),
                     "max_mb": int(self.web_cfg.get("fs_max_mb", 100) or 100),
                     "home": (self.web_files.home() or "") if can else ""}
        return {
            "files": files,
            "channel": snap["channel"],
            "connected": snap.get("connected", False),
            "lang": snap["lang"],
            "password": bool(self.web_cfg.get("password")),
            "me": ({"user": sess["user"], "role": role} if sess and sess["user"] else None),
            "pending_code": (sess["code"] if sess and not sess["user"] else None),
            "pending_ttl": (max(0, int(sess["code_exp"] - now)) if sess and not sess["user"] else 0),
            "commands": cmds,
            "terminal": term,
        }

    def _web_handler(self):
        app = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "Mirage"
            sys_version = ""
            timeout = 30          # corta conexiones que no mandan nada (slowloris)

            def log_message(self, *args):
                pass

            # ---------------- utilidades
            def _client_ip(self):
                # Detrás del túnel todo llega desde 127.0.0.1; Cloudflare manda la IP del viewer en este
                # encabezado. Solo se usa para limitar intentos y nunca se guarda ni se muestra.
                return self.headers.get("CF-Connecting-IP") or self.client_address[0]

            def _send(self, code, body, ctype="application/json; charset=utf-8"):
                data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy",
                                 "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; "
                                 "connect-src 'self'; img-src 'self' data:; media-src 'self'; base-uri 'none'; form-action 'none'; "
                                 "frame-ancestors 'none'")
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (ConnectionError, socket.error):
                    pass

            def _session(self):
                return app._web_session(self.headers.get("X-Session", ""))

            def _body(self):
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    return None
                if n <= 0 or n > MAX_BODY:
                    return None
                try:
                    data = json.loads(self.rfile.read(n).decode("utf-8"))
                    return data if isinstance(data, dict) else None
                except Exception:
                    return None

            def _host_ok(self):
                # Solo el link del túnel o la propia PC. Frena "DNS rebinding": una página maliciosa
                # que apunte su dominio a 127.0.0.1 para hablarle al panel desde el navegador del streamer.
                host = (self.headers.get("Host") or "").strip().lower()
                host = host[1:].split("]", 1)[0] if host.startswith("[") else host.rsplit(":", 1)[0] if host.count(":") == 1 else host
                if host in ("127.0.0.1", "localhost", "::1") or host.endswith(".trycloudflare.com"):
                    return True
                self._send(421, {"ok": False, "reason": "bad_host"})
                return False

            # ---------------- GET
            def do_GET(self):
                if not self._host_ok():
                    return
                path = self.path.split("?", 1)[0]
                if path in ("/", "/index.html"):
                    return self._send(200, PANEL_HTML.encode("utf-8"), "text/html; charset=utf-8")
                if path == "/api/state":
                    return self._send(200, app._web_public_state(self._session()))
                if path == "/api/ping":
                    return self._send(200, b"mirage", "text/plain; charset=utf-8")
                if path == "/api/term":
                    sess = self._session()
                    if not (app.web_terminal_on and app.web_terminal and sess and sess["user"]
                            and app._web_term_allowed(sess)):
                        return self._send(403, {"ok": False, "reason": "term_denied"})
                    try:
                        since = int(self.path.split("since=", 1)[1].split("&")[0]) if "since=" in self.path else 0
                    except ValueError:
                        since = 0
                    lines, last, more = app.web_terminal.read_since(since)
                    left = max(0.0, float(app.web_cfg.get("term_cooldown", 5) or 0)
                               - (time.time() - app._web_term_last.get(sess["user"], 0)))
                    return self._send(200, {"lines": lines, "last": last, "more": more, "busy": app.web_terminal.queue_size(),
                                            "cwd": app.web_terminal.cwd if sess["flags"].get("broadcaster") else None,
                                            "left": round(left, 1)})
                if path.startswith("/api/fs/"):
                    return self._fs_get(path)
                if path == "/favicon.ico":
                    return self._send(204, b"", "image/x-icon")
                self._send(404, {"ok": False})

            # ---------------- POST
            # ---------------- archivos
            def _query(self):
                return {k: v[0] for k, v in urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "").items()}

            def _fs_session(self, q):
                sess = app._web_session(self.headers.get("X-Session") or q.get("s", ""))
                if not (app.web_files_on and app.web_files and sess and sess["user"] and app._web_fs_allowed(sess)):
                    return None
                return sess

            def _fs_get(self, path):
                q = self._query()
                sess = self._fs_session(q)
                if not sess:
                    return self._send(403, {"ok": False, "reason": "fs_denied"})
                fs = app.web_files
                try:
                    if path == "/api/fs/list":
                        return self._send(200, {"ok": True, **fs.listing(q.get("path", ""))})
                    if path == "/api/fs/text":
                        if not app.web_fs_perm("preview"):
                            return self._send(403, {"ok": False, "reason": "perm_preview"})
                        data = fs.read_text(q.get("path", ""))
                        app._web_fs_log(sess, "leyó", q.get("path", ""))
                        return self._send(200, {"ok": True, **data})
                    if path == "/api/fs/raw":
                        need = "download" if q.get("dl") else "preview"
                        if not app.web_fs_perm(need):
                            return self._send(403, {"ok": False, "reason": "perm_" + need})
                        if not app._web_slot(sess, "dl", 4):
                            return self._send(429, {"ok": False, "reason": "slow_down"})
                        try:
                            return self._send_file(sess, fs, q)
                        finally:
                            app._web_slot_free(sess, "dl")
                except FsError as e:
                    return self._send(404 if e.reason == "not_found" else 403, {"ok": False, "reason": e.reason})
                self._send(404, {"ok": False})

            def _send_file(self, sess, fs, q):
                f, size, ctype, name = fs.open_file(q.get("path", ""))
                with f:
                    start, end, status = 0, max(0, size - 1), 200
                    rng = self.headers.get("Range", "")
                    if rng.startswith("bytes=") and size:
                        try:
                            a, b = rng[6:].split(",")[0].split("-")
                            if a:
                                start, end = int(a), (int(b) if b else size - 1)
                            else:
                                start = max(0, size - int(b))
                            end = min(end, size - 1)
                            if start > end:
                                raise ValueError
                            status = 206
                        except ValueError:
                            self.send_response(416)
                            self.send_header("Content-Range", f"bytes */{size}")
                            self.end_headers()
                            return
                    if start == 0:
                        app._web_fs_log(sess, "descargó" if q.get("dl") else "abrió", q.get("path", ""))
                    length = end - start + 1 if size else 0
                    disp = "attachment" if q.get("dl") else "inline"
                    self.send_response(status)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(length))
                    self.send_header("Accept-Ranges", "bytes")
                    if status == 206:
                        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                    self.send_header("Content-Disposition",
                                     f"{disp}; filename*=UTF-8''{urllib.parse.quote(name)}")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Content-Type-Options", "nosniff")
                    # Un HTML o SVG subido por un viewer no puede correr scripts en el origen del panel.
                    self.send_header("Content-Security-Policy", "sandbox; default-src 'none'; img-src 'self' data:; "
                                                                 "media-src 'self'; style-src 'unsafe-inline'")
                    self.send_header("Referrer-Policy", "no-referrer")
                    self.end_headers()
                    f.seek(start)
                    left = length
                    try:
                        while left > 0:
                            chunk = f.read(min(256 * 1024, left))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            left -= len(chunk)
                    except (ConnectionError, socket.error):
                        pass

            def _fs_upload(self):
                q = self._query()
                sess = self._fs_session(q)
                if not sess:
                    return self._send(403, {"ok": False, "reason": "fs_denied"})
                if not app.web_fs_perm("upload"):
                    return self._send(403, {"ok": False, "reason": "upload_off"})
                if not app._web_slot(sess, "up", 2):
                    return self._send(429, {"ok": False, "reason": "slow_down"})
                try:
                    return self._fs_upload_body(sess, q)
                finally:
                    app._web_slot_free(sess, "up")

            def _fs_upload_body(self, sess, q):
                try:
                    n = int(self.headers.get("Content-Length") or -1)
                except ValueError:
                    n = -1
                limit = int(app.web_cfg.get("fs_max_mb", 100) or 100) * 1024 * 1024
                if n < 0:
                    return self._send(411, {"ok": False, "reason": "bad_request"})
                if n > limit:
                    self.close_connection = True
                    return self._send(413, {"ok": False, "reason": "too_big"})
                try:
                    target = app.web_files.upload_target(q.get("dir", ""), q.get("name", ""))
                except FsError as e:
                    return self._send(400, {"ok": False, "reason": e.reason})
                try:
                    with open(target, "wb") as out:
                        left = n
                        while left > 0:
                            chunk = self.rfile.read(min(256 * 1024, left))
                            if not chunk:
                                raise ConnectionError("cortado")
                            out.write(chunk)
                            left -= len(chunk)
                except PermissionError:
                    return self._send(403, {"ok": False, "reason": "denied"})
                except Exception:
                    try:
                        os.remove(target)
                    except OSError:
                        pass
                    return self._send(400, {"ok": False, "reason": "upload_failed"})
                app._web_fs_log(sess, "subió", target)
                return self._send(200, {"ok": True, "name": os.path.basename(target)})

            def do_POST(self):
                if not self._host_ok():
                    return
                path = self.path.split("?", 1)[0]
                if path == "/api/fs/upload":
                    return self._fs_upload()
                body = self._body()
                if body is None:
                    return self._send(400, {"ok": False, "reason": "bad_request"})

                if path == "/api/session":
                    if not app._web_login_allowed(self._client_ip()):
                        return self._send(429, {"ok": False, "reason": "too_many"})
                    pw = app.web_cfg.get("password") or ""
                    if pw and not hmac.compare_digest(str(body.get("password", "")).encode(), pw.encode()):
                        return self._send(403, {"ok": False, "reason": "bad_password"})
                    created = app._web_new_session()
                    if not created:
                        return self._send(503, {"ok": False, "reason": "full"})
                    sid, code = created
                    return self._send(200, {"ok": True, "session": sid, "code": code, "ttl": CODE_TTL})

                sess = self._session()
                if not sess or not sess["user"]:
                    return self._send(401, {"ok": False, "reason": "not_verified"})

                if path == "/api/run":
                    name = str(body.get("command", "")).strip().lstrip("%").lower()[:40]
                    args = str(body.get("args", ""))[:300].replace("\r", " ").replace("\n", " ")
                    now = time.time()
                    if now - sess["last_run"] < 1.0:
                        return self._send(429, {"ok": False, "reason": "slow_down"})
                    sess["last_run"] = now
                    result = app._web_call(lambda: app._web_run_job(sess, name, args))
                    return self._send(200, result)

                if path in ("/api/fs/mkdir", "/api/fs/run", "/api/fs/delete"):
                    if not (app.web_files_on and app.web_files and app._web_fs_allowed(sess)):
                        return self._send(403, {"ok": False, "reason": "fs_denied"})
                    perm = {"/api/fs/mkdir": "mkdir", "/api/fs/run": "run", "/api/fs/delete": "delete"}[path]
                    if not app.web_fs_perm(perm):
                        return self._send(403, {"ok": False, "reason": "perm_" + perm})
                    now = time.time()
                    if now - sess.get("last_fs", 0) < 1.5:
                        return self._send(429, {"ok": False, "reason": "slow_down"})
                    sess["last_fs"] = now
                    fs = app.web_files
                    try:
                        if perm == "mkdir":
                            target = fs.make_folder(str(body.get("dir", "")), str(body.get("name", ""))[:120])
                            app._web_fs_log(sess, "creó la carpeta", target)
                        elif perm == "run":
                            target = fs.run(str(body.get("path", "")))
                            app._web_fs_log(sess, "EJECUTÓ", target)
                        else:
                            target = fs.delete(str(body.get("path", "")))
                            app._web_fs_log(sess, "BORRÓ", target)
                    except FsError as e:
                        return self._send(400, {"ok": False, "reason": e.reason})
                    return self._send(200, {"ok": True})

                if path == "/api/term":
                    if not (app.web_terminal_on and app.web_terminal and app._web_term_allowed(sess)):
                        return self._send(403, {"ok": False, "reason": "term_denied"})
                    line = str(body.get("line", "")).replace("\r", " ").replace("\n", " ").strip()[:500]
                    if not line:
                        return self._send(400, {"ok": False, "reason": "empty"})
                    user = sess["user"]
                    is_owner = sess["flags"].get("broadcaster", False)
                    left = float(app.web_cfg.get("term_cooldown", 5) or 0) - (time.time() - app._web_term_last.get(user, 0))
                    if left > 0 and not is_owner:
                        return self._send(200, {"ok": False, "reason": "cooldown", "left": round(left, 1)})
                    problem = None if is_owner and app.web_cfg.get("term_mode") != "list" else app._web_term_check_line(line)
                    if problem:
                        return self._send(200, {"ok": False, "reason": problem})
                    if not app.web_terminal.submit(user, line):
                        return self._send(200, {"ok": False, "reason": "queue_full"})
                    app._web_term_last[user] = time.time()
                    return self._send(200, {"ok": True})

                self._send(404, {"ok": False})

        return Handler
