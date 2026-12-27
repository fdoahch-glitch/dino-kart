// Salas que aparecen solas en la red Wi-Fi: el mismo "faro" UDP que usa la app de Android (Faro.java).
const dgram = require("node:dgram");
const os = require("node:os");

const PUERTO = 47778;
const local = (ip) => /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.)/.test(ip);

function destinos() {
  const l = new Set(["255.255.255.255"]);
  for (const i of Object.values(os.networkInterfaces()).flat()) {
    if (!i || i.family !== "IPv4" || i.internal) continue;
    const ip = i.address.split(".").map(Number);
    const mascara = i.netmask.split(".").map(Number);
    l.add(ip.map((v, n) => (v | (~mascara[n] & 255))).join("."));
  }
  return [...l];
}

let anuncio = null;
function anunciar(abiertas) {
  if (anuncio) return;
  const s = dgram.createSocket("udp4");
  s.on("error", () => {});
  s.bind(() => s.setBroadcast(true));
  anuncio = setInterval(() => {
    for (const sala of abiertas()) {
      const b = Buffer.from(JSON.stringify({ dk: 1, ...sala }));
      for (const ip of destinos()) s.send(b, PUERTO, ip, () => {});
    }
  }, 1000);
}

let oido = null;
const vistas = new Map();
function salas() {
  if (!oido) {
    oido = dgram.createSocket({ type: "udp4", reuseAddr: true });
    oido.on("error", dejarDeBuscar);
    oido.on("message", (msg, de) => {
      if (msg.length > 512 || !local(de.address)) return;
      let o;
      try { o = JSON.parse(msg); } catch { return; }
      if (!o || o.dk !== 1 || !/^[A-Z]{4}$/.test(o.c) || ![0, 1, 2, 3, 4].includes(o.d)) return;
      if (!vistas.has(o.c) && vistas.size >= 12) return;
      vistas.set(o.c, { c: o.c, ip: de.address, k: o.k >= 1 && o.k <= 4 ? o.k : 1, d: o.d, t: Date.now() });
    });
    oido.bind(PUERTO);
  }
  for (const [c, v] of vistas) if (Date.now() - v.t > 5000) vistas.delete(c);
  return [...vistas.values()].map(({ c, ip, k, d }) => ({ c, ip, k, d }));
}
function dejarDeBuscar() {
  if (oido) { try { oido.close(); } catch { /* ya estaba cerrado */ } }
  oido = null;
  vistas.clear();
}

module.exports = { anunciar, salas, dejarDeBuscar };
