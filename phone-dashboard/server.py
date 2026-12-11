#!/usr/bin/env python3
"""Serveur local pour le tableau de bord du telephone.

Ecoute uniquement sur 127.0.0.1 (pas d'acces depuis le reseau).
Communique avec le telephone via adb (debogage USB active).

Lancement : python server.py
Puis ouvrir http://127.0.0.1:8765 dans le navigateur.
"""

import json
import os
import re
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8765
ADB = "adb"

PHOTO_DIRS = [
    "/sdcard/DCIM/Camera",
    "/sdcard/DCIM",
    "/sdcard/Pictures",
]

_photo_cache = {}
_photo_cache_lock = threading.Lock()
_tmp_dir = Path(tempfile.gettempdir()) / "phone_dashboard"
_tmp_dir.mkdir(exist_ok=True)


def run_adb(*args, timeout=20):
    result = subprocess.run(
        [ADB, *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "adb a echoue")
    return result.stdout


def device_online():
    try:
        out = run_adb("devices")
    except (RuntimeError, FileNotFoundError, subprocess.TimeoutExpired):
        return False
    lines = [l for l in out.splitlines()[1:] if l.strip()]
    return any(l.split()[1] == "device" for l in lines if len(l.split()) >= 2)


def list_photos():
    photos = []
    for d in PHOTO_DIRS:
        try:
            out = run_adb(
                "shell", f"ls -l {d} 2>/dev/null"
            )
        except RuntimeError:
            continue
        for line in out.splitlines():
            parts = line.split()
            if len(parts) < 7 or not parts[0].startswith("-"):
                continue
            name = parts[-1]
            if not re.search(r"\.(jpe?g|png|gif|webp|mp4|mov)$", name, re.I):
                continue
            photos.append({
                "name": name,
                "dir": d,
                "size": int(parts[4]) if parts[4].isdigit() else 0,
                "date": " ".join(parts[5:7]),
            })
    photos.sort(key=lambda p: p["date"], reverse=True)
    return photos


def pull_photo(dir_path, name):
    key = (dir_path, name)
    local = _tmp_dir / re.sub(r"[^A-Za-z0-9._-]", "_", f"{dir_path.strip('/').replace('/', '_')}__{name}")
    with _photo_cache_lock:
        if key in _photo_cache and local.exists():
            return local
    run_adb("pull", f"{dir_path}/{name}", str(local), timeout=120)
    with _photo_cache_lock:
        _photo_cache[key] = str(local)
    return local


def list_sms(box="inbox", limit=50):
    out = run_adb(
        "shell",
        "content query --uri content://sms/%s "
        "--projection address,body,date --sort 'date DESC'" % box,
    )
    messages = []
    for line in out.splitlines():
        row = dict(re.findall(r"(\w+)=((?:[^,]|,\s)*?)(?:, |\Z)", line))
        body = row.get("body", "").replace("\\n", "\n")
        messages.append({
            "from": row.get("address", "?"),
            "body": body,
            "date": row.get("date", ""),
        })
        if len(messages) >= limit:
            break
    return messages


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _json(self, data, code=200):
        payload = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = self.path.split("?")[0]
        try:
            if path == "/" or path == "/index.html":
                self._serve_file(Path(__file__).parent / "index.html", "text/html; charset=utf-8")
            elif path == "/api/status":
                self._json({"online": device_online()})
            elif path == "/api/photos":
                self._json({"photos": list_photos()})
            elif path == "/api/sms":
                self._json({"sms": list_sms()})
            elif path == "/api/photo":
                name = self.path.split("name=", 1)[1] if "name=" in self.path else ""
                dir_path = self.path.split("dir=", 1)[1].split("&")[0] if "dir=" in self.path else ""
                if not name or "/" in name or ".." in name or not dir_path.startswith("/sdcard/"):
                    self._json({"error": "requete invalide"}, 400)
                    return
                local = pull_photo(dir_path, name)
                ext = local.suffix.lower()
                ctype = "image/jpeg" if ext in (".jpg", ".jpeg") else "video/mp4" if ext == ".mp4" else "application/octet-stream"
                self._serve_file(local, ctype)
            else:
                self._json({"error": "introuvable"}, 404)
        except (RuntimeError, FileNotFoundError, subprocess.TimeoutExpired) as e:
            self._json({"error": str(e)}, 500)

    def do_POST(self):
        path = self.path.split("?")[0]
        if path != "/open":
            self._json({"error": "introuvable"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            target = json.loads(self.rfile.read(length) or b"{}").get("target", "")
            if target == "bluetooth":
                if os.name == "nt":
                    os.startfile("ms-settings:bluetooth")
            elif target == "phonelink":
                if os.name == "nt":
                    os.startfile("ms-phone:")
            else:
                self._json({"error": "cible inconnue"}, 400)
                return
            self._json({"ok": True})
        except (OSError, json.JSONDecodeError) as e:
            self._json({"error": str(e)}, 500)

    def _serve_file(self, file_path, ctype):
        try:
            data = file_path.read_bytes()
        except OSError:
            self._json({"error": "fichier introuvable"}, 404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    print(f"Tableau de bord : http://{HOST}:{PORT}")
    print("Branche le telephone en USB (debogage USB active) puis ouvre l'adresse.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
