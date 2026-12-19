// Servidor local de Dino Kart Chile (juego en navegador + multijugador Socket.IO)
const express = require("express");
const http = require("http");
const socketIO = require("socket.io");
const path = require("path");
const cors = require("cors");
const helmet = require("helmet");

const app = express();
const server = http.createServer(app);
// Por defecto solo mismo origen; para otro origen: ALLOWED_ORIGIN=https://mi-sitio
const allowedOrigin = process.env.ALLOWED_ORIGIN || false;
const io = socketIO(server, {
  cors: {
    origin: allowedOrigin,
    methods: ["GET", "POST"],
  },
});

// Middleware
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'", "'unsafe-inline'", "'wasm-unsafe-eval'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", "data:", "blob:"],
      mediaSrc: ["'self'", "data:", "blob:"],
      workerSrc: ["'self'", "blob:"],
      connectSrc: ["'self'", "data:", "blob:", "ws:", "wss:", "https://api.github.com"],
    },
  },
}));
app.use(cors({ origin: allowedOrigin }));
app.use(express.json({ limit: "10kb" }));

// Almacenamiento en memoria (Map: el roomId viene del cliente y no puede pisar propiedades del objeto)
const rooms = new Map(); // Salas de carrera
const players = new Map(); // Jugadores conectados

// Puerto
const PORT = process.env.PORT || 8080;

// Ruta de health check
app.get("/health", (req, res) => {
  res.json({ status: "ok", timestamp: new Date().toISOString() });
});

// Ruta principal: motor fusionado de Dino Kart
const clientRoot = path.resolve(__dirname, "../");
app.get("/", (req, res) => {
  res.sendFile("index.html", { root: clientRoot });
});

// Solo se publican las carpetas del juego (no package.json, server/, android/, etc.)
for (const dir of ["babylon_libs", "assets"]) {
  app.use("/" + dir, express.static(path.join(clientRoot, dir)));
}

// ---------- Validación y límites ----------
const MAX_ROOMS = 200;
const MAX_PLAYERS_PER_ROOM = 8;
const MIN_LAP_MS = 8000; // una vuelta no puede completarse más rápido que esto
const ROOM_RE = /^[A-Za-z0-9_-]{1,40}$/;
const isObj = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const num = (v, min = -1e6, max = 1e6) =>
  typeof v === "number" && Number.isFinite(v) && v >= min && v <= max ? v : null;
const str = (v, max, fallback) =>
  typeof v === "string" && v.trim() ? v.replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, max) : fallback;
const vec = (v) => {
  if (!isObj(v)) return null;
  const x = num(v.x), y = num(v.y), z = num(v.z);
  return x === null || y === null || z === null ? null : { x, y, z };
};

// Cada handler recibe un data ya validado como objeto; cualquier error se atrapa aquí
// para que un mensaje malformado nunca derribe el proceso.
function safe(socket, bucket, name, fn) {
  socket.on(name, (data, ack) => {
    try {
      const now = Date.now();
      bucket.t = Math.min(120, bucket.t + ((now - bucket.at) / 1000) * 60);
      bucket.at = now;
      if (bucket.t < 1) {
        if (++bucket.drop > 600) socket.disconnect(true);
        return;
      }
      bucket.t -= 1;
      if (!isObj(data)) return;
      fn(data, ack);
    } catch (err) {
      console.error(`Error en "${name}":`, err && err.message);
    }
  });
}

