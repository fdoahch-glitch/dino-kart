// Prueba integral: juego, GLB reales, Inspector, Spector y seis mundos.
process.env.PORT = process.env.PORT || "8123";
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const { chromium } = require("playwright");
const gltfValidator = require("gltf-validator");
const { app, server, io } = require("../server/server.js");
let browser = null;
const smokeTimeoutMs = Number(process.env.SMOKE_TIMEOUT_MS || 25 * 60 * 1000);
const smokeWatchdog = setTimeout(() => {
  console.error("SMOKE_FATAL_TIMEOUT: la prueba superó " + smokeTimeoutMs + " ms; se fuerza la salida para no dejar el runner bloqueado.");
  process.exit(124);
}, smokeTimeoutMs);
smokeWatchdog.unref();
(async () => {
  await new Promise((r) => (server.listening ? r() : server.once("listening", r)));
  const port = server.address().port;
  const errors = [];
  const out = path.join(process.cwd(), "artifacts", "toqui");
  fs.mkdirSync(out, { recursive: true });
  // Babylon necesita su bundle de navegador oficial; el paquete npm gltf-validator
  // solo se usa para la auditoría Node y no es compatible con importScripts().
  const validatorScript = path.join(os.tmpdir(), "dino-kart-gltf_validator.js");
  const validatorDownload = await fetch("https://cdn.babylonjs.com/gltf_validator.js", {
    signal: AbortSignal.timeout(30000)
  });
  if (!validatorDownload.ok) throw new Error("No se pudo descargar el validador oficial de Babylon: HTTP " + validatorDownload.status);
  const validatorSource = await validatorDownload.text();
  if (validatorSource.length < 10000 || !validatorSource.includes("GLTFValidator")) {
    throw new Error("El bundle oficial gltf_validator.js está vacío, incompleto o no expone GLTFValidator.");
  }
  fs.writeFileSync(validatorScript, validatorSource);
  app.get("/__test__/gltf_validator.js", (_req, res) => {
    res.type("application/javascript").sendFile(validatorScript);
  });
  console.log("GLTF_VALIDATOR_BROWSER_BUNDLE", JSON.stringify({ bytes: Buffer.byteLength(validatorSource), source: "cdn.babylonjs.com" }));


  // Validación Khronos independiente de todos los GLB activos y sus fuentes originales.
  const expectedGlbs = ["costilla_gigante.glb", "dino_arackar.glb", "dino_atacamatitan.glb", "dino_chilesaurus.glb", "dino_stegouros.glb", "helecho.glb", "hueso_gigante.glb", "huevo_item.glb", "mundo_toqui.glb", "volcan.glb"];
  const gltfAssetAudit = [];
  for (const folder of ["assets/models", "assets/models/raw"]) {
    const dir = path.join(process.cwd(), folder);
    const names = fs.readdirSync(dir).filter(name => name.toLowerCase().endsWith(".glb")).sort();
    if (names.length !== expectedGlbs.length || expectedGlbs.some(name => !names.includes(name))) {
      errors.push("Inventario GLB incompleto en " + folder + ": " + names.length + "/" + expectedGlbs.length);
    }
    for (const name of names) {
      const file = path.join(dir, name);
      try {
        const bytes = fs.readFileSync(file);
        const report = await gltfValidator.validateBytes(new Uint8Array(bytes), { uri: folder + "/" + name, maxIssues: 200 });
        const issues = report.issues || {};
        const entry = { file: folder + "/" + name, bytes: bytes.length, version: gltfValidator.version(), numErrors: issues.numErrors ?? null, numWarnings: issues.numWarnings ?? null, numInfos: issues.numInfos ?? null, numHints: issues.numHints ?? null, messages: (issues.messages || []).slice(0, 40) };
        gltfAssetAudit.push(entry);
        if (entry.numErrors === null) errors.push("Khronos Validator no entregó contador de errores para " + entry.file);
        else if (entry.numErrors > 0) errors.push("Khronos Validator detectó " + entry.numErrors + " errores en " + entry.file + ": " + JSON.stringify(entry.messages));
      } catch (error) {
        errors.push("No se pudo validar " + folder + "/" + name + ": " + (error && error.message || error));
      }
    }
  }
  fs.writeFileSync(path.join(out, "gltf-validator-assets.json"), JSON.stringify(gltfAssetAudit, null, 2));
  console.log("GLTF_VALIDATOR_ASSETS", JSON.stringify({ version: gltfValidator.version(), count: gltfAssetAudit.length, errors: gltfAssetAudit.reduce((n, x) => n + (x.numErrors || 0), 0), warnings: gltfAssetAudit.reduce((n, x) => n + (x.numWarnings || 0), 0) }));

  browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 900, height: 500 } });
  page.on("pageerror", (e) => { errors.push("pageerror: " + e.message); console.error("PAGEERROR", e.stack || e.message); });
  page.on("console", (m) => { if (/Content Security Policy|Refused to/i.test(m.text())) errors.push("CSP: " + m.text()); });
  page.on("response", (r) => { if (r.status() >= 400) errors.push("HTTP " + r.status() + " " + r.url()); });
  await page.goto("http://localhost:" + port + "/?dkTest=1");
  await page.waitForSelector("canvas", { timeout: 90000 });
  const validatorUrl = "http://localhost:" + port + "/__test__/gltf_validator.js";
  const validatorWorkerProbe = await page.evaluate(url => new Promise(resolve => {
    const source = "try { importScripts(" + JSON.stringify(url) + "); postMessage({ ok: typeof GLTFValidator !== 'undefined' && typeof GLTFValidator.validateBytes === 'function', api: typeof GLTFValidator, validateBytes: typeof GLTFValidator !== 'undefined' ? typeof GLTFValidator.validateBytes : 'missing' }); } catch (error) { postMessage({ ok: false, error: String(error && error.message || error) }); }";
    const blob = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
    const worker = new Worker(blob);
    const timer = setTimeout(() => { worker.terminate(); resolve({ ok: false, error: "timeout al cargar el validador local en Worker" }); }, 15000);
    worker.onmessage = event => { clearTimeout(timer); worker.terminate(); resolve(event.data); };
    worker.onerror = event => { clearTimeout(timer); worker.terminate(); resolve({ ok: false, error: event.message || "error de Worker" }); };
  }), validatorUrl);
  console.log("GLTF_VALIDATOR_WORKER", JSON.stringify(validatorWorkerProbe));
  if (!validatorWorkerProbe.ok) errors.push("El Worker no pudo cargar el Khronos Validator local: " + JSON.stringify(validatorWorkerProbe));
  const validatorConfig = await page.evaluate(url => {
    const config = window.BABYLON?.GLTFValidation?.Configuration;
    if (!config) return { configured: false, reason: "BABYLON.GLTFValidation.Configuration no está disponible" };
    config.url = url;
    return { configured: config.url === url, url: config.url };
  }, validatorUrl);
  if (!validatorConfig.configured) errors.push("No se pudo fijar la URL local del validador antes de Inspector: " + JSON.stringify(validatorConfig));
  const validatorResponse = await page.evaluate(async url => {
    const response = await fetch(url);
    return { ok: response.ok, status: response.status };
  }, validatorUrl);
  if (!validatorResponse.ok) errors.push("El endpoint local del validador respondió HTTP " + validatorResponse.status);
  console.log("GLTF_VALIDATOR_CONFIG", JSON.stringify(validatorConfig));
  await page.waitForTimeout(5000);
  await page.locator("#playbtn").evaluate(el => el.click());
  await page.waitForTimeout(1000);
  console.log("SMOKE_MENU_STATE", JSON.stringify(await page.evaluate(() => ({
    menu: document.querySelector("#menu")?.textContent || "",
    menuDisplay: document.querySelector("#menu")?.style.display || "",
    titleDisplay: document.querySelector("#title")?.style.display || "",
    playExists: !!document.querySelector("#playbtn")
  }))));
  await page.waitForFunction(() => document.querySelector("#menu")?.textContent.includes("Un jugador"), null, { timeout: 15000 });
  console.log("SMOKE_M1_COUNT", await page.locator('[data-a="m1"]').count());
  await page.locator('[data-a="m1"]').evaluate(el => el.click());
  await page.waitForTimeout(700);
  console.log("SMOKE_PICK_STATE", JSON.stringify(await page.evaluate(() => document.querySelector("#menu")?.textContent || "")));
  await page.waitForSelector('[data-a="ds"]', { timeout: 15000 });
  await page.locator('[data-a="ds"][data-i="0"]').click({ force: true });
  await page.locator('[data-a="df"]').click({ force: true }); await page.waitForTimeout(800);
  await page.getByText("Elegir pista").first().click({ force: true }); await page.waitForTimeout(800);
  await page.getByText("Valle del Toqui", { exact: true }).first().click({ force: true }); await page.waitForTimeout(800);
  await page.getByText("A correr").first().click({ force: true });
  // La carga real incluye importación GLB y warmup de Babylon; no usar una espera fija corta.
  await page.waitForFunction(() => { const t=window.__dkLoadTrace; return !!t && (t.completed===true || t.completed===false); }, null, { timeout: 120000 });
  const blenderSource = fs.readFileSync(path.join(__dirname, "../art/blender/mundo_toqui.py"), "utf8");
  const gameSource = fs.readFileSync(path.join(__dirname, "../index.html"), "utf8");
  const nativeSource = fs.readFileSync(path.join(__dirname, "../android/app/src/main/java/cl/dinokart/game/MainActivity.java"), "utf8");
  // El diagnóstico visual debe cubrir la carga previa, toda la carrera y el cierre automático.
  for (const marker of ["INICIO DE REGISTRO: botón iniciar partida","RECURSO DESCARGADO","TEXTURA CARGADA","ELEMENTO DE PISTA DEJA DE DIBUJARSE","ELEMENTO DE PISTA REAPARECE","DG.stop('carrera completada')","Copiar informe","Descargar archivo JSON","DG.download=()=>","bridge:q.bridge||null","tunnel:q.tunnel||null","DG.capture('automatico'","DG.markError=()=>","trackReview:DG.review||null","roadEdges:","bridgeRange=q&&Array.isArray(q.bridge)?q.bridge:null","tunnelRange=q&&Array.isArray(q.tunnel)?q.tunnel:null"]) {
    if (!gameSource.includes(marker)) errors.push("Falta instrumentación de diagnóstico visual: " + marker);
  }
  if (gameSource.includes("CreateScreenshotUsingRenderTarget") || !gameSource.includes("const src=engine.getRenderingCanvas(),cv=document.createElement('canvas')") || !gameSource.includes("DG.lastCaptureBucket=0;DG.captureBusy=false;") || !/function go\(\)\{const l=L\[S\.lvl\];if\(S\.set\.dg\)\{try\{DG\.start\(\)\}catch\(e\)\{DG\.on=0;console\.warn\(/.test(gameSource)) {
    errors.push("Las capturas del diagnóstico no deben lanzar un segundo renderizado ni bloquear la salida de la cuenta regresiva; la primera captura debe esperar al siguiente bloque de 10 puntos.");
  }
  if (gameSource.includes("DESPLAZAMIENTO DE MALLA") || gameSource.includes("DG.ev.length>2600") || gameSource.includes("DG.sm.length>1200")) {
    errors.push("El diagnóstico no debe recortar la partida ni registrar desplazamientos normales de mallas.");
  }
  if (!nativeSource.includes("public String saveDiagnostic(String filename, String content)") ||
      !nativeSource.includes("MediaStore.Downloads.EXTERNAL_CONTENT_URI") ||
      !nativeSource.includes("Environment.DIRECTORY_DOWNLOADS") ||
      !nativeSource.includes("public String saveDiagnosticImage(String filename, String base64)") ||
      !nativeSource.includes("MediaStore.Images.Media.EXTERNAL_CONTENT_URI")) {
    errors.push("Android debe guardar el JSON y las capturas JPG del diagnóstico en Descargas.");
  }
  if (!gameSource.includes("DinoKart-Diagnostico-") || !gameSource.includes("application/json;charset=utf-8") ||
      !gameSource.includes("DG.download();DG.show()")) {
    errors.push("El informe final debe descargarse automáticamente como archivo JSON al terminar la carrera.");
  }
  if (!/function go\(\)\{const l=L\[S\.lvl\];if\(S\.set\.dg\)\{try\{DG\.start\(\)\}catch\(e\)\{DG\.on=0;console\.warn\(/.test(gameSource) ||
      !gameSource.includes("DG.lastCaptureBucket=0;DG.captureBusy=false;")) {
    errors.push("El diagnóstico debe quedar aislado y no interrumpir el inicio de la carrera.");
  }

  const warmStart = gameSource.indexOf("async function warmWorld(){");
  const warmEnd = gameSource.indexOf("function go(){", warmStart);
  const warmSource = warmStart >= 0 && warmEnd > warmStart ? gameSource.slice(warmStart, warmEnd) : "";
  if (!warmSource.includes("const maxWait=5000") || warmSource.includes("alwaysSelectAsActiveMesh=true")) {
    errors.push("El warmup Toqui debe permitir frustum culling y respetar el presupuesto máximo de 12 s.");
  }
  if (!gameSource.includes("qualitySlow>=2") || !gameSource.includes("qualityFast>=12") ||
      !gameSource.includes("dres=Math.max(.62,dres*.92)") || gameSource.includes("pipe.bloomEnabled=false") ||
      gameSource.includes("dl.shadowEnabled=false") || gameSource.includes("pipe.fxaaEnabled=false")) {
    errors.push("La calidad debe adaptarse globalmente sin apagar efectos ni provocar cambios visuales durante la carrera.");
  }
  if (!gameSource.includes("MALLA ELIMINADA O RETIRADA DE ESCENA") ||
      !gameSource.includes("GEOMETRÍA ESTRUCTURAL CAMBIÓ") ||
      !gameSource.includes("kind:q?'glb':'procedural'")) {
    errors.push("El diagnóstico debe detectar retiradas, cambios de límites y recorridos de todos los mundos.");
  }

  if (!gameSource.includes("const o=12.0*s")) {
    errors.push("Las cercas procedurales del runtime deben mantener 12 m de despeje lateral desde el eje de pista.");
  }
  if (!/COLLIDERS = \[\][\s\S]*?'colliders': COLLIDERS/.test(blenderSource)) {
    errors.push("El generador Blender no exporta proxies de colisión al JSON Toqui.");
  }
  const spatialChunkTargets = ["terreno", "pista", "faldon", "puente", "tunel", "costillas", "montanas", "montanas2", "volcan"];
  if (!spatialChunkTargets.every(name => blenderSource.includes("'" + name + "'"))) {
    errors.push("El generador debe dividir terreno, pista y estructuras grandes en sectores para que el frustum culling descarte geometría fuera de cámara.");
  }
  if (!/bm\.faces\.index_update\(\)[\s\S]*?not v\.link_faces[\s\S]*?context='VERTS'[\s\S]*?calc_loop_triangles\(\)/.test(blenderSource)) {
    errors.push("El troceado Toqui debe recalcular índices, eliminar vértices sueltos y actualizar cada sector.");
  }
  if (!/if k in \(1, 8\):[\s\S]*?fm\.append\(1 \+ \(\(i \/\/ 2\) % 2\)\)[\s\S]*?else:\s*fm\.append\(0\)/.test(blenderSource)) {
    errors.push("La pista Toqui no limita las soleras rojas/blancas a las dos bandas elevadas.");
  }
  const roadBakeBlock = blenderSource.match(/if o\.name == 'pista':[\s\S]*?C = np\.ones\(\(nv, 3\), dtype=np\.float32\)/);
  if (!gameSource.includes("freezeStaticMaterial") || !gameSource.includes("q.freeze()")) {
    errors.push("Los materiales estáticos del GLB Toqui deben congelarse tras aplicar sus ajustes para reducir trabajo de CPU por fotograma.");
  }
  if (!roadBakeBlock || !/rgba\[:, :3\] = np\.clip\(C, 0, 1\)/.test(blenderSource)) {
    errors.push("La calzada Toqui debe exportar vertex colors neutros y no hornear iluminación/tinte sobre su textura.");
  }
  const roadTextureBlock = blenderSource.includes("TX.dirt_road(512)") &&
    /def dirt_road\([\s\S]*?base = np\.array\(\[\.90, \.76, \.55\]/.test(fs.readFileSync(path.join(__dirname, "../art/blender/_tex.py"), "utf8"));
  if (!roadTextureBlock) errors.push("La textura de tierra Toqui no conserva una base cromática única y estable.");
  if (!/const stabilizeRoadMaterial=q=>[\s\S]*?q\.name==='tierra'[\s\S]*?q\.disableLighting=true[\s\S]*?q\.emissiveTexture=q\.diffuseTexture[\s\S]*?stabilizeRoadMaterial\(m\.material\)/.test(gameSource)) {
    errors.push("La tierra Toqui debe renderizarse desde su albedo sin iluminación dinámica; las soleras conservan sus materiales separados.");
  }
  if (!gameSource.includes("if(!window.__dkTestMode)aiItem(k,da)") || !gameSource.includes("if(!window.__dkTestMode&&(k.tcd||0)<=0&&state=='race')")) {
    errors.push("El ensayo físico aislado no debe recibir ataques ni coletazos aleatorios de la IA.");
  }
  if (!gameSource.includes("q.diffuseTexture.gammaSpace=true") || !gameSource.includes("q.emissiveTexture.gammaSpace=true")) {
    errors.push("La textura albedo de la calzada Toqui debe interpretarse en espacio sRGB al reutilizarse como textura emisiva.");
  }
  if (!blenderSource.includes("HALF + 10.0, HALF + 24.0, Dd")) {
    errors.push("El terreno Toqui no conserva la franja de seguridad bajo el nivel de la calzada.");
  }
  if (!blenderSource.includes("road_material_indices != {0, 1, 2}")) {
    errors.push("El generador debe fallar si Blender pierde las tres asignaciones de material de la pista.");
  }

  // Las dos pieles del túnel requieren orientaciones opuestas: exterior hacia fuera, interior hacia el pasadizo.
  const tunnelOuterFace = "a = bo + r*(K + 1) + k; tn.F.append((a, a + K + 1, a + K + 2, a + 1)); tn.M.append(0)";
  const tunnelInnerFace = "a = bi + r*(K + 1) + k; tn.F.append((a, a + 1, a + K + 2, a + K + 1)); tn.M.append(1)";
  if (!blenderSource.includes(tunnelOuterFace) || !blenderSource.includes(tunnelInnerFace)) {
    errors.push("El winding exterior/interior del túnel Toqui no conserva las orientaciones opuestas correctas.");
  }
  if (!blenderSource.includes("BRIDGE_RAIL_OFFSET = BRIDGE_RAIL_CLEARANCE + .8") ||
      !blenderSource.includes("BRIDGE_PIER_OFFSET = BRIDGE_PIER_CLEARANCE + 1.2") ||
      !blenderSource.includes("p = S[i, :2] + bridge_normal*BRIDGE_RAIL_OFFSET*sd") ||
      !blenderSource.includes("p = S[i, :2] + bridge_normal*BRIDGE_PIER_OFFSET*sd")) {
    errors.push("Las barandas y pilares del puente deben usar offsets métricos sobre normales unitarias.");
  }
  if (!blenderSource.includes("S[i, :2] + Nrm[i]*11.6*sd") || !blenderSource.includes("S[j, :2] + Nrm[j]*11.6*sd")) {
    errors.push("Las cercas laterales deben respetar el margen de seguridad del kart y no invadir la calzada.");
  }
  if (!blenderSource.includes("ground_p = th(p[0], p[1]); ground_q = th(q[0], q[1])") ||
      !blenderSource.includes("p[2] = ground_p - .18; q[2] = ground_q - .18") ||
      !blenderSource.includes("(ground_p + ground_q)*.5 + 1.0") ||
      blenderSource.includes("p[2] = max(S[i, 2] - .1, th(p[0], p[1]) - .1)")) {
    errors.push("Las cercas deben apoyar postes y proxies sobre la altura real del terreno, no sobre la pista elevada.");
  }
  if (!blenderSource.includes("fx = x + rs.uniform(-1.4, 1.4); fy = y + rs.uniform(-1.4, 1.4)") ||
      !blenderSource.includes("th(fx, fy) + .35")) {
    errors.push("Cada flor debe muestrear la altura del terreno en su propia posición para evitar flotar en pendientes.");
  }
  if (!blenderSource.includes("BRIDGE_RAIL_VERTICAL_CLEARANCE = 3.0") ||
      !blenderSource.includes("rail_level = np.abs(S[:, 2] - (S[i, 2] + .7)) < BRIDGE_RAIL_VERTICAL_CLEARANCE") ||
      !blenderSource.includes("rail_distance = np.hypot(track_xy[rail_level, 0] - p[0], track_xy[rail_level, 1] - p[1]).min() if np.any(rail_level) else float('inf')")) {
    errors.push("Las barandas del puente no deben omitirse por la proximidad horizontal de una pista que pasa a otra altura.");
  }
  if (!blenderSource.includes("BRIDGE_PIER_CLEARANCE = HALF + 2.0 + 1.25 + 2.5") ||
      !blenderSource.includes("BRIDGE_PIER_OFFSET = BRIDGE_PIER_CLEARANCE + 1.2") ||
      !blenderSource.includes("bridge_normal = Nrm[i] / max(float(np.linalg.norm(Nrm[i])), 1e-8)") ||
      !blenderSource.includes("track_xy = S[:, :2]") ||
      !blenderSource.includes("pier_overlap = (S[:, 2] + 1.5 >= pier_bottom) & (S[:, 2] <= pier_top)") ||
      !blenderSource.includes("if pier_distance < BRIDGE_PIER_CLEARANCE:") ||
      !blenderSource.includes("pilar omitido: invade volumen de pista") ||
      !blenderSource.includes("BRIDGE_RAIL_CLEARANCE = HALF + .62 + 1.25 + 1.25") ||
       !blenderSource.includes("BRIDGE_RAIL_OFFSET = BRIDGE_RAIL_CLEARANCE + .8")) {
    errors.push("Los apoyos y barandas del puente deben usar normales unitarias y despeje contra todo el recorrido.");
  }
  const rockPlacement = blenderSource.match(/for k in range\(130\):[^\n]*# rocas[\s\S]*?not keep_away\(x, y, ([0-9.]+)\)/);
  if (!rockPlacement || Number(rockPlacement[1]) < 15.2) {
    errors.push("Las rocas grandes con proxies de colisión deben mantenerse al menos a 15.2 m del eje de la calzada (9.6 m de semiancho + 3.6 m de proxy + 1.25 m de kart + margen).");
  }
  const bridgePreviewTarget = "j = (int(bridge_idx[0]) + int(bridge_idx[-1])) // 2";
  if (!blenderSource.includes(bridgePreviewTarget) || !blenderSource.includes("shot('mundo_toqui_puente'")) {
    errors.push("La captura de puente debe apuntar al punto medio del tramo elevado, no al nivel inferior del cruce.");
  }
  if (!blenderSource.includes("tun_obj = tn.build('tunel', [MAT['roca_g'], MAT['tunel_in'], MAT['lampara']]") ||
      !blenderSource.includes("tun_obj.data.materials.append(MAT['monte_b'])") ||
      !blenderSource.includes("tun_obj.data.polygons[r*K + k].material_index = 3")) {
    errors.push("El túnel debe conservar roca en laterales y portales, y pasto únicamente en la bóveda superior.");
  }

  const loadTrace = await page.evaluate(() => window.__dkLoadTrace || null);
  fs.writeFileSync(path.join(out, "toqui-load-diagnostics.json"), JSON.stringify(loadTrace, null, 2));
  const roadProbe = await page.evaluate(() => window.__dkRoadMaterialProbe ? window.__dkRoadMaterialProbe() : null);
  fs.writeFileSync(path.join(out, "toqui-road-material-diagnostics.json"), JSON.stringify(roadProbe, null, 2));
  if (!roadProbe || roadProbe.roadMeshCount < 1 || !roadProbe.roadMaterials?.length) {
    errors.push("No se pudo identificar la malla/material de tierra que realmente dibuja la calzada: " + JSON.stringify(roadProbe));
  } else {
    const invalidRoadMaterials = roadProbe.roadMaterials.filter(m => !m.meshes?.length || (m.name === "tierra" && (!m.texture || m.meshes.some(x => !x.uv))));
    if (invalidRoadMaterials.length) errors.push("La calzada tiene material sin textura, malla sin UV o asignación incompleta: " + JSON.stringify(invalidRoadMaterials));
    const required = ["tierra", "solera_a", "solera_b"];
    const missing = required.filter(name => !roadProbe.roadMeshMaterials?.includes(name));
    const subMeshCount = (roadProbe.roadMeshes || []).reduce((n, m) => n + (m.subMeshes?.length || 0), 0);
    if (missing.length || subMeshCount < 3) errors.push("La malla GLB de pista no conserva tierra + solera blanca + solera roja en submallas separadas: " + JSON.stringify({ missing, subMeshCount, materials: roadProbe.roadMeshMaterials, meshes: roadProbe.roadMeshes }));
    const dirt = roadProbe.roadMaterials.find(m => m.name === "tierra");
    if (!dirt?.texture || !(dirt.texture.gammaSpace || dirt.texture.useSRGBBuffer === true)) errors.push("La textura de tierra no tiene decodificación sRGB activa (gammaSpace o buffer sRGB): " + JSON.stringify(dirt?.texture));
  }
  if (!loadTrace || loadTrace.world !== "toqui" || loadTrace.completed !== true) errors.push("Carga Toqui incompleta o fallback: " + JSON.stringify(loadTrace));
  if (loadTrace?.phases?.worldWarmupMs > 10000) errors.push("Warmup Toqui supera 10 s: " + loadTrace.phases.worldWarmupMs + " ms.");
  const collisionProbe = await page.evaluate(() => window.__dkCollisionProbe || null);
  if (!collisionProbe || collisionProbe.count < 100 || !collisionProbe.segmentPushed || !collisionProbe.circlePushed) {
    errors.push("No respondieron ambos tipos de proxy de colisión (circular y segmento): " + JSON.stringify(collisionProbe));
  }
  const physicsProbe = await page.evaluate(() => window.__dkPhysicsProbe ? window.__dkPhysicsProbe() : null);
  if (!physicsProbe || !physicsProbe.finite || physicsProbe.distance < 2.58 || physicsProbe.hits < 1) {
    errors.push("La resolución de contacto entre karts no separa un solapamiento exacto de forma estable: " + JSON.stringify(physicsProbe));
  }
  if (!loadTrace?.phases?.trackJsonMs || !loadTrace?.phases?.glbImportMs || !loadTrace?.phases?.materialConversionMs) errors.push("Faltan tiempos de fases de carga: " + JSON.stringify(loadTrace));
  if (loadTrace?.errors?.length) errors.push("Errores de carga Toqui: " + loadTrace.errors.join("; "));
  // Seguir la tangente real de la pista: ArrowUp usa ítems, no acelera ni dirige.
  // El probe solo se expone con ?dkTest=1 y permite validar la trayectoria sin alterar la física.
  // En equipos lentos (SwiftShader + carga GLB Toqui) el estado de carrera puede
  // comenzar varios segundos después de terminar la precarga. Esperar al primer
  // probe real evita marcar la captura 1 como fallida por una carrera aún no iniciada.
  try {
    await page.waitForFunction(() => {
      const p = window.__dkRaceProbe;
      return !!p && Number.isFinite(p.lat) && Number.isFinite(p.headingError);
    }, null, { timeout: 60000 });
  } catch {
    const state = await page.evaluate(() => ({
      load: window.__dkLoadTrace || null,
      probe: window.__dkRaceProbe || null
    }));
    errors.push("La carrera no publicó muestras de trayectoria en 60 s: " + JSON.stringify(state));
  }
  const perfStarted = await page.evaluate(() => window.__dkPerfProbeStart ? window.__dkPerfProbeStart() : false);
  if (!perfStarted) errors.push("No se pudo iniciar el registro de rendimiento de la carrera.");
  const trackLayout = JSON.parse(fs.readFileSync(path.join(__dirname, "../assets/tracks/toqui.json"), "utf8"));
  const roadHalfWidth = Number(trackLayout.halfWidth || 9.6);
  const roadIntrusions = [];
  for (const [ci, c] of (trackLayout.colliders || []).entries()) {
    let best = { distance: Infinity, y: 0 };
    for (let pi = 0; pi < trackLayout.pts.length; pi++) {
      const p = trackLayout.pts[pi];
      let x, z;
      if (c.t === "s") {
        const dx = c.bx - c.ax, dz = c.bz - c.az;
        const t = Math.max(0, Math.min(1, ((p[0] - c.ax) * dx + (p[2] - c.az) * dz) / (dx * dx + dz * dz || 1)));
        x = c.ax + dx * t; z = c.az + dz * t;
      } else { x = c.x; z = c.z; }
      const distance = Math.hypot(p[0] - x, p[2] - z);
      if (distance < best.distance) best = { distance, y: p[1] };
    }
    const low = c.y == null ? -Infinity : c.y - (c.h || 0);
    const high = c.y == null ? Infinity : c.y + (c.h || 0);
    const overlapsHeight = best.y + 1.5 >= low && best.y <= high;
    const clearance = roadHalfWidth + Number(c.r || 0) + 1.25 - .15;
    if (overlapsHeight && best.distance < clearance) roadIntrusions.push({ collider: ci, type: c.t, distance: Number(best.distance.toFixed(2)), required: Number(clearance.toFixed(2)), y: best.y, colliderY: c.y, colliderH: c.h });
  }
  if (roadIntrusions.length) errors.push("Hay proxies de colisión que invaden el volumen de circulación de la pista: " + JSON.stringify(roadIntrusions.slice(0, 12)));
  if (Array.isArray(trackLayout.bridge)) {
    let bridgeRailPostProxies = 0;
    for (const c of (trackLayout.colliders || [])) {
      if (c.t !== "c" || Math.abs(Number(c.r || 0) - .62) > .05) continue;
      let best = { distance: Infinity, y: 0 };
      for (let pi = trackLayout.bridge[0]; pi <= trackLayout.bridge[1]; pi++) {
        const p = trackLayout.pts[pi];
        const distance = Math.hypot(p[0] - c.x, p[2] - c.z);
        if (distance < best.distance) best = { distance, y: p[1] };
      }
      if (best.distance >= 12.8 && best.distance <= 14.2 && Math.abs(Number(c.y || 0) - (best.y + .7)) < .3) bridgeRailPostProxies++;
    }
    if (bridgeRailPostProxies < 90) errors.push("El puente no exportó sus dos líneas completas de postes de baranda: " + bridgeRailPostProxies + "/94.");
  }
  if (!Array.isArray(trackLayout.tunnel) || !Array.isArray(trackLayout.bridge)) {
    errors.push("La pista Toqui debe exportar los rangos de túnel y puente para las capturas de validación.");
  } else {
    const sections = [
      ["tunel-aproximacion", Math.max(0, trackLayout.tunnel[0] - 4)],
      ["tunel-interior", Math.floor((trackLayout.tunnel[0] + trackLayout.tunnel[1]) / 2)],
      ["tunel-salida", Math.min(trackLayout.pts.length - 1, trackLayout.tunnel[1] + 4)],
      ["puente-aproximacion", Math.max(0, trackLayout.bridge[0] - 4)],
      ["puente-tramo-central", Math.floor((trackLayout.bridge[0] + trackLayout.bridge[1]) / 2)],
      ["puente-salida", Math.min(trackLayout.pts.length - 1, trackLayout.bridge[1] + 4)]
    ];
    for (const [name, targetIndex] of sections) {
      const moved = await page.evaluate((i) => window.__dkSetRaceIndex ? window.__dkSetRaceIndex(i) : false, targetIndex);
      if (!moved) errors.push("No se pudo posicionar la cámara de prueba en " + name + ".");
      // Esperar a que el siguiente frame de Babylon actualice el probe real.
      // Una pausa fija de 50 ms era intermitente bajo carga de los runners Windows.
      try {
        await page.waitForFunction((target) => {
          const probe = window.__dkRaceProbe;
          return !!probe && Number.isFinite(probe.idx) && Math.abs(probe.idx - target) <= 6;
        }, targetIndex, { timeout: 5000 });
      } catch (_) {
        errors.push("La cámara no actualizó su posición al tramo " + name + " dentro de 5 s.");
      }
      const sectionProbe = await page.evaluate(() => window.__dkRaceProbe || null);
      if (!sectionProbe || Math.abs(sectionProbe.idx - targetIndex) > 6) {
        errors.push("La cámara no alcanzó el tramo " + name + ": " + JSON.stringify({ targetIndex, probe: sectionProbe }));
      }
      console.log("TOQUI_SECTION_POSITION", JSON.stringify({ name, targetIndex, actualIndex: sectionProbe?.idx ?? null }));
      await page.screenshot({ path: path.join(out, "toqui-" + name + ".png"), fullPage: false });
    }
    fs.writeFileSync(path.join(out, "toqui-track-layout.json"), JSON.stringify({
      tunnel: trackLayout.tunnel, bridge: trackLayout.bridge, spacing: trackLayout.spacing
    }, null, 2));
    // Cobertura visual distribuida por todo el trazado: no basta con fotografiar
    // únicamente túnel y puente. Cada captura se toma desde la cámara real de carrera.
    const routeCoverage = [];
    const routeSamples = 24;
    for (let n = 0; n < routeSamples; n++) {
      const targetIndex = Math.floor(n * trackLayout.pts.length / routeSamples);
      const moved = await page.evaluate(i => window.__dkSetRaceIndex ? window.__dkSetRaceIndex(i) : false, targetIndex);
      if (!moved) {
        errors.push("No se pudo posicionar la cámara para cobertura visual " + (n + 1) + "/" + routeSamples + ".");
        continue;
      }
      try {
        await page.waitForFunction((target) => {
          const probe = window.__dkRaceProbe;
          return !!probe && Number.isFinite(probe.idx) && Math.abs(probe.idx - target) <= 6;
        }, targetIndex, { timeout: 5000 });
      } catch (_) {
        errors.push("La cámara no actualizó el sector visual " + (n + 1) + "/" + routeSamples + " dentro de 5 s.");
      }
      const p = await page.evaluate(() => window.__dkRaceProbe || null);
      routeCoverage.push({ sample: n + 1, targetIndex, actualIndex: p?.idx ?? null, lat: p?.lat ?? null, headingError: p?.headingError ?? null });
      console.log("TOQUI_ROUTE_POSITION", JSON.stringify({ sample: n + 1, targetIndex, actualIndex: p?.idx ?? null }));
      if (!p || !Number.isFinite(p.lat) || !Number.isFinite(p.headingError) || Math.abs(p.lat) > 8.8) {
        errors.push("Cobertura visual inestable en sector " + (n + 1) + ": " + JSON.stringify(p));
      }
      await page.screenshot({ path: path.join(out, "toqui-recorrido-" + String(n + 1).padStart(2, "0") + ".png"), fullPage: false });
    }
    fs.writeFileSync(path.join(out, "toqui-route-coverage.json"), JSON.stringify(routeCoverage, null, 2));
    if (routeCoverage.length !== routeSamples) errors.push("Cobertura visual incompleta: " + routeCoverage.length + "/" + routeSamples + " sectores.");
  }
  // Reinicio de posición una sola vez para comenzar el ensayo; después no se corrige la física.
  const driveStart = await page.evaluate(() => window.__dkSetRaceIndex ? window.__dkSetRaceIndex(0) : false);
  if (!driveStart) errors.push("No se pudo establecer el punto inicial del ensayo físico.");
  await page.waitForTimeout(1000);
  const driveTrace = [];
  let raceStart = Date.now();
  async function raceFor(ms) {
    const until = Date.now() + ms;
    while (Date.now() < until) {
      const probe = await page.evaluate(() => {
        if (window.__dkPerfProbeTick) window.__dkPerfProbeTick();
        const p = window.__dkRaceProbe || null;
        return p;
      });
      if (probe) driveTrace.push({ t: Math.round((Date.now() - raceStart) / 100) / 10, lat: probe.lat, headingError: probe.headingError, idx: probe.idx, x: probe.x, z: probe.z, speed: probe.speed, vx: probe.vx, vz: probe.vz, spin: probe.spin, finite: probe.finite });
      await page.waitForTimeout(50);
    }
  }
  for (let i = 1; i <= 3; i++) {
    const from = driveTrace.length;
    await raceFor(20000);
    const segment = driveTrace.slice(from);
    const maxLat = segment.reduce((m, q) => Math.max(m, Math.abs(q.lat)), 0);
    const maxHeading = segment.reduce((m, q) => Math.max(m, Math.abs(q.headingError)), 0);
    const minSpeed = segment.reduce((m, q) => Math.min(m, q.speed), Infinity);
    const spinSamples = segment.filter(q => Number.isFinite(q.spin) && q.spin > 0.02);
    const maxSpin = segment.reduce((m, q) => Math.max(m, Number(q.spin) || 0), 0);
    const probe = await page.evaluate(() => window.__dkRaceProbe || null);
    if (segment.length < 5) errors.push("Muestras insuficientes de trayectoria en captura " + i + " (" + segment.length + "/5): " + JSON.stringify(probe));
    if (!probe || !probe.finite || !Number.isFinite(maxLat) || maxLat > 8.8) errors.push("Kart pierde estabilidad lateral en captura " + i + " (máx. lateral " + maxLat.toFixed(2) + "): " + JSON.stringify(probe));
    if (!Number.isFinite(maxHeading) || maxHeading > 0.85) errors.push("Kart pierde alineación con la pista en captura " + i + " (máx. error " + maxHeading.toFixed(2) + " rad): " + JSON.stringify(probe));
    if (!Number.isFinite(minSpeed) || minSpeed < 8) errors.push("Kart queda casi detenido durante la captura " + i + " (velocidad mínima " + minSpeed.toFixed(2) + "): " + JSON.stringify(probe));
    if (maxSpin > 0.02) errors.push("Giro/impacto inesperado durante la captura " + i + " (spin máximo " + maxSpin.toFixed(2) + ", muestras " + JSON.stringify(spinSamples.slice(0, 8)) + ").");
    await page.screenshot({ path: path.join(out, "toqui-" + i + ".png"), fullPage: false });
  }
  const perf = await page.evaluate(() => window.__dkPerfProbeStop ? window.__dkPerfProbeStop() : null);
  if (!perf || !Array.isArray(perf.samples) || perf.samples.length < 10) {
    errors.push("Muestras insuficientes para la línea base de rendimiento: " + (perf && perf.samples ? perf.samples.length : 0));
  }
  fs.writeFileSync(path.join(out, "toqui-performance-baseline.json"), JSON.stringify(perf, null, 2));
  if (!perf?.events?.some(x => x.includes("Precarga:"))) errors.push("Falta el resultado de precarga en el registro de rendimiento: " + JSON.stringify(perf?.events));
  fs.writeFileSync(path.join(out, "toqui-drive-trace.json"), JSON.stringify(driveTrace, null, 2));
  const [diagnosticDownload] = await Promise.all([
    page.waitForEvent("download", { timeout: 15000 }),
    page.evaluate(() => window.__dkDiagTestDownload ? window.__dkDiagTestDownload() : false)
  ]);
  const diagnosticPath = path.join(out, diagnosticDownload.suggestedFilename());
  await diagnosticDownload.saveAs(diagnosticPath);
  const diagnosticJson = JSON.parse(fs.readFileSync(diagnosticPath, "utf8"));
  if (diagnosticJson.format !== "dino-kart-visual-diagnostic" ||
      !Array.isArray(diagnosticJson.events) || !Array.isArray(diagnosticJson.meshes) ||
      !Array.isArray(diagnosticJson.textures) || !diagnosticJson.load || !diagnosticJson.trackReview) {
    errors.push("El archivo JSON descargado no contiene el diagnóstico completo: " + JSON.stringify({
      format: diagnosticJson.format, keys: Object.keys(diagnosticJson)
    }));
  }
  const trackReview = diagnosticJson.trackReview;
  fs.writeFileSync(path.join(out, "toqui-track-review.json"), JSON.stringify(trackReview, null, 2));
  const reviewSummary = {
    kind: trackReview?.kind,
    points: trackReview?.actualPoints,
    badBounds: trackReview?.badBoundsCount,
    roadCenterMissing: trackReview?.roadAlignment?.centerMissingCount,
    edgeMissing: trackReview?.roadEdges?.missingCount,
    terrainAboveRoad: trackReview?.terrainAboveRoad?.count,
    terrainEdgeIntrusions: trackReview?.terrainEdgeIntrusions?.count,
    fenceIntrusions: trackReview?.fences?.intrusionCount,
    fenceGaps: trackReview?.fences?.gapCount,
    bridgeMissing: trackReview?.bridge?.missingPointCount,
    tunnelMissing: trackReview?.tunnel?.coverage?.missingPointCount
  };
  console.log("TOQUI_TRACK_REVIEW", JSON.stringify(reviewSummary));
  // Etapa 1: Babylon.js Inspector (solo CI; no se incluye en el juego ni en el APK).
  const inspectorBundle = require.resolve("babylonjs-inspector");
  await page.addScriptTag({ path: inspectorBundle });
  const inspectorResult = await page.evaluate(async () => {
    const scene = window.__dkScene;
    if (!scene || !window.INSPECTOR?.ShowInspector) throw new Error("Babylon Inspector no pudo enlazarse con la escena activa.");
    const before = { meshes: scene.meshes.length, materials: scene.materials.length, textures: scene.textures.length, cameras: scene.cameras.length, lights: scene.lights.length };
    window.INSPECTOR.ShowInspector(scene);
    await new Promise(resolve => setTimeout(resolve, 1200));
    const visible = !!document.querySelector('[class*="inspector"], [id*="inspector"], [class*="Inspector"]');
    const result = { loaded: true, api: typeof window.INSPECTOR.ShowInspector, visible, scene: before };
    try { window.INSPECTOR.Inspector?.Hide?.(); } catch (_) {}
    return result;
  });
  fs.writeFileSync(path.join(out, "babylon-inspector-review.json"), JSON.stringify(inspectorResult, null, 2));
  if (!inspectorResult.loaded || !inspectorResult.visible || inspectorResult.scene.meshes < 1) errors.push("Babylon.js Inspector no mostró la escena activa: " + JSON.stringify(inspectorResult));

  // Etapa 2: Spector.js captura comandos WebGL reales del canvas del juego.
  const spectorBundle = require.resolve("spectorjs");
  await page.addScriptTag({ path: spectorBundle });
  const spectorResult = await page.evaluate(() => new Promise((resolve, reject) => {
    try {
      if (!window.SPECTOR?.Spector) throw new Error("Spector.js no expuso SPECTOR.Spector.");
      const spector = new window.SPECTOR.Spector();
      const timer = setTimeout(() => reject(new Error("Spector.js no terminó la captura WebGL en 15 s.")), 15000);
      spector.onCapture.add(capture => {
        clearTimeout(timer);
        const commands = capture?.commands || [];
        resolve({ captured: true, commandCount: commands.length, canvas: { width: document.querySelector("canvas")?.width || 0, height: document.querySelector("canvas")?.height || 0 }, commandNames: [...new Set(commands.map(x => x.name).filter(Boolean))].slice(0, 80), shaderFailures: commands.filter(x => /shader|compile|link/i.test(x.name || "") && /fail|error/i.test(JSON.stringify(x.result || x.status || ""))).length, contextVersion: capture?.context?.version || null });
      });
      spector.captureCanvas(document.querySelector("canvas"), 10000, true, true);
    } catch (error) { reject(error); }
  }));
  fs.writeFileSync(path.join(out, "spector-webgl-capture.json"), JSON.stringify(spectorResult, null, 2));
  if (!spectorResult.captured || spectorResult.commandCount < 1 || spectorResult.canvas.width < 1 || spectorResult.canvas.height < 1) errors.push("Spector.js no capturó comandos WebGL válidos: " + JSON.stringify(spectorResult));

  const visualDir = path.join(out, "worlds");
  fs.mkdirSync(visualDir, { recursive: true });
  const crypto = require("node:crypto");
  await page.exposeFunction("__dkCaptureWorld", async ({ index, world }) => {
    const filename = "mundo-" + String(index + 1).padStart(2, "0") + ".png";
    const file = path.join(visualDir, filename);
    await page.screenshot({ path: file, fullPage: false });
    const png = fs.readFileSync(file);
    return { index, world, file: filename, bytes: png.length, width: png.readUInt32BE(16), height: png.readUInt32BE(20), sha256: crypto.createHash("sha256").update(png).digest("hex") };
  });
  const allWorldAudit = await page.evaluate(() => window.__dkAuditAllWorlds());
  fs.writeFileSync(path.join(out, "all-world-geometry-audit.json"), JSON.stringify(allWorldAudit, null, 2));
  const worldVisualCaptures = await page.evaluate(() => window.__dkWorldVisualCaptures || []);
  const visualSummary = worldVisualCaptures.filter(x => !x.error);
  fs.writeFileSync(path.join(out, "world-visual-review.json"), JSON.stringify(visualSummary, null, 2));
  for (const capture of worldVisualCaptures) if (capture.error) errors.push("Captura visual fallida: " + JSON.stringify(capture));
  if (visualSummary.length !== 6) errors.push("La inspección visual no produjo seis capturas: " + visualSummary.length + "/6.");
  if (new Set(visualSummary.map(x => x.sha256)).size !== visualSummary.length) errors.push("Dos o más mundos produjeron capturas visuales idénticas.");

  console.log("ALL_WORLD_GEOMETRY_AUDIT", JSON.stringify(allWorldAudit.map(w=>({...w,terrainAboveRoad:w.terrainAboveSamples,terrainEdgeIntrusions:w.terrainEdgeSamples}))));
  if (allWorldAudit.length !== 6) errors.push("La auditoría no cubrió los seis mundos: " + allWorldAudit.length);
  for (const w of allWorldAudit) {
    const m = w.metrics || {};
    if (!w.loadOk || !w.available || w.actualPoints < 3 || w.invalidPoints !== 0 || w.duplicatePoints !== 0 || w.maxSegment > 12 || w.sharpTurns !== 0 || w.raySampleStep !== 1 || w.raySampleCount !== w.actualPoints || (w.expectedGLB && w.kind !== "glb") || (!w.expectedGLB && w.kind !== "procedural") ||
        m.roads < 1 || m.terrain < (w.expectedGLB ? 1 : 17) || m.fences < 1 || m.badBounds !== 0 || m.centerMissing !== 0 || m.edgeMissing !== 0 ||
        m.sideCoverageMissing !== 0 || m.terrainAbove !== 0 || m.terrainEdgeIntrusions !== 0 || m.overlaps !== 0 || m.fenceIntrusions !== 0 ||
        m.fenceGaps !== 0 || m.bridgeMissing !== 0 || m.tunnelMissing !== 0) {
      errors.push("Auditoría geométrica fallida en " + w.world + ": " + JSON.stringify(w));
    }
  }
  const dinoScaleAudit = await page.evaluate(() => window.__dkDinoScaleAudit || []);
  fs.writeFileSync(path.join(out, "dino-scale-audit.json"), JSON.stringify(dinoScaleAudit, null, 2));
  if (new Set(dinoScaleAudit.map(x => x.species)).size < 5 || dinoScaleAudit.some(x => x.targetHeight > 2.71 || Math.abs(x.finalHeight - x.targetHeight) > .08 || x.centerOffset > .08)) {
    errors.push("Los dinosaurios GLB no quedaron normalizados al tamaño y centro del modelo base: " + JSON.stringify(dinoScaleAudit));
  }
  if (trackReview.badBoundsCount !== 0) errors.push("Mallas con límites inválidos: " + trackReview.badBoundsCount);
  if (trackReview.roadAlignment?.centerMissingCount !== 0 || trackReview.roadAlignment?.leftOrRightEdgeMissingCount !== 0 || trackReview.roadEdges?.missingCount !== 0) errors.push("La calzada tiene huecos en centro o bordes: " + JSON.stringify(trackReview.roadAlignment) + " / " + JSON.stringify(trackReview.roadEdges));
  if (trackReview.terrainAboveRoad?.count !== 0) errors.push("Terreno por encima de la pista: " + JSON.stringify(trackReview.terrainAboveRoad));
  if (trackReview.terrainEdgeIntrusions?.count !== 0) errors.push("Terreno invade los bordes de la calzada: " + JSON.stringify(trackReview.terrainEdgeIntrusions));
  if (trackReview.overlappingSurfaces?.count !== 0) errors.push("Superficies realmente superpuestas: " + JSON.stringify(trackReview.overlappingSurfaces));
  if (trackReview.fences?.intrusionCount !== 0 || trackReview.fences?.gapCount !== 0) errors.push("Cercas con invasiones o huecos no intencionales: " + JSON.stringify(trackReview.fences));
  if (trackReview.bridge?.missingPointCount !== 0) errors.push("Barandas del puente ausentes: " + JSON.stringify(trackReview.bridge));
  if (trackReview.tunnel?.coverage?.missingPointCount !== 0 || trackReview.tunnel?.offCenter) errors.push("Cobertura de bóveda del túnel incompleta: " + JSON.stringify(trackReview.tunnel));
  if (!trackReview.available || trackReview.kind !== "glb" || trackReview.actualPoints !== 575) {
    errors.push("La auditoría geométrica real del Toqui no está disponible o no cubre los 575 puntos: " + JSON.stringify(reviewSummary));
  }
  if (!diagnosticDownload.suggestedFilename().endsWith(".json")) {
    errors.push("El diagnóstico debe descargarse con extensión .json: " + diagnosticDownload.suggestedFilename());
  }
  await browser.close();
  browser = null;
  clearTimeout(smokeWatchdog);
  await new Promise(resolve => io.close(resolve));
  const real = errors.filter((e) => !/WebGPU/i.test(e));
  if (real.length) { console.error("FALLÓ la prueba de humo:\n" + real.join("\n")); process.exit(1); }
  console.log("Prueba de humo OK: carrera sin errores.");
  process.exit(0);
})().catch(async (e) => {
  console.error("SMOKE_FATAL_ERROR", e && e.stack || e);
  clearTimeout(smokeWatchdog);
  if (browser) {
    try { await browser.close(); } catch (_) {}
    browser = null;
  }
  try { await new Promise(resolve => io.close(resolve)); } catch (_) {
    try { server.closeAllConnections?.(); } catch (_) {}
  }
  process.exit(1);
});
