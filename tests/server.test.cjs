// Pruebas del servidor multijugador: mensajes malformados, claves peligrosas y lógica de carrera.
process.env.PORT = "0";
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const { createRequire } = require("node:module");
const req = createRequire(path.join(__dirname, "..", "server", "server.js"));
const { io: ioc } = req("socket.io-client");
const { server, io } = require("../server/server.js");

let url;
const clients = [];
const connect = () =>
  new Promise((resolve) => {
    const c = ioc(url, { transports: ["websocket"], forceNew: true });
    clients.push(c);
    c.on("connect", () => resolve(c));
  });
const once = (c, ev, ms = 1500) =>
  new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error("timeout " + ev)), ms);
    c.once(ev, (d) => (clearTimeout(t), resolve(d)));
  });
const silent = (c, ev, ms = 400) => new Promise((resolve) => { let got = false; c.once(ev, () => (got = true)); setTimeout(() => resolve(!got), ms); });

test.before(async () => {
  if (!server.listening) await once(server, "listening", 3000).catch(() => {});
  await new Promise((r) => (server.listening ? r() : server.once("listening", r)));
  url = "http://localhost:" + server.address().port;
});
test.after(() => { clients.forEach((c) => c.close()); io.close(); server.close(); });

test("mensajes malformados no tumban el servidor", async () => {
  const c = await connect();
  for (const ev of ["join-race", "player-position", "player-score", "lap-completed", "ready-start"]) {
    c.emit(ev); c.emit(ev, null); c.emit(ev, 5); c.emit(ev, "x"); c.emit(ev, []); c.emit(ev, {});
  }
  const d = await connect();
  d.emit("join-race", { playerName: "ok", roomId: "sala-ok" });
  const r = await once(d, "joined-race");
  assert.equal(r.success, true);
});

test("roomId con formato inválido se rechaza; nombres de propiedades del objeto son seguros", async () => {
  for (const bad of ["../x", "a b", "x".repeat(60), "toString "]) {
    const c = await connect();
    c.emit("join-race", { playerName: "p", roomId: bad });
    const r = await once(c, "joined-race");
    assert.equal(r.success, false, "debía rechazar " + bad);
  }
  for (const odd of ["__proto__", "constructor", "hasOwnProperty"]) {
    const c = await connect();
    c.emit("join-race", { playerName: "p", roomId: odd });
    assert.equal((await once(c, "joined-race")).success, true, odd + " debe funcionar sin romper nada");
    c.emit("player-position", { roomId: odd, position: { x: 1, y: 0, z: 2 }, rotation: 0, speed: 3 });
  }
});

test("la carrera empieza solo cuando todos están listos", async () => {
  const a = await connect(), b = await connect();
  a.emit("join-race", { playerName: "A", roomId: "r-listos" });
  await once(a, "joined-race");
  b.emit("join-race", { playerName: "B", roomId: "r-listos" });
  await once(b, "joined-race");
  a.emit("ready-start", { roomId: "r-listos" });
  assert.ok(await silent(b, "race-started"), "no debe empezar con uno solo listo");
  const p = once(b, "race-started");
  b.emit("ready-start", { roomId: "r-listos" });
  await p;
});

test("un cliente no puede declararse ganador ni usar salas ajenas", async () => {
  const a = await connect(), x = await connect();
  a.emit("join-race", { playerName: "A", roomId: "r-ganar" });
  await once(a, "joined-race");
  a.emit("ready-start", { roomId: "r-ganar" });
  await once(a, "race-started");
  a.emit("lap-completed", { roomId: "r-ganar", lap: 99 });
  a.emit("lap-completed", { roomId: "r-ganar", lap: 2 }); // demasiado rápido
  assert.ok(await silent(a, "race-finished") && await silent(a, "ranking-update"));
  x.emit("player-score", { roomId: "r-ganar", score: 5 }); // x no pertenece a la sala
  assert.ok(await silent(a, "score-update"));
});

test("health responde ok", async () => {
  const r = await fetch(url + "/health");
  assert.equal((await r.json()).status, "ok");
});

test("la puntuación multijugador no admite retrocesos ni saltos imposibles", async () => {
  const a = await connect(), b = await connect();
  a.emit("join-race", { playerName: "A", roomId: "r-score", carColor: "red;position:fixed" });
  const joined = await once(a, "joined-race");
  assert.equal(joined.playerData.color, "#ffffff");
  b.emit("join-race", { playerName: "B", roomId: "r-score" });
  await once(b, "joined-race");
  const started = once(b, "race-started");
  a.emit("ready-start", { roomId: "r-score" });
  b.emit("ready-start", { roomId: "r-score" });
  await started;
  a.emit("player-score", { roomId: "r-score", score: 100 });
  assert.equal((await once(b, "score-update")).score, 100);
  a.emit("player-score", { roomId: "r-score", score: 50 });
  assert.ok(await silent(b, "score-update"));
  a.emit("player-score", { roomId: "r-score", score: 900 });
  assert.ok(await silent(b, "score-update"));
});
