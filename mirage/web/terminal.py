"""Terminal compartida para el panel web (OPCIONAL y apagada por defecto).

Cada línea se ejecuta en su propio proceso (PowerShell o CMD), de a una por vez, con tiempo
límite. Así un comando colgado no traba la terminal y el streamer siempre puede cortarla.
`cd <carpeta>` se recuerda entre comandos para que se sienta como una consola real.
"""

import collections
import os
import queue
import subprocess
import sys
import threading
import time

_NO_WINDOW = 0x08000000 if sys.platform.startswith("win") else 0
MAX_LINES_PER_CMD = 400
MAX_LINE_LEN = 400
BUFFER = 600
MAX_PER_READ = 200   # líneas por pedido: el viewer que se atrasa se pone al día en varias vueltas


class SharedTerminal:
    def __init__(self, on_line=None):
        self.shell = "PowerShell"
        self.timeout = 30
        self.cwd = os.path.expanduser("~")
        self.lines = collections.deque(maxlen=BUFFER)  # (seq, kind, text)
        self.seq = 0
        self.busy = False
        self.on_line = on_line
        self._lock = threading.Lock()
        self._jobs = queue.Queue(maxsize=20)
        self._proc = None
        self._alive = True
        threading.Thread(target=self._worker, daemon=True).start()

    # ------------------------------------------------------------------ salida
    def emit(self, text, kind="out"):
        text = text.replace("\r", "")[:MAX_LINE_LEN]
        with self._lock:
            self.seq += 1
            self.lines.append((self.seq, kind, text))
        if self.on_line:
            try:
                self.on_line(kind, text)
            except Exception:
                pass

    def read_since(self, since):
        """Devuelve (líneas, última_seq, hay_más). Nunca más de MAX_PER_READ por vez."""
        with self._lock:
            if since > self.seq:          # la terminal se reinició: empezar de cero
                since = 0
            out = [{"n": n, "k": k, "t": t} for n, k, t in self.lines if n > since]
            more = len(out) > MAX_PER_READ
            out = out[:MAX_PER_READ]
            return out, (out[-1]["n"] if out else self.seq), more

    def queue_size(self):
        return self._jobs.qsize() + (1 if self.busy else 0)

    # ------------------------------------------------------------------ entrada
    def submit(self, user, line):
        """Encola una línea. Devuelve False si la cola está llena."""
        try:
            self._jobs.put_nowait((user, line))
            return True
        except queue.Full:
            return False

    def kill_current(self):
        proc = self._proc
        if proc and proc.poll() is None:
            try:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                               capture_output=True, creationflags=_NO_WINDOW, timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def reset(self):
        """Corta lo que esté corriendo y vacía la cola."""
        while True:
            try:
                self._jobs.get_nowait()
            except queue.Empty:
                break
        self.kill_current()
        self.emit("— terminal reiniciada —", "sys")

    def close(self):
        self._alive = False
        self.reset()

    # ------------------------------------------------------------------ ejecución
    def _worker(self):
        while self._alive:
            try:
                user, line = self._jobs.get(timeout=0.5)
            except queue.Empty:
                continue
            self.busy = True
            try:
                self._run(user, line)
            finally:
                self.busy = False

    def _argv(self, line):
        if self.shell == "CMD":
            return ["cmd.exe", "/d", "/c", "chcp 65001>nul & " + line]
        prefix = "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; "
        return ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", prefix + line]

    def _prompt(self):
        """Carpeta actual sin revelar el nombre de usuario de Windows (la carpeta personal se ve como ~)."""
        home = os.path.expanduser("~")
        if os.path.normcase(self.cwd).startswith(os.path.normcase(home)):
            rest = self.cwd[len(home):].strip("\\/")
            return "~" + ("\\" + rest if rest else "")
        return self.cwd

    def _run(self, user, line):
        self.emit(f"{self._prompt()}> {line}   ({user})", "cmd")
        stripped = line.strip()
        low = stripped.lower()
        if low == "cd" or low.startswith("cd ") or low.startswith("set-location ") or low.startswith("chdir "):
            target = stripped.split(" ", 1)[1].strip().strip('"') if " " in stripped else ""
            if not target:
                self.emit(self._prompt())
                return
            new = os.path.abspath(os.path.join(self.cwd, os.path.expandvars(os.path.expanduser(target))))
            if os.path.isdir(new):
                self.cwd = new
                self.emit(self._prompt(), "sys")
            else:
                self.emit(f"No existe la carpeta: {target}", "err")
            return
        try:
            proc = subprocess.Popen(self._argv(line), cwd=self.cwd, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                    creationflags=_NO_WINDOW)
        except Exception as e:
            self.emit(f"Error: {e}", "err")
            return
        self._proc = proc
        timer = threading.Timer(self.timeout, self._on_timeout, args=(proc,))
        timer.daemon = True
        timer.start()
        count = 0
        started = time.time()
        try:
            # readline con límite: una salida binaria sin saltos de línea no llena la memoria.
            for raw in iter(lambda: proc.stdout.readline(8192), b""):
                count += 1
                if count <= MAX_LINES_PER_CMD:
                    self.emit(raw.decode("utf-8", errors="replace").rstrip("\n"))
                elif count == MAX_LINES_PER_CMD + 1:
                    self.emit(f"… salida recortada ({MAX_LINES_PER_CMD} líneas máx.)", "sys")
        except Exception:
            pass
        proc.wait()
        timer.cancel()
        self._proc = None
        if proc.returncode not in (0, None) and time.time() - started < self.timeout:
            self.emit(f"(código de salida {proc.returncode})", "sys")

    def _on_timeout(self, proc):
        if proc.poll() is None:
            self.emit(f"— cortado: pasó el límite de {self.timeout}s —", "err")
            self._proc = proc
            self.kill_current()
