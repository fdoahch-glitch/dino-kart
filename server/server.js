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
app.use(express.json());

// Almacenamiento en memoria de salas y jugadores
const rooms = {}; // Almacena salas de carrera
const players = {}; // Datos de jugadores conectados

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

// Manejo de conexiones Socket.IO
io.on("connection", (socket) => {
  console.log(`🔌 Cliente conectado: ${socket.id}`);

  // Unirse a una sala de carrera
  socket.on("join-race", (data) => {
    const { playerName, carColor } = data;
    let { roomId } = data;

    if (!roomId) {
      roomId = `race-${Date.now()}`;
    }

    if (!rooms[roomId]) {
      rooms[roomId] = {
        id: roomId,
        players: [],
        started: false,
        lapCount: 3,
        currentLap: 0,
      };
    }

    socket.join(roomId);

    // Registrar jugador
    const playerData = {
      id: socket.id,
      name: playerName,
      color: carColor,
      position: { x: 0, y: 0, z: 0, rotation: 0 },
      lap: 1,
      score: 0,
      ready: false,
    };

    players[socket.id] = playerData;

    // Añadir a sala
    if (!rooms[roomId].players.some((p) => p.id === socket.id)) {
      rooms[roomId].players.push(playerData);
    }

    // Enviar confirmación al cliente
    socket.emit("joined-race", {
      success: true,
      playerId: socket.id,
      roomId,
      playerData,
      opponents: rooms[roomId].players.filter((p) => p.id !== socket.id),
    });

    // Notificar a otros jugadores de la nueva conexión
    socket.to(roomId).emit("opponent-joined", {
      playerId: socket.id,
      playerData,
    });

    console.log(`🏁 Jugador ${playerName} se unió a la sala ${roomId}`);
  });

  // Actualizar posición del jugador
  socket.on("player-position", (data) => {
    const { roomId, position, rotation, speed, lap } = data;

    if (rooms[roomId]) {
      const player = rooms[roomId].players.find((p) => p.id === socket.id);
      if (player) {
        player.position = position;
        player.rotation = rotation;
        player.speed = speed;
        player.lap = lap || player.lap;

        // Broadcast posición a otros jugadores
        socket.to(roomId).emit("opponent-position", {
          playerId: socket.id,
          position,
          rotation,
          speed,
          lap,
        });
      }
    }
  });

  // Actualizar puntuación
  socket.on("player-score", (data) => {
    const { roomId, score } = data;

    if (rooms[roomId]) {
      const player = rooms[roomId].players.find((p) => p.id === socket.id);
      if (player) {
        player.score = score;
        socket.to(roomId).emit("score-update", {
          playerId: socket.id,
          score,
        });
      }
    }
  });

  // Actualizar vuelta
  socket.on("lap-completed", (data) => {
    const { roomId, lap } = data;

    if (rooms[roomId]) {
      const player = rooms[roomId].players.find((p) => p.id === socket.id);
      if (player) {
        player.lap = lap;

        // Verificar si terminó la carrera
        if (lap >= rooms[roomId].lapCount) {
          rooms[roomId].started = false;
          socket.to(roomId).emit("race-finished", {
            winner: socket.id,
            ranking: rooms[roomId].players.map((p) => ({
              position: p.lap,
              score: p.score,
              name: p.name,
            })),
          });
        } else {
          // Actualizar ranking parcial
          const sortedPlayers = [...rooms[roomId].players].sort(
            (a, b) => a.lap - b.lap || b.score - a.score,
          );

          socket.to(roomId).emit("ranking-update", {
            ranking: sortedPlayers.map((p) => ({
              position: sortedPlayers.indexOf(p) + 1,
              name: p.name,
              lap: p.lap,
              score: p.score,
            })),
          });
        }
      }
    }
  });

  // Listo para comenzar
  socket.on("ready-start", (data) => {
    const { roomId } = data;

    if (rooms[roomId]) {
      rooms[roomId].started = true;

      // Verificar que todos los jugadores estén listos
      const allReady = rooms[roomId].players.every((p) => p.ready);

      if (allReady) {
        io.to(roomId).emit("race-started", {
          message: "¡La carrera ha comenzado!",
        });
      }
    }
  });

  // Desconectar
  socket.on("disconnect", () => {
    // Encontrar y remover jugador de todas las salas
    for (const roomId in rooms) {
      const room = rooms[roomId];
      const playerIndex = room.players.findIndex((p) => p.id === socket.id);

      if (playerIndex !== -1) {
        const disconnectedPlayer = room.players[playerIndex];
        room.players.splice(playerIndex, 1);

        // Notificar a otros jugadores
        socket.to(roomId).emit("opponent-left", {
          playerId: socket.id,
          name: disconnectedPlayer.name,
        });

        // Si la sala quedó vacía, eliminarla
        if (room.players.length === 0) {
          delete rooms[roomId];
        }

        console.log(
          `👋 Jugador desconectado: ${disconnectedPlayer.name} de la sala ${roomId}`,
        );
      }
    }

    // Limpiar jugador de memoria
    delete players[socket.id];
    console.log("🔌 Cliente desconectado:", socket.id);
  });
});

// Iniciar servidor
server.listen(PORT, () => {
  console.log(`🚀 Servidor multijugador corriendo en http://localhost:${PORT}`);
  console.log(`📊 Health check: http://localhost:${PORT}/health`);
});

// Exportar para testing
module.exports = { app, server, io };
