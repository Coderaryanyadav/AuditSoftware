const { contextBridge, ipcRenderer } = require("electron");

const ALLOWED_CONFIG_KEYS = new Set(["backendUrl", "frontendUrl", "windowBounds"]);

contextBridge.exposeInMainWorld("pramaanDesktop", {
  getConfig: () => ipcRenderer.invoke("config:get"),
  setConfig: (patch) => {
    if (!patch || typeof patch !== "object") return Promise.reject(new Error("Invalid config patch"));
    const safe = {};
    for (const key of Object.keys(patch)) {
      if (ALLOWED_CONFIG_KEYS.has(key)) safe[key] = patch[key];
    }
    return ipcRenderer.invoke("config:set", safe);
  },
  checkHealth: () => ipcRenderer.invoke("backend:health"),
});
