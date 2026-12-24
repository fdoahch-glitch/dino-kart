// Las cinco pistas salen del mismo molde de Blender: largo, vuelo, tunel y separacion entre tramos.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

for (const id of ["hornitos", "tolar", "toqui", "loma", "guido"]) {
  test("la pista " + id + " tiene una vuelta de un minuto, vuelo, túnel y tramos separados", () => {
    const t = JSON.parse(fs.readFileSync(path.join(__dirname, "../assets/tracks/" + id + ".json"), "utf8"));
    assert.equal(t.id, id);
    assert.ok(t.largo >= 2400 && t.largo <= 2700, "largo " + t.largo);
    assert.ok(t.pts.every(p => p.length === 3 && p.every(Number.isFinite)));
    assert.ok(t.glides.length >= 1 && t.glides.every(([a, b]) => a < b && b < t.pts.length), "falta vuelo");
    assert.ok(Array.isArray(t.tunnel) && t.jumps.length >= 3 && t.boxes.length >= 6 && t.pads.length >= 8);
    const n = t.pts.length;
    for (let i = 0; i < n; i++) {
      for (let j = i + 40; j < n; j++) {
        if (n - (j - i) < 40) continue;
        const d = Math.hypot(t.pts[i][0] - t.pts[j][0], t.pts[i][2] - t.pts[j][2]);
        assert.ok(d >= 34, "tramos " + i + " y " + j + " a " + d.toFixed(1) + " m");
      }
    }
  });
}
