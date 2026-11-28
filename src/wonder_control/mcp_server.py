"""Wonder Control MCP stdio server. Uses only Python's standard library."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

APP_VERSION = "0.1.0"
BASE_URL = "http://127.0.0.1:47831"
TOKEN_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "WonderControl" / "bridge.token"

TOOLS = [
    {
        "name": "wonder_pc_status",
        "description": "Read basic status information about the Windows PC running Wonder Control.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "wonder_list_windows",
        "description": "List visible top-level Windows and their titles. This is read-only.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "wonder_launch_app",
        "description": "Request to open one approved Windows app. Wonder Control asks the local user to approve it on the PC.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "app": {"type": "string", "enum": ["notepad", "calculator", "paint", "explorer", "task_manager"]}
            },
            "required": ["app"],
            "additionalProperties": False,
        },
    },
]


def call_local(action: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if not TOKEN_FILE.exists():
        raise RuntimeError("Wonder Control is not running. Open the Wonder Control Windows app first.")
    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    body = json.dumps({"action": action, "arguments": arguments}).encode("utf-8")
    request = urllib.request.Request(
        BASE_URL + "/invoke",
        data=body,
        headers={"Content-Type": "application/json", "X-Wonder-Token": token},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=65) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(detail or f"Local bridge returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Cannot reach Wonder Control. Make sure the Windows app is open.") from exc


def send(message: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(message, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def handle(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    msg_id = message.get("id")
    if method == "notifications/initialized" or method == "notifications/cancelled":
        return None
    if method == "initialize":
        params = message.get("params", {})
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": params.get("protocolVersion", "2025-03-26"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "wonder-control", "version": APP_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = message.get("params", {})
        name = params.get("name")
        args = params.get("arguments", {}) or {}
        try:
            if name == "wonder_pc_status":
                result = call_local("status", {})
            elif name == "wonder_list_windows":
                result = call_local("windows", {})
            elif name == "wonder_launch_app":
                result = call_local("launch_app", args)
            else:
                raise ValueError(f"Unknown tool: {name}")
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }
    if msg_id is not None:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return None


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
            response = handle(message)
            if response is not None:
                send(response)
        except Exception as exc:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}})


if __name__ == "__main__":
    main()
