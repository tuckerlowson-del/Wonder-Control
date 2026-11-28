# Wonder Control

**Your desktop. Under your control.**

Wonder Control is an open-source desktop control centre by Wonder Studios. Windows is the first target; Bazzite Linux support is planned for the AMD BC-250.

## Current build
- Electron desktop app with a dark Wonder Studios interface.
- Secure renderer boundary: context isolation, sandboxing, and Node integration disabled.
- Read-only local system information.
- GitHub Releases update checks. Downloads and installation require user confirmation.
- GitHub Actions builds the Windows x64 NSIS installer in the cloud.
- ChatGPT MCP bridge and desktop-control tools are not connected yet.

## Build locally
Requires Node.js 22 or newer.
```bash
npm install
npm start
npm run dist
```

## GitHub Actions
Run **Actions → Build Wonder Control for Windows → Run workflow** to create a test installer. The installer is uploaded as a workflow artifact.

To publish an updater-compatible release, push a version tag such as `v0.2.0`. The workflow publishes the installer and electron-updater metadata to GitHub Releases.

## Security and privacy
The renderer cannot access Node.js or the filesystem directly. Main-process operations use a narrow preload API. System information is read locally. No OpenAI API key or API billing is used. The planned ChatGPT connection uses an MCP bridge, which is not implemented in this build.

## License
MIT
