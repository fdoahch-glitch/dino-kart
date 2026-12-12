// Ejecuta el wrapper de Gradle de android/ en Windows, Linux o macOS.
const { spawnSync } = require("node:child_process");
const path = require("node:path");

const androidDir = path.resolve(__dirname, "..", "android");
const win = process.platform === "win32";
const result = spawnSync(
  win ? "gradlew.bat" : "./gradlew",
  process.argv.slice(2),
  { cwd: androidDir, stdio: "inherit", shell: win },
);
process.exit(result.status ?? 1);
