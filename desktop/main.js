const { app, BrowserWindow, dialog, ipcMain } = require("electron");
const fs = require("fs");
const http = require("http");
const https = require("https");
const path = require("path");

const DEFAULT_CONFIG = {
  backendUrl: "http://localhost:8000",
  frontendUrl: "http://localhost:3000",
  lastRoute: "/",
  windowBounds: { width: 1440, height: 900 },
};

function getConfigPath() {
  return path.join(app.getPath("userData"), "config.json");
}

function loadConfig() {
  try {
    const raw = fs.readFileSync(getConfigPath(), "utf8");
    return { ...DEFAULT_CONFIG, ...JSON.parse(raw) };
  } catch {
    return { ...DEFAULT_CONFIG };
  }
}

function saveConfig(cfg) {
  const p = getConfigPath();
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, JSON.stringify(cfg, null, 2), "utf8");
}

function checkBackendHealth(url) {
  return new Promise((resolve) => {
    try {
      const target = `${String(url || "").replace(/\/$/, "")}/health`;
      const mod = target.startsWith("https://") ? https : http;
      const req = mod.get(target, { timeout: 3000 }, (res) => {
        resolve(res.statusCode >= 200 && res.statusCode < 400);
        res.resume();
      });
      req.on("error", () => resolve(false));
      req.on("timeout", () => {
        req.destroy();
        resolve(false);
      });
    } catch {
      resolve(false);
    }
  });
}

function isAllowedLocalOrBankUrl(value) {
  try {
    const parsed = new URL(value);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return false;
    const h = parsed.hostname.toLowerCase();
    return h === "localhost" || h === "127.0.0.1" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

let mainWindow = null;

async function createWindow() {
  const cfg = loadConfig();
  const bounds = cfg.windowBounds || DEFAULT_CONFIG.windowBounds;

  mainWindow = new BrowserWindow({
    width: Math.max(bounds.width || 1440, 1280),
    height: Math.max(bounds.height || 900, 800),
    x: typeof bounds.x === "number" ? bounds.x : undefined,
    y: typeof bounds.y === "number" ? bounds.y : undefined,
    minWidth: 1280,
    minHeight: 800,
    titleBarStyle: "hiddenInset",
    backgroundColor: "#F8FAFC",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  let healthy = await checkBackendHealth(cfg.backendUrl);
  while (!healthy) {
    const { response } = await dialog.showMessageBox(mainWindow, {
      type: "warning",
      title: "Backend Server Unreachable",
      message: `Unable to reach PRAMAAN backend at ${cfg.backendUrl}.`,
      detail: "Ensure the Docker/backend server is running, then click Retry.",
      buttons: ["Retry", "Continue Anyway"],
      defaultId: 0,
    });
    if (response === 0) {
      healthy = await checkBackendHealth(cfg.backendUrl);
    } else {
      break;
    }
  }

  let allowedOrigin = "http://localhost:3000";
  try {
    allowedOrigin = new URL(cfg.frontendUrl).origin;
  } catch {
    cfg.frontendUrl = DEFAULT_CONFIG.frontendUrl;
  }
  mainWindow.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  mainWindow.webContents.on("will-navigate", (event, targetUrl) => {
    try {
      if (new URL(targetUrl).origin !== allowedOrigin) {
        event.preventDefault();
      }
    } catch {
      event.preventDefault();
    }
  });

  const startUrl = `${cfg.frontendUrl.replace(/\/$/, "")}${cfg.lastRoute || "/"}`;
  mainWindow.loadURL(startUrl);

  mainWindow.on("close", () => {
    const current = loadConfig();
    current.windowBounds = mainWindow.getBounds();
    try {
      const parsed = new URL(mainWindow.webContents.getURL());
      current.lastRoute = parsed.pathname + parsed.search;
    } catch {
      // keep existing lastRoute
    }
    saveConfig(current);
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

ipcMain.handle("config:get", () => loadConfig());
ipcMain.handle("config:set", (_event, patch) => {
  const safePatch = {};
  if (patch && typeof patch.backendUrl === "string" && isAllowedLocalOrBankUrl(patch.backendUrl)) {
    safePatch.backendUrl = patch.backendUrl;
  }
  if (patch && typeof patch.frontendUrl === "string" && isAllowedLocalOrBankUrl(patch.frontendUrl)) {
    safePatch.frontendUrl = patch.frontendUrl;
  }
  if (patch && typeof patch.lastRoute === "string" && patch.lastRoute.startsWith("/") && !patch.lastRoute.startsWith("//")) {
    safePatch.lastRoute = patch.lastRoute;
  }
  const next = { ...loadConfig(), ...safePatch };
  saveConfig(next);
  return next;
});
ipcMain.handle("backend:health", async () => {
  const cfg = loadConfig();
  return { ok: await checkBackendHealth(cfg.backendUrl), backendUrl: cfg.backendUrl };
});

app.whenReady().then(createWindow);
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});
