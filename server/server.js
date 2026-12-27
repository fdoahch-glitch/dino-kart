// Servidor local de Dino Kart Chile (juego en navegador + multijugador Socket.IO)
const express = require("express");
const http = require("http");
const crypto = require("crypto");
const socketIO = require("socket.io");
const path = require("path");
const cors = require("cors");
const helmet = require("helmet");

// Bajo `node --test` no se escribe en la salida: los avisos se mezclan con el protocolo del corredor y lo rompen.
const log = process.env.NODE_TEST_CONTEXT ? () => {} : console.log;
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
      // en la red de la casa se juega por http://IP:8080: forzar https rompería la carga
      upgradeInsecureRequests: null,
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

// ---------- Salas con código (amigos en la misma red o por internet) ----------
// El servidor solo reparte mensajes, pero valida forma, tamaño y dueño de cada kart.
const salas = new Map(); // code -> { code, host, j: Map(socketId -> {d, listo}), corriendo }
const LETRAS = "ABCDEFGHJKMNPQRSTUVWXYZ";
const entero = (v, min, max) => (Number.isInteger(v) && v >= min && v <= max ? v : null);
const salaDe = (socket) => salas.get(socket.data.sala) || null;
const vistaSala = (s) => ({ code: s.code, host: s.host, j: [...s.j].map(([id, q]) => ({ id, d: q.d, r: !!q.r })) });
// salas a las que todavía se puede entrar, para anunciarlas en la red Wi-Fi
const abiertas = () => [...salas.values()].filter((s) => !s.corriendo && s.j.size < 5).map((s) => ({ c: s.code, k: s.j.size, d: s.j.get(s.host).d }));
const avisar = (s) => io.to("sala:" + s.code).emit("sala", vistaSala(s));
const libre = (s, d) => {
  const usados = new Set([...s.j.values()].map((q) => q.d));
  if (!usados.has(d)) return d;
  for (let i = 0; i < 5; i++) if (!usados.has(i)) return i;
  return null;
};
function revisarListos(s) {
  if (s.esperando && [...s.j.values()].every((q) => q.listo)) {
    s.esperando = false;
    io.to("sala:" + s.code).emit("sala-ya", {});
  }
}
function salirSala(socket) {
  const s = salaDe(socket);
  if (!s) return;
  s.j.delete(socket.id);
  socket.leave("sala:" + s.code);
  socket.data.sala = null;
  if (!s.j.size) return void salas.delete(s.code);
  if (s.host === socket.id) s.host = s.j.keys().next().value;
  avisar(s);
  revisarListos(s);
}
function entrar(socket, s, d, ack) {
  s.j.set(socket.id, { d, listo: false });
  socket.data.sala = s.code;
  socket.join("sala:" + s.code);
  ack({ ok: true, code: s.code, d });
  avisar(s);
}
function eventosSala(socket, bucket) {
  safe(socket, bucket, "sala-crear", (data, ack) => {
    const d = entero(data.d, 0, 4);
    if (typeof ack !== "function" || d === null) return;
    if (salaDe(socket)) return ack({ ok: false, error: "Ya estás en una sala" });
    if (salas.size >= MAX_ROOMS) return ack({ ok: false, error: "Servidor lleno" });
    let code;
    do code = Array.from({ length: 4 }, () => LETRAS[crypto.randomInt(LETRAS.length)]).join("");
    while (salas.has(code));
    const s = { code, host: socket.id, j: new Map(), corriendo: false, esperando: false };
    salas.set(code, s);
    entrar(socket, s, d, ack);
  });
  safe(socket, bucket, "sala-unir", (data, ack) => {
    const d = entero(data.d, 0, 4);
    if (typeof ack !== "function" || d === null) return;
    if (salaDe(socket)) return ack({ ok: false, error: "Ya estás en una sala" });
    const s = typeof data.code === "string" && /^[A-Z]{4}$/.test(data.code) ? salas.get(data.code) : null;
    if (!s) return ack({ ok: false, error: "No existe una sala con ese código" });
    if (s.corriendo) return ack({ ok: false, error: "Esa carrera ya empezó" });
    const dino = libre(s, d);
    if (dino === null) return ack({ ok: false, error: "La sala está llena" });
    entrar(socket, s, dino, ack);
  });
  safe(socket, bucket, "sala-empezar", (data) => {
    const s = salaDe(socket);
    const lvl = entero(data.lvl, 0, 4), df = entero(data.df, 0, 2);
    if (!s || s.host !== socket.id || s.corriendo || lvl === null || df === null) return;
    s.corriendo = true;
    s.esperando = true;
    for (const q of s.j.values()) q.listo = q.r = false;
    io.to("sala:" + s.code).emit("sala-inicio", { lvl, df, j: vistaSala(s).j });
  });
  safe(socket, bucket, "sala-preparado", (data) => {
    const s = salaDe(socket);
    if (!s || s.corriendo) return;
    s.j.get(socket.id).r = data.v === true;
    avisar(s);
  });
  safe(socket, bucket, "sala-listo", () => {
    const s = salaDe(socket);
    if (!s) return;
    s.j.get(socket.id).listo = true;
    revisarListos(s);
  });
  safe(socket, bucket, "sala-volver", () => {
    const s = salaDe(socket);
    if (!s) return;
    s.corriendo = false;
    avisar(s);
  });
  safe(socket, bucket, "sala-datos", (data) => {
    const s = salaDe(socket);
    if (!s || !s.corriendo || !Array.isArray(data.k) || !Array.isArray(data.e) || data.k.length > 5 || data.e.length > 6) return;
    const humanos = new Map([...s.j].map(([id, q]) => [q.d, id]));
    // cada uno mueve su dino; quien creó la sala mueve además a los rivales sin jugador
    const mio = (d) => entero(d, 0, 4) !== null && (humanos.get(d) === socket.id || (s.host === socket.id && !humanos.has(d)));
    const k = data.k.filter((a) => Array.isArray(a) && a.length === 19 && a.every((v) => num(v) !== null) && mio(a[0]));
    const e = data.e
      .filter((q) => isObj(q) && mio(q.d) && (entero(q.it, 0, 11) !== null || q.it === 100))
      .map((q) => ({ d: q.d, it: q.it }));
    socket.to("sala:" + s.code).emit("sala-datos", { k, e });
  });
}

