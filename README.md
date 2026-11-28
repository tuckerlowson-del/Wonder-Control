# Wonder Control

**Your desktop. Under your control.**

Wonder Control is an open-source Windows desktop-control project by Wonder Studios. Windows is the first target; Bazzite Linux support is planned for the BC-250.

## Current status

**Prototype 0.1 — connection foundation.** This first milestone contains:
- A lightweight Python/Tkinter Windows companion app.
- A local-only bridge bound to `127.0.0.1`.
- A separate MCP stdio server for ChatGPT desktop clients that support custom local MCP servers.
- Read-only PC status and visible-window listing.
- App launching for a small allowlist, with a local approval prompt on the PC.
- No OpenAI API key, no external service, no third-party Python packages, and no telemetry.

This is not yet a full remote-desktop tool. Screen streaming, mouse/keyboard control, installer packaging, and Bazzite support are future milestones.

## Requirements

- Windows 10/11
- Python 3.10+ with Tkinter
- ChatGPT desktop client/account that supports local MCP server connections

## Run the Windows app

Open PowerShell in the repository:

```powershell
python .\src\wonder_control\app.py
```

Keep Wonder Control open while using its MCP tools.

## Configure the MCP server

In a ChatGPT desktop client that supports local MCP servers, add a server using:

- **Name:** Wonder Control
- **Transport:** STDIO
- **Command:** `python`
- **Arguments:** `C:\path\to\Wonder-Control\src\wonder_control\mcp_server.py`

The MCP server is a local subprocess. It reads a short-lived local token created by the running app and talks only to `127.0.0.1:47831`. No API key is used. If your ChatGPT plan/client does not expose custom MCP connections, this direct connection cannot be enabled from that client; the app itself still runs locally.

## Safety model

- The HTTP bridge listens only on loopback, not the LAN or public internet.
- Requests require a per-run random token stored in the current Windows user's Local AppData.
- App launching is restricted to an explicit allowlist.
- Each app-launch request requires confirmation in the local Wonder Control window.
- No arbitrary shell, file deletion, password access, or unrestricted keyboard/mouse injection is exposed.

## License

MIT. See [LICENSE](LICENSE).
