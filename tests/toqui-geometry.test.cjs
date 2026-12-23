const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const track = JSON.parse(fs.readFileSync(path.join(__dirname, "../assets/tracks/toqui.json"), "utf8"));
const blender = fs.readFileSync(path.join(__dirname, "../art/blender/mundo_toqui.py"), "utf8");

test("Toqui conserva el trazado original y publica el despeje del paso elevado", () => {
  assert.equal(track.originalPoints, 575);
  assert.equal(track.basePointsChecksum, "fa143730");
  assert.equal(track.expectedPoints, track.pts.length);
  assert.equal(track.pts.length, 745);
  assert.ok(Number.isFinite(track.crossingClearance));
  assert.ok(track.crossingClearance >= 6, `despeje vertical insuficiente: ${track.crossingClearance} m`);
});

test("la calzada original y la ampliación tienen intradós y faldones de espesor controlado", () => {
  assert.ok(blender.includes("ROAD_DECK_DEPTH = .8"));
  assert.ok(blender.includes("under_obj = _under.build('pista_inferior'"));
  assert.ok(blender.includes("ext_under_obj = _ext_under.build('pista_extension_inferior'"));
  assert.ok(blender.includes("bot[:, 2] -= ROAD_DECK_DEPTH"));
});

test("la ruta Toqui no vuelve sobre el mismo punto en mitad del recorrido", () => {
  const points = track.pts;
  const minimumIndexGap = 20;
  const samePlaceTolerance = 1.0;
  const sameHeightTolerance = 2.0;
  const returns = [];
  for (let i = 0; i < points.length; i++) {
    for (let j = i + minimumIndexGap; j < points.length; j++) {
      const a = points[i], b = points[j];
      const horizontal = Math.hypot(a[0] - b[0], a[1] - b[1]);
      const vertical = Math.abs(a[2] - b[2]);
      if (horizontal < samePlaceTolerance && vertical < sameHeightTolerance) {
        returns.push({ first: i, second: j, horizontal, vertical });
      }
    }
  }
  assert.deepEqual(returns, [], `la ruta tiene retornos/ramales en puntos repetidos: ${JSON.stringify(returns.slice(0, 5))}`);
  const steps = points.slice(1).map((p, i) => Math.hypot(p[0] - points[i][0], p[1] - points[i][1], p[2] - points[i][2]));
  assert.ok(Math.max(...steps) < 5.5, `hay un corte entre muestras consecutivas: ${Math.max(...steps).toFixed(2)} m`);
});
