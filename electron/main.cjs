const { app, BrowserWindow, shell, ipcMain } = require("electron");
const path = require("node:path");
const https = require("node:https");
const fs = require("node:fs");
const os = require("node:os");
const { spawn } = require("node:child_process");

const releasePage = "https://github.com/fdoahch-glitch/dino-kart/releases/latest";
const assetPrefix = "https://github.com/fdoahch-glitch/dino-kart/releases/download/";
let updating = false;

// Clave pública (ed25519, SPKI/DER en base64) con la que se firma SHA256SUMS.txt en cada release.
// La clave privada vive solo como secreto UPDATE_SIGN_KEY del repositorio.
const UPDATE_PUBLIC_KEY = "MCowBQYDK2VwAyEA3QX5Rt+fJmX819PLtOBuu07+LIm6jruhJJhMsZhGp7Y=";
const crypto = require("node:crypto");

const faro = require("./faro.cjs");
ipcMain.handle("dk-salas", (event) => (trusted(event) ? faro.salas() : []));
ipcMain.on("dk-salas-fin", (event) => { if (trusted(event)) faro.dejarDeBuscar(); });

// "Abrir sala en este computador": sirve el juego a la red local en el puerto 8080.
ipcMain.handle("dk-host", async (event) => {
  if (!trusted(event)) return { ok: false };
  try {
    process.env.PORT = "8080";
    const { abiertas } = require("../server/server.js");
    faro.anunciar(abiertas);
    const ips = Object.values(os.networkInterfaces())
      .flat()
      .filter((i) => i && i.family === "IPv4" && !i.internal)
      .map((i) => i.address);
    return { ok: true, ips };
  } catch (e) {
    console.error("No se pudo abrir la sala:", e && e.message);
    return { ok: false };
  }
});
const { pathToFileURL } = require("node:url");
const appUrlBase = pathToFileURL(path.join(__dirname, "..")).href;

// Solo se aceptan mensajes IPC de la propia página del juego (archivo local de la app).
function trusted(event) {
  try {
    const url = event.senderFrame && event.senderFrame.url;
    return typeof url === "string" && url.startsWith(appUrlBase);
  } catch (_e) {
    return false;
  }
}

function get(url, handlers, redirects = 0) {
  return new Promise((resolve, reject) => {
    https
      .get(url, { headers: { "User-Agent": "DinoKart" } }, (res) => {
        if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location) {
          res.resume();
          if (redirects > 5) return reject(new Error("demasiadas redirecciones"));
          const next = new URL(res.headers.location, url).href;
          if (!next.startsWith("https://")) return reject(new Error("redirección insegura"));
          return resolve(get(next, handlers, redirects + 1));
        }
        if (res.statusCode !== 200) {
          res.resume();
          return reject(new Error("HTTP " + res.statusCode));
        }
        handlers(res, resolve, reject);
      })
      .on("error", reject);
  });
}

function fetchSmall(url, max = 65536) {
  return get(url, (res, resolve, reject) => {
    const parts = [];
    let size = 0;
    res.on("data", (c) => {
      size += c.length;
      if (size > max) {
        res.destroy();
        reject(new Error("respuesta demasiado grande"));
      } else parts.push(c);
    });
    res.on("end", () => resolve(Buffer.concat(parts)));
    res.on("error", reject);
  });
}

// Descarga a disco y devuelve el SHA-256 del archivo.
function downloadTo(url, dest, onProgress) {
  return get(url, (res, resolve, reject) => {
    const total = Number(res.headers["content-length"]) || 0;
    let got = 0;
    const hash = crypto.createHash("sha256");
    const out = fs.createWriteStream(dest, { mode: 0o700, flags: "wx" });
    res.on("data", (chunk) => {
      got += chunk.length;
      hash.update(chunk);
      if (total) onProgress(Math.round((got * 100) / total));
    });
    res.on("error", (e) => {
      out.destroy();
      reject(e);
    });
    res.pipe(out);
    out.on("error", reject);
    out.on("finish", () =>
      total && got !== total ? reject(new Error("descarga incompleta")) : resolve(hash.digest("hex")),
    );
  });
}

function verifySignature(data, sig) {
  const key = crypto.createPublicKey({
    key: Buffer.from(UPDATE_PUBLIC_KEY, "base64"),
    format: "der",
    type: "spki",
  });
  return crypto.verify(null, data, key, sig);
}

ipcMain.on("dk-version", (event) => {
  event.returnValue = trusted(event) ? app.getVersion() : "";
});
ipcMain.on("dk-open", (event) => {
  if (trusted(event)) shell.openExternal(releasePage).catch(() => {});
});
ipcMain.on("dk-update", async (event, url) => {
  if (!trusted(event) || updating || typeof url !== "string" || !url.startsWith(assetPrefix)) return;
  const m = /^(https:\/\/github\.com\/fdoahch-glitch\/dino-kart\/releases\/download\/v[0-9.]+\/)([A-Za-z0-9._-]+\.exe)$/.exec(url);
  if (!m) return;
  updating = true;
  const send = (state, pct) => {
    if (!event.sender.isDestroyed()) event.sender.send("dk-upd", state, pct);
  };
  let dir = null;
  try {
    send("progress", 0);
    // 1) La lista de hashes debe traer firma válida de nuestra clave.
    const sums = await fetchSmall(m[1] + "SHA256SUMS.txt");
    const sig = await fetchSmall(m[1] + "SHA256SUMS.txt.sig", 1024);
    if (!verifySignature(sums, sig)) throw new Error("firma de SHA256SUMS inválida");
    const line = sums.toString("utf8").split(/\r?\n/).find((l) => l.trim().endsWith("  " + m[2]));
    const expected = line && /^([0-9a-f]{64})  /.exec(line.trim());
    if (!expected) throw new Error("hash no publicado para " + m[2]);
    // 2) Descarga a una carpeta temporal nueva e impredecible y compara el hash.
    dir = fs.mkdtempSync(path.join(os.tmpdir(), "dinokart-"));
    const dest = path.join(dir, m[2]);
    const got = await downloadTo(url, dest, (pct) => send("progress", pct));
    if (got !== expected[1]) throw new Error("el hash del instalador no coincide");
    send("installing", 100);
    spawn(dest, ["/S", "--updated", "--force-run"], { detached: true, stdio: "ignore" }).unref();
    setTimeout(() => app.quit(), 600);
  } catch (error) {
    console.error("No se pudo actualizar:", error);
    if (dir) fs.rmSync(dir, { recursive: true, force: true });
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
