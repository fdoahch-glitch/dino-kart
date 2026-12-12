const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("DinoKartNative", {
  getVersion: () => ipcRenderer.sendSync("dk-version"),
  assetExt: () => ".exe",
  openLatestRelease: () => {
    ipcRenderer.send("dk-open");
    return true;
  },
  downloadAndInstall: (url) => ipcRenderer.send("dk-update", String(url)),
  onUpdate: (cb) => ipcRenderer.on("dk-upd", (_event, state, pct) => cb(state, pct)),
});
