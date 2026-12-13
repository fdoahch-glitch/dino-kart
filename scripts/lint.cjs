// Revisión de sintaxis: archivos JS del proyecto y los <script> en línea de index.html.
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const root = path.resolve(__dirname, "..");
let bad = 0;
for (const f of ["server/server.js", "electron/main.cjs", "electron/preload.cjs", "scripts/build-web.cjs", "scripts/lint.cjs", "tests/server.test.cjs", "tests/smoke.cjs"]) {
  try { execFileSync(process.execPath, ["--check", path.join(root, f)], { stdio: "pipe" }); console.log("ok  ", f); }
  catch (e) { bad++; console.error("FALLA", f, String(e.stderr || e.message).split("\n").slice(0, 4).join("\n")); }
}
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const re = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g;
let m, i = 0, tmp = path.join(require("node:os").tmpdir(), "dk-inline.js");
while ((m = re.exec(html))) {
  i++; fs.writeFileSync(tmp, m[1]);
  try { execFileSync(process.execPath, ["--check", tmp], { stdio: "pipe" }); }
  catch (e) { bad++; console.error("FALLA script en línea #" + i, String(e.stderr || e.message).split("\n").slice(0, 4).join("\n")); }
}
console.log(i + " scripts en línea revisados");
if (!/Content-Security-Policy/.test(html)) { bad++; console.error("FALLA: index.html sin CSP"); }
process.exit(bad ? 1 : 0);
