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
  assert.equal(track.pts.length, 746);
  assert.ok(Number.isFinite(track.crossingClearance));
  assert.ok(track.crossingClearance >= 6, `despeje vertical insuficiente: ${track.crossingClearance} m`);
});

test("la calzada original y la ampliación tienen intradós y faldones de espesor controlado", () => {
  assert.ok(blender.includes("ROAD_DECK_DEPTH = .8"));
  assert.ok(blender.includes("under_obj = _under.build('pista_inferior'"));
  assert.ok(blender.includes("ext_under_obj = _ext_under.build('pista_extension_inferior'"));
  assert.ok(blender.includes("bot[:, 2] -= ROAD_DECK_DEPTH"));
});
