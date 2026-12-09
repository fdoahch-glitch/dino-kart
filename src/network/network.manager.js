// Network Manager - Cliente Socket.IO para multijugador
class NetworkManager {
  constructor() {
    this.socket = null;
    this.roomId = null;
    this.playerId = null;
  }

  connect(url = "http://localhost:8080") {
    try {
      this.socket = io(url);
      this.socket.on("connect", () => console.log("🔌 Conectado"));
      this.socket.on("disconnect", () => console.log("🔌 Desconectado"));
    } catch (e) {
      console.warn("⚠️ No se pudo conectar:", e);
    }
    return this.socket;
  }

  joinRace(roomId, playerName, carColor) {
    if (!this.socket) this.connect();
    this.socket.emit("join-race", { roomId, playerName, carColor });
    this.socket.on("joined-race", (data) => {
      this.roomId = data.roomId;
      this.playerId = data.playerId;
    });
  }

  sendPosition(position, rotation, speed, lap) {
    if (!this.socket || !this.roomId) return;
    this.socket.emit("player-position", {
      roomId: this.roomId,
      position,
      rotation,
      speed,
      lap,
    });
  }

  sendScore(score) {
    if (!this.socket || !this.roomId) return;
    this.socket.emit("player-score", { roomId: this.roomId, score });
  }

  sendLap(lap) {
    if (!this.socket || !this.roomId) return;
    this.socket.emit("lap-completed", { roomId: this.roomId, lap });
  }
}

window.NetworkManager = NetworkManager;
