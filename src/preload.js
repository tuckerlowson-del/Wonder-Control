const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('wonder', {
  getSystemInfo: () => ipcRenderer.invoke('system-info'),
  checkUpdates: () => ipcRenderer.invoke('check-updates'),
  downloadUpdate: () => ipcRenderer.invoke('download-update'),
  installUpdate: () => ipcRenderer.invoke('install-update'),
  openExternal: url => ipcRenderer.invoke('open-external',url),
  onUpdateStatus: cb => { const fn=(_e,data)=>cb(data); ipcRenderer.on('update-status',fn); return ()=>ipcRenderer.removeListener('update-status',fn); },
  onUpdateProgress: cb => { const fn=(_e,data)=>cb(data); ipcRenderer.on('update-progress',fn); return ()=>ipcRenderer.removeListener('update-progress',fn); }
});
