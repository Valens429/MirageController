"""Explorador de archivos para el panel web (OPCIONAL, apagado por defecto).

Permite a los viewers autorizados navegar carpetas, ver archivos (texto, imágenes, video,
audio) y subir archivos. Pensado para eventos en una máquina virtual.
"""

import mimetypes
import os
import shutil
import string
import subprocess
import time

# Nombres que Windows reserva: un archivo así rompe el Explorador o apunta a un dispositivo.
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}

TEXT_EXT = {".txt", ".log", ".md", ".json", ".xml", ".csv", ".ini", ".cfg", ".conf", ".yml", ".yaml",
            ".py", ".js", ".ts", ".html", ".htm", ".css", ".bat", ".cmd", ".ps1", ".sh", ".c", ".cpp",
            ".h", ".cs", ".java", ".lua", ".sql", ".reg", ".toml", ".nfo", ".srt", ".vbs"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".svg"}
VIDEO_EXT = {".mp4", ".webm", ".mov", ".m4v", ".ogv", ".mkv"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".opus"}
TEXT_PREVIEW_BYTES = 256 * 1024
MAX_ENTRIES = 2000


class FsError(Exception):
    """Error con código corto para la web (not_found, denied, outside, exists…)."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def kind_of(name):
    ext = os.path.splitext(name)[1].lower()
    if ext in TEXT_EXT:
        return "text"
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    if ext in AUDIO_EXT:
        return "audio"
    return "file"


def list_drives():
    if hasattr(os, "listdrives"):
        try:
            return [d.rstrip("\\") + "\\" for d in os.listdrives()]
        except OSError:
            pass
    return [f"{c}:\\" for c in string.ascii_uppercase if os.path.exists(f"{c}:\\")]


class FileBrowser:
    def __init__(self, root=None):
        self.root = os.path.realpath(root) if root else None   # None = toda la PC

    # ------------------------------------------------------------------ rutas
    def resolve(self, path):
        """Convierte la ruta que manda la web en una ruta real, sin salirse de la raíz."""
        path = (path or "").strip().replace("/", "\\")
        if not path:
            return None  # inicio: unidades o la raíz
        if "\x00" in path:
            raise FsError("bad_path")
        if self.root and not os.path.isabs(path):
            path = os.path.join(self.root, path)
        real = os.path.realpath(path)
        if self.root:
            try:
                inside = os.path.commonpath([os.path.normcase(real), os.path.normcase(self.root)]) == os.path.normcase(self.root)
            except ValueError:
                inside = False
            if not inside:
                raise FsError("outside")
        return real

    def home(self):
        return self.root

    # ------------------------------------------------------------------ lectura
    def listing(self, path):
        real = self.resolve(path)
        if real is None and self.root:
            real = self.root
        if real is None:
            drives = [{"name": d, "path": d, "dir": True, "size": None, "mtime": None, "kind": "drive"}
                      for d in list_drives()]
            return {"path": "", "parent": None, "entries": drives, "truncated": False}
        if not os.path.isdir(real):
            raise FsError("not_found")
        entries = []
        try:
            with os.scandir(real) as it:
                for i, e in enumerate(it):
                    if i >= MAX_ENTRIES:
                        break
                    try:
                        is_dir = e.is_dir()
                        st = e.stat()
                        entries.append({"name": e.name, "path": os.path.join(real, e.name), "dir": is_dir,
                                        "size": None if is_dir else st.st_size, "mtime": int(st.st_mtime),
                                        "kind": "dir" if is_dir else kind_of(e.name)})
                    except OSError:
                        continue
        except PermissionError:
            raise FsError("denied")
        except OSError:
            raise FsError("not_found")
        entries.sort(key=lambda x: (not x["dir"], x["name"].lower()))
        rest = os.path.splitdrive(real)[1]
        parent = "" if rest in ("\\", "") else os.path.dirname(real)   # "" = lista de unidades
        if self.root and os.path.normcase(real) == os.path.normcase(self.root):
            parent = None
        return {"path": real, "parent": parent, "entries": entries, "truncated": len(entries) >= MAX_ENTRIES}

    def open_file(self, path):
        real = self.resolve(path)
        if not real or not os.path.isfile(real):
            raise FsError("not_found")
        try:
            size = os.path.getsize(real)
            f = open(real, "rb")
        except PermissionError:
            raise FsError("denied")
        except OSError:
            raise FsError("not_found")
        ctype = mimetypes.guess_type(real)[0] or "application/octet-stream"
        if kind_of(real) == "text":
            ctype = "text/plain; charset=utf-8"
        return f, size, ctype, os.path.basename(real)

    def read_text(self, path):
        f, size, _, name = self.open_file(path)
        with f:
            raw = f.read(TEXT_PREVIEW_BYTES)
        for enc in ("utf-8", "utf-16", "cp1252", "latin-1"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        return {"name": name, "size": size, "text": text, "truncated": size > TEXT_PREVIEW_BYTES}

    # ------------------------------------------------------------------ escritura
    def upload_target(self, folder, name):
        real = self.resolve(folder)
        if real is None:
            real = self.root
        if not real or not os.path.isdir(real):
            raise FsError("not_found")
        name = os.path.basename((name or "").replace("/", "\\").split("\\")[-1]).strip()
        name = "".join(c for c in name if c not in '<>:"|?*' and ord(c) >= 32).strip(" .")
        if not name or name.split(".")[0].upper() in _RESERVED:
            raise FsError("bad_name")
        base, ext = os.path.splitext(name)
        target = os.path.join(real, name)
        n = 1
        while os.path.exists(target):
            target = os.path.join(real, f"{base} ({n}){ext}")
            n += 1
        self.resolve(target)  # vuelve a chequear que siga dentro de la raíz
        return target

    def _protected(self, real):
        """No se puede borrar una unidad entera ni la carpeta compartida misma."""
        if os.path.splitdrive(real)[1] in ("\\", "/", ""):
            return True
        return bool(self.root) and os.path.normcase(real) == os.path.normcase(self.root)

    def run(self, path):
        """Abre o ejecuta el archivo en la PC del streamer (.exe, .bat, .msi, o con su programa)."""
        real = self.resolve(path)
        if not real or not os.path.isfile(real):
            raise FsError("not_found")
        try:
            if os.path.splitext(real)[1].lower() in (".exe", ".com"):
                subprocess.Popen([real], cwd=os.path.dirname(real), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            else:
                os.startfile(real)
        except PermissionError:
            raise FsError("denied")
        except OSError:
            raise FsError("run_failed")
        return real

    def delete(self, path):
        real = self.resolve(path)
        if not real or not os.path.lexists(real):
            raise FsError("not_found")
        if self._protected(real):
            raise FsError("protected")
        try:
            if os.path.isdir(real) and not os.path.islink(real):
                shutil.rmtree(real)
            else:
                os.remove(real)
        except PermissionError:
            raise FsError("denied")
        except OSError:
            raise FsError("delete_failed")
        return real

    def make_folder(self, folder, name):
        target = self.upload_target(folder, name)
        try:
            os.makedirs(target)
        except PermissionError:
            raise FsError("denied")
        return target


def human_time(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))
