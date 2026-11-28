const { app, BrowserWindow, ipcMain, shell } = require('electron');
const os = require('node:os');
const path = require('node:path');
const { autoUpdater } = require('electron-updater');
let win;
let ready = false;
const send = (channel, data) => { if (win && !win.isDestroyed()) win.webContents.send(channel, data); };
function createWindow() {
  win = new BrowserWindow({
    width: 1180, height: 760, minWidth: 900, minHeight: 620,
    backgroundColor: '#0b0e14',
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: true }
  });
  win.loadFile(path.join(__dirname, 'index.html'));
}
app.whenReady().then(() => {
  createWindow();
  autoUpdater.autoDownload = false;
  autoUpdater.autoInstallOnAppQuit = false;
  autoUpdater.on('checking-for-update', () => send('update-status', {status:'checking'}));
  autoUpdater.on('update-available', info => send('update-status', {status:'available', version:info.version}));
  autoUpdater.on('update-not-available', info => send('update-status', {status:'current', version:info.version}));
  autoUpdater.on('download-progress', p => send('update-progress', {percent:Math.round(p.percent)}));
  autoUpdater.on('update-downloaded', info => { ready = true; send('update-status', {status:'downloaded',version:info.version}); });
  autoUpdater.on('error', e => send('update-status', {status:'error',message:e.message}));
  ipcMain.handle('system-info', () => ({platform:process.platform,arch:process.arch,release:os.release(),hostname:os.hostname(),cpu:os.cpus()[0]?.model||'Unknown',cores:os.cpus().length,totalMemory:os.totalmem(),freeMemory:os.freemem(),appVersion:app.getVersion()}));
  ipcMain.handle('check-updates', async () => { if (!app.isPackaged) return {status:'development'}; await autoUpdater.checkForUpdates(); return {status:'checking'}; });
  ipcMain.handle('download-update', async () => { if (!app.isPackaged) return {status:'development'}; await autoUpdater.downloadUpdate(); return {status:'downloading'}; });
  ipcMain.handle('install-update', () => { if (ready) autoUpdater.quitAndInstall(); return {status:ready?'installing':'not-ready'}; });
  ipcMain.handle('open-external', async (_e,url) => { if (typeof url !== 'string' || !/^https:\/\/(github\.com|docs\.github\.com)\//.test(url)) return false; await shell.openExternal(url); return true; });
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length===0) createWindow(); });
});
app.on('window-all-closed', () => { if (process.platform!=='darwin') app.quit(); });
