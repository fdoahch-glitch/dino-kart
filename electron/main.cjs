const { app, BrowserWindow, shell } = require("electron");
const path = require("node:path");

const releasePage = "https://github.com/fdoahch-glitch/dino-kart/releases/latest";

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
