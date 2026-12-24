const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const output = path.join(root, "www");
const entries = ["index.html", "babylon_libs", "assets"];

fs.rmSync(output, { recursive: true, force: true });
fs.mkdirSync(output, { recursive: true });

for (const entry of entries) {
  fs.cpSync(path.join(root, entry), path.join(output, entry), {
    recursive: true,
    // los GLB sin optimizar y las vistas previas de Blender no van en la app
    filter: src => !/assets[\\/]models[\\/](raw|preview)$/.test(src),
  });
}

console.log(`Web assets prepared in ${output}`);
