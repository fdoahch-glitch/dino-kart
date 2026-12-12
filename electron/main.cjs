const { app, BrowserWindow, shell, ipcMain } = require("electron");
const path = require("node:path");
const https = require("node:https");
const fs = require("node:fs");
const os = require("node:os");
const { spawn } = require("node:child_process");

const releasePage = "https://github.com/fdoahch-glitch/dino-kart/releases/latest";
const assetPrefix = "https://github.com/fdoahch-glitch/dino-kart/releases/download/";
let updating = false;

function download(url, dest, onProgress, redirects = 0) {
  return new Promise((resolve, reject) => {
    https
      .get(url, { headers: { "User-Agent": "DinoKart" } }, (res) => {
        if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
          res.resume();
          if (redirects > 5) return reject(new Error("demasiadas redirecciones"));
          return resolve(download(res.headers.location, dest, onProgress, redirects + 1));
        }
        if (res.statusCode !== 200) {
          res.resume();
          return reject(new Error("HTTP " + res.statusCode));
        }
        const total = Number(res.headers["content-length"]) || 0;
        let got = 0;
        const out = fs.createWriteStream(dest);
        res.on("data", (chunk) => {
          got += chunk.length;
          if (total) onProgress(Math.round((got * 100) / total));
        });
        res.pipe(out);
        out.on("finish", () =>
          out.close(() => (total && got !== total ? reject(new Error("descarga incompleta")) : resolve())),
        );
        out.on("error", reject);
      })
      .on("error", reject);
  });
}

ipcMain.on("dk-version", (event) => {
  event.returnValue = app.getVersion();
});
ipcMain.on("dk-open", () => {
  shell.openExternal(releasePage).catch(() => {});
});
ipcMain.on("dk-update", async (event, url) => {
  if (updating || typeof url !== "string" || !url.startsWith(assetPrefix)) return;
  updating = true;
  const send = (state, pct) => {
    if (!event.sender.isDestroyed()) event.sender.send("dk-upd", state, pct);
  };
  try {
    const dest = path.join(os.tmpdir(), "Dino-Kart-Chile-Setup.exe");
    send("progress", 0);
    await download(url, dest, (pct) => send("progress", pct));
    send("installing", 100);
    spawn(dest, ["/S", "--updated", "--force-run"], { detached: true, stdio: "ignore" }).unref();
    setTimeout(() => app.quit(), 600);
  } catch (error) {
    console.error("No se pudo actualizar:", error);
    send("error", 0);
    updating = false;
  }
});

function createWindow() {
  const window = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    backgroundColor: "#171b16",
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      preload: path.join(__dirname, "preload.cjs"),
    },
  });

  window.loadFile(path.join(__dirname, "..", "index.html"), {
    query: { appVersion: app.getVersion() },
  });
  window.webContents.setWindowOpenHandler(({ url }) => {
    if (url === releasePage) {
      shell.openExternal(url).catch((error) => {
        console.error("Could not open the update page:", error);
      });
    }
    return { action: "deny" };
  });
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