io.on("connection", (socket) => {
  console.log(`🔌 Cliente conectado: ${socket.id}`);
  const bucket = { t: 120, at: Date.now(), drop: 0 }; // 60 mensajes/s sostenidos
  const myRoom = () => {
    for (const room of rooms.values()) if (room.players.has(socket.id)) return room;
    return null;
  };
  const roomOf = (data) => {
    const id = typeof data.roomId === "string" && ROOM_RE.test(data.roomId) ? data.roomId : null;
    const room = id ? rooms.get(id) : null;
    return room && room.players.has(socket.id) ? room : null; // solo salas a las que perteneces
  };

  safe(socket, bucket, "join-race", (data) => {
    const playerName = str(data.playerName, 24, "Jugador");
    const requestedColor = str(data.carColor, 16, "#ffffff");
    const carColor = /^#[0-9a-fA-F]{6}$/.test(requestedColor) ? requestedColor : "#ffffff";
    let roomId = typeof data.roomId === "string" && data.roomId ? data.roomId : null;
    if (roomId !== null && !ROOM_RE.test(roomId)) {
      socket.emit("joined-race", { success: false, error: "roomId inválido" });
      return;
    }
    if (!roomId) roomId = `race-${Date.now()}-${socket.id.slice(0, 4)}`.replace(/[^A-Za-z0-9_-]/g, "");
    if (myRoom()) {
      socket.emit("joined-race", { success: false, error: "ya estás en una sala" });
      return;
    }
    let room = rooms.get(roomId);
    if (!room) {
      if (rooms.size >= MAX_ROOMS) {
        socket.emit("joined-race", { success: false, error: "servidor lleno" });
        return;
      }
      room = { id: roomId, players: new Map(), started: false, finished: false, lapCount: 3 };
      rooms.set(roomId, room);
    }
    if (room.players.size >= MAX_PLAYERS_PER_ROOM || room.started || room.finished) {
      socket.emit("joined-race", { success: false, error: "sala llena o ya iniciada" });
      return;
    }
    socket.join(roomId);
    const playerData = {
      id: socket.id, name: playerName, color: carColor,
      position: { x: 0, y: 0, z: 0 }, rotation: 0, speed: 0,
      lap: 1, lapAt: Date.now(), score: 0, ready: false,
    };
    room.players.set(socket.id, playerData);
    players.set(socket.id, playerData);
    socket.emit("joined-race", {
      success: true, playerId: socket.id, roomId, playerData,
      opponents: [...room.players.values()].filter((p) => p.id !== socket.id),
    });
    socket.to(roomId).emit("opponent-joined", { playerId: socket.id, playerData });
    console.log(`🏁 Jugador ${playerName} se unió a la sala ${roomId}`);
  });

  safe(socket, bucket, "player-position", (data) => {
    const room = roomOf(data);
    if (!room) return;
    const position = vec(data.position), rotation = num(data.rotation, -1e4, 1e4), speed = num(data.speed, -500, 500);
    if (!position || rotation === null || speed === null) return;
    const p = room.players.get(socket.id);
    p.position = position; p.rotation = rotation; p.speed = speed;
    socket.to(room.id).emit("opponent-position", { playerId: socket.id, position, rotation, speed, lap: p.lap });
  });

  safe(socket, bucket, "player-score", (data) => {
    const room = roomOf(data);
    const score = num(data.score, 0, 1e6);
    if (!room || !room.started || room.finished || score === null) return;
    const p = room.players.get(socket.id);
    if (score < p.score || score - p.score > 500) return; // evita retrocesos y saltos imposibles de puntuación
    p.score = score;
    socket.to(room.id).emit("score-update", { playerId: socket.id, score });
  });

  // El servidor ya no confía en el cliente: la vuelta debe ser la siguiente y no puede ser instantánea.
  safe(socket, bucket, "lap-completed", (data) => {
    const room = roomOf(data);
    if (!room || !room.started || room.finished) return;
    const p = room.players.get(socket.id);
    const now = Date.now();
    if (data.lap !== p.lap + 1 || now - p.lapAt < MIN_LAP_MS) return;
    p.lap = data.lap; p.lapAt = now;
    const ranking = [...room.players.values()]
      .sort((a, b) => b.lap - a.lap || b.score - a.score)
      .map((q, i) => ({ position: i + 1, name: q.name, lap: q.lap, score: q.score }));
    if (p.lap > room.lapCount) {
      room.finished = true; room.started = false;
      io.to(room.id).emit("race-finished", { winner: socket.id, ranking });
    } else {
      io.to(room.id).emit("ranking-update", { ranking });
    }
  });

  // La carrera empieza solo cuando TODOS los jugadores de la sala marcaron listo.
  safe(socket, bucket, "ready-start", (data) => {
    const room = roomOf(data);
    if (!room || room.started || room.finished) return;
    room.players.get(socket.id).ready = true;
    if ([...room.players.values()].every((p) => p.ready)) {
      room.started = true;
      const t = Date.now();
      for (const p of room.players.values()) p.lapAt = t;
      io.to(room.id).emit("race-started", { message: "¡La carrera ha comenzado!" });
    }
  });

  socket.on("disconnect", () => {
    try {
      const room = myRoom();
      if (room) {
        const gone = room.players.get(socket.id);
        room.players.delete(socket.id);
        socket.to(room.id).emit("opponent-left", { playerId: socket.id, name: gone.name });
        if (room.players.size === 0) rooms.delete(room.id);
        console.log(`👋 Jugador desconectado: ${gone.name} de la sala ${room.id}`);
      }
      players.delete(socket.id);
    } catch (err) {
      console.error("Error en disconnect:", err && err.message);
    }
  });
});

// Los handlers de proceso solo pertenecen al servidor ejecutado directamente.
// Al importar este módulo desde pruebas no deben tragarse excepciones del runner.
if (require.main === module) {
  process.on("uncaughtException", (err) => {
    console.error("uncaughtException:", err);
    process.exit(1);
  });
  process.on("unhandledRejection", (err) => {
    console.error("unhandledRejection:", err);
    process.exit(1);
  });
}

// Iniciar servidor
server.listen(PORT, () => {
  console.log(`🚀 Servidor multijugador corriendo en http://localhost:${PORT}`);
  console.log(`📊 Health check: http://localhost:${PORT}/health`);
});

// Exportar para testing
module.exports = { app, server, io };
