const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("sentinelDesktop", {
  getConfig: () => ipcRenderer.invoke("config:get"),
  setConfig: (patch) => ipcRenderer.invoke("config:set", patch),
  checkHealth: () => ipcRenderer.invoke("backend:health"),
});
