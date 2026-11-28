"""Wonder Control Windows companion app.

Runs a loopback-only HTTP bridge for the separate MCP stdio process.
No cloud service, telemetry, API key, or external dependency is used.
"""
from __future__ import annotations

import json
import os
import platform
import queue
import secrets
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

APP_NAME = "Wonder Control"
APP_VERSION = "0.1.0"
HOST = "127.0.0.1"
PORT = 47831
STATE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "WonderControl"
TOKEN_FILE = STATE_DIR / "bridge.token"

APP_ALLOWLIST = {
    "notepad": ("Notepad", ["notepad.exe"]),
    "calculator": ("Calculator", ["calc.exe"]),
    "paint": ("Paint", ["mspaint.exe"]),
    "explorer": ("File Explorer", ["explorer.exe"]),
    "task_manager": ("Task Manager", ["taskmgr.exe"]),
}

requests: queue.Queue = queue.Queue()


def windows_status() -> dict[str, Any]:
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "os": platform.platform(),
        "hostname": platform.node(),
        "bridge": "online",
        "network_scope": "localhost only",
    }


def visible_windows() -> list[dict[str, Any]]:
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    results: list[dict[str, Any]] = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd: int, _lparam: int) -> bool:
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value.strip()
                if title:
                    results.append({"window_id": int(hwnd), "title": title})
        return True

    user32.EnumWindows(callback_type(callback), 0)
    return results[:100]


class BridgeHandler(BaseHTTPRequestHandler):
    server_version = "WonderControlLocal/0.1"

    def log_message(self, _format: str, *_args: Any) -> None:
        return

    def _reply(self, status: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            self._reply(403, {"error": "Local connections only"})
            return
        if self.path == "/health":
            self._reply(200, {"ok": True, "app": APP_NAME, "version": APP_VERSION})
        else:
            self._reply(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.client_address[0] not in ("127.0.0.1", "::1"):
            self._reply(403, {"error": "Local connections only"})
            return
        if self.path != "/invoke":
            self._reply(404, {"error": "Not found"})
            return
        supplied = self.headers.get("X-Wonder-Token", "")
        expected = TOKEN_FILE.read_text(encoding="utf-8").strip() if TOKEN_FILE.exists() else ""
        if not expected or not secrets.compare_digest(supplied, expected):
            self._reply(401, {"error": "Local bridge authentication failed"})
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 16384)
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            action = str(payload.get("action", ""))
            if action not in ("status", "windows", "launch_app"):
                self._reply(400, {"error": "Action is not allowed"})
                return
            event = threading.Event()
            item = {"action": action, "arguments": payload.get("arguments", {}), "event": event, "result": None}
            requests.put(item)
            if not event.wait(60):
                self._reply(504, {"error": "Timed out waiting for local approval"})
                return
            result = item["result"] or {"error": "No result"}
            self._reply(200 if "error" not in result else 400, result)
        except Exception as exc:
            self._reply(400, {"error": str(exc)})


class WonderControlApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Wonder Control")
        self.root.geometry("760x520")
        self.root.minsize(640, 440)
        self.root.configure(bg="#0b1220")
        self.server: ThreadingHTTPServer | None = None
        self.server_thread: threading.Thread | None = None
        self._build_ui()
        self._start_bridge()
        self.root.after(100, self._process_requests)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0b1220")
        style.configure("TLabel", background="#0b1220", foreground="#e7eefb", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 23), foreground="#ffffff")
        style.configure("Sub.TLabel", foreground="#8da4c4")
        style.configure("TButton", font=("Segoe UI Semibold", 10), padding=8)
        outer = ttk.Frame(self.root, padding=24)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="WONDER STUDIOS", style="Sub.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Wonder Control", style="Title.TLabel").pack(anchor="w", pady=(4, 2))
        ttk.Label(outer, text="Your desktop. Under your control.", style="Sub.TLabel").pack(anchor="w")
        self.status_var = tk.StringVar(value="Starting local bridge…")
        status = tk.Label(outer, textvariable=self.status_var, bg="#102b2a", fg="#7ee7c2",
                          font=("Segoe UI Semibold", 10), padx=12, pady=9, anchor="w")
        status.pack(fill="x", pady=(22, 16))
        ttk.Label(outer, text="Connection", font=("Segoe UI Semibold", 12)).pack(anchor="w")
        ttk.Label(outer, text="ChatGPT connects through an MCP stdio bridge. This app accepts requests only from this PC (127.0.0.1).",
                  wraplength=690, style="Sub.TLabel").pack(anchor="w", pady=(6, 14))
        ttk.Label(outer, text="Activity", font=("Segoe UI Semibold", 12)).pack(anchor="w")
        self.log = tk.Text(outer, height=12, bg="#101b2d", fg="#d9e6f8", insertbackground="white",
                           relief="flat", font=("Consolas", 9), padx=12, pady=10, state="disabled")
        self.log.pack(fill="both", expand=True, pady=(8, 12))
        ttk.Label(outer, text="MVP 0.1 • Windows • Local-only • No API key • No telemetry",
                  style="Sub.TLabel").pack(anchor="w")

    def _log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _start_bridge(self) -> None:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(secrets.token_urlsafe(32), encoding="utf-8")
        self.server = ThreadingHTTPServer((HOST, PORT), BridgeHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()
        self.status_var.set(f"LOCAL BRIDGE ONLINE  •  http://{HOST}:{PORT}")
        self._log("Local bridge started. Waiting for ChatGPT MCP connection.")
        self._log("No external network listener is open.")

    def _process_requests(self) -> None:
        try:
            while True:
                item = requests.get_nowait()
                action = item["action"]
                args = item["arguments"] or {}
                try:
                    if action == "status":
                        item["result"] = windows_status()
                        self._log("Read: PC status")
                    elif action == "windows":
                        item["result"] = {"windows": visible_windows()}
                        self._log("Read: visible window list")
                    elif action == "launch_app":
                        alias = str(args.get("app", "")).lower().strip()
                        if alias not in APP_ALLOWLIST:
                            item["result"] = {"error": "App is not on the approved list. Allowed: " + ", ".join(APP_ALLOWLIST)}
                        else:
                            label, command = APP_ALLOWLIST[alias]
                            approved = messagebox.askyesno(
                                "Wonder Control permission",
                                f"ChatGPT requested to open {label}.\n\nAllow this action?",
                                parent=self.root,
                            )
                            if approved:
                                subprocess.Popen(command, close_fds=True)
                                item["result"] = {"opened": label, "approved_locally": True}
                                self._log(f"Approved: opened {label}")
                            else:
                                item["result"] = {"error": "Denied locally by the user"}
                                self._log(f"Denied: open {label}")
                except Exception as exc:
                    item["result"] = {"error": str(exc)}
                finally:
                    item["event"].set()
        except queue.Empty:
            pass
        self.root.after(100, self._process_requests)

    def close(self) -> None:
        self.status_var.set("Stopping local bridge…")
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        try:
            TOKEN_FILE.unlink(missing_ok=True)
        except OSError:
            pass
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    WonderControlApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
