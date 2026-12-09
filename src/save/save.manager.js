// Save Manager - Persistencia de progreso en localStorage
class SaveManager {
  constructor() {
    this.key = "boomKartsSave";
  }

  load() {
    try {
      const raw = localStorage.getItem(this.key);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      console.warn("⚠️ No se pudo cargar el guardado:", e);
      return null;
    }
  }

  save(data) {
    try {
      localStorage.setItem(this.key, JSON.stringify(data));
    } catch (e) {
      console.warn("⚠️ No se pudo guardar:", e);
    }
  }

  clear() {
    localStorage.removeItem(this.key);
  }
}

window.SaveManager = SaveManager;