// ---------- Contadores anónimos del juego (sin identificadores) ----------
const EVENTOS = new Set(["abre", "vuelve", "carrera", "carrera_red", "termina", "comparte", "reto_creado", "reto_jugado"]);
const contadores = {};
let medidas = 0, medidasDesde = Date.now();
app.post("/m", express.text({ type: () => true, limit: "40b" }), (req, res) => {
  if (Date.now() - medidasDesde > 60000) { medidas = 0; medidasDesde = Date.now(); }
  if (++medidas <= 600 && EVENTOS.has(req.body)) {
    const dia = new Date().toISOString().slice(0, 10);
    contadores[dia] = contadores[dia] || {};
    contadores[dia][req.body] = (contadores[dia][req.body] || 0) + 1;
    for (const viejo of Object.keys(contadores).sort().slice(0, -60)) delete contadores[viejo];
  }
  res.status(204).end();
});
app.get("/m", (req, res) => res.json(contadores));

io.on("connection", (socket) => {
  log(`🔌 Cliente conectado: ${socket.id}`);
  const bucket = { t: 120, at: Date.now(), drop: 0 }; // 60 mensajes/s sostenidos
  const myRoom = () => {
    for (const room of rooms.values()) if (room.players.has(socket.id)) return room;
    return null;
  };
  eventosSala(socket, bucket);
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
    log(`🏁 Jugador ${playerName} se unió a la sala ${roomId}`);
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
      salirSala(socket);
      const room = myRoom();
      if (room) {
        const gone = room.players.get(socket.id);
        room.players.delete(socket.id);
        socket.to(room.id).emit("opponent-left", { playerId: socket.id, name: gone.name });
        if (room.players.size === 0) rooms.delete(room.id);
        log(`👋 Jugador desconectado: ${gone.name} de la sala ${room.id}`);
      }
      players.delete(socket.id);
    } catch (err) {
      console.error("Error en disconnect:", err && err.message);
    }
  });
});

// Un error imprevisto no debe tumbar el servidor
process.on("uncaughtException", (err) => console.error("uncaughtException:", err));
process.on("unhandledRejection", (err) => console.error("unhandledRejection:", err));

// Iniciar servidor
server.listen(PORT, () => {
  log(`🚀 Servidor multijugador corriendo en http://localhost:${PORT}`);
  log(`📊 Health check: http://localhost:${PORT}/health`);
});

// Exportar para testing
module.exports = { app, server, io, abiertas };
