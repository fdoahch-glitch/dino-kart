// Prueba de humo: arranca el servidor, abre el juego, corre una carrera y exige 0 errores en consola/CSP.
process.env.PORT = process.env.PORT || "8123";
const { chromium } = require("playwright");
const { server } = require("../server/server.js");
(async () => {
  await new Promise((r) => (server.listening ? r() : server.once("listening", r)));
  const port = server.address().port;
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 900, height: 500 } });
  const errors = [];
  page.on("pageerror", (e) => { errors.push("pageerror: " + e.message); console.error("PAGEERROR", e.stack || e.message); });
  page.on("console", (m) => { if (/Content Security Policy|Refused to/i.test(m.text())) errors.push("CSP: " + m.text()); });
  page.on("response", (r) => { if (r.status() >= 400) errors.push("HTTP " + r.status() + " " + r.url()); });
  await page.goto("http://localhost:" + port + "/?dkTest=1");
  await page.waitForSelector("canvas", { timeout: 90000 });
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
  const fs = require("node:fs"); const path = require("node:path");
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
  if (!gameSource.includes("m.useVertexColors=true;m.hasVertexAlpha=false")) {
    errors.push("Las mallas GLB del mundo deben desactivar hasVertexAlpha; si no, Babylon las dibuja como transparentes (sin profundidad) y la pista desaparece bajo el pasto.");
  }
  if (!gameSource.includes("freezeStaticMaterial") || !gameSource.includes("q.freeze()")) {
    errors.push("Los materiales estáticos del GLB Toqui deben congelarse tras aplicar sus ajustes para reducir trabajo de CPU por fotograma.");
  }
  if (!/const stabilizeRoadMaterial=q=>[\s\S]*?q\.name==='tierra'[\s\S]*?q\.disableLighting=true[\s\S]*?q\.emissiveTexture=null[\s\S]*?stabilizeRoadMaterial\(m\.material\)/.test(gameSource)) {
    errors.push("La tierra Toqui debe renderizarse desde su albedo sin iluminación dinámica; las soleras conservan sus materiales separados.");
  }
  if (!gameSource.includes("if(!window.__dkTestMode)aiItem(k,da)") || !gameSource.includes("if(!window.__dkTestMode&&(k.tcd||0)<=0&&state=='race')")) {
    errors.push("El ensayo físico aislado no debe recibir ataques ni coletazos aleatorios de la IA.");
  }
  if (!gameSource.includes("q.diffuseTexture.gammaSpace=true")) {
    errors.push("La textura albedo de la calzada Toqui debe interpretarse en espacio sRGB.");
  }

  const out = path.join(process.cwd(), "artifacts", "toqui");
  fs.mkdirSync(out, { recursive: true });
  const loadTrace = await page.evaluate(() => window.__dkLoadTrace || null);
  fs.writeFileSync(path.join(out, "toqui-load-diagnostics.json"), JSON.stringify(loadTrace, null, 2));
  if (!loadTrace || loadTrace.world !== "toqui" || loadTrace.completed !== true) errors.push("Carga Toqui incompleta o fallback: " + JSON.stringify(loadTrace));
  if (loadTrace?.phases?.worldWarmupMs > 12000) errors.push("Warmup Toqui supera 12 s: " + loadTrace.phases.worldWarmupMs + " ms.");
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
  if (!Array.isArray(trackLayout.glides) || !trackLayout.glides.length) errors.push("La pista Toqui debe tener al menos un vuelo.");
  if (!Array.isArray(trackLayout.tunnel)) {
    errors.push("La pista Toqui debe exportar el rango del túnel para las capturas de validación.");
  } else {
    const sections = [
      ["tunel-aproximacion", Math.max(0, trackLayout.tunnel[0] - 4)],
      ["tunel-interior", Math.floor((trackLayout.tunnel[0] + trackLayout.tunnel[1]) / 2)],
      ["tunel-salida", Math.min(trackLayout.pts.length - 1, trackLayout.tunnel[1] + 4)]
    ];
    for (const [name, targetIndex] of sections) {
      const moved = await page.evaluate((i) => window.__dkSetRaceIndex ? window.__dkSetRaceIndex(i) : false, targetIndex);
      if (!moved) errors.push("No se pudo posicionar la cámara de prueba en " + name + ".");
      await page.waitForTimeout(50);
      const sectionProbe = await page.evaluate(() => window.__dkRaceProbe || null);
      if (!sectionProbe || Math.abs(sectionProbe.idx - targetIndex) > 6) {
        errors.push("La cámara no alcanzó el tramo " + name + ": " + JSON.stringify(sectionProbe));
      }
      await page.screenshot({ path: path.join(out, "toqui-" + name + ".png"), fullPage: false });
    }
    fs.writeFileSync(path.join(out, "toqui-track-layout.json"), JSON.stringify({
      tunnel: trackLayout.tunnel, glides: trackLayout.glides, spacing: trackLayout.spacing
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
      await page.waitForTimeout(50);
      const p = await page.evaluate(() => window.__dkRaceProbe || null);
      routeCoverage.push({ sample: n + 1, targetIndex, actualIndex: p?.idx ?? null, lat: p?.lat ?? null, headingError: p?.headingError ?? null });
      if (!p || !Number.isFinite(p.lat) || !Number.isFinite(p.headingError) || Math.abs(p.lat) > 8.8) {
        errors.push("Cobertura visual inestable en sector " + (n + 1) + ": " + JSON.stringify(p));
      }
      await page.screenshot({ path: path.join(out, "toqui-recorrido-" + String(n + 1).padStart(2, "0") + ".png"), fullPage: false });
    }
    fs.writeFileSync(path.join(out, "toqui-route-coverage.json"), JSON.stringify(routeCoverage, null, 2));
    if (routeCoverage.length !== routeSamples) errors.push("Cobertura visual incompleta: " + routeCoverage.length + "/" + routeSamples + " sectores.");
  }
  // Dos pruebas físicas: la salida y el vuelo con alas. Cada captura empieza en un punto fijo.
  const glide = trackLayout.glides?.[0] || [0, 0];
  const driveStarts = [0, Math.max(0, glide[0] - 5)];
  const driveSpeeds = [48, 40];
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
      if (probe) driveTrace.push({ t: Math.round((Date.now() - raceStart) / 100) / 10, lat: probe.lat, headingError: probe.headingError, idx: probe.idx, x: probe.x, z: probe.z, speed: probe.speed, vx: probe.vx, vz: probe.vz, spin: probe.spin, hy: probe.hy, fly: probe.fly, air: probe.air, jumpCount: probe.jumpCount, jumpMaxLat: probe.jumpMaxLat, lastJumpMaxLat: probe.lastJumpMaxLat, lastLandingLat: probe.lastLandingLat, lastLandingIdx: probe.lastLandingIdx, globalNearestIdx: probe.globalNearestIdx, routeContinuityError: probe.routeContinuityError, finite: probe.finite });
      await page.waitForTimeout(50);
    }
  }
  for (let i = 1; i <= 2; i++) {
    const moved = await page.evaluate(({ index, speed }) => window.__dkSetRaceIndex ? window.__dkSetRaceIndex(index, speed) : false, { index: driveStarts[i - 1], speed: driveSpeeds[i - 1] });
    if (!moved) errors.push("No se pudo establecer el punto de control físico " + i + ".");
    await page.waitForTimeout(500);
    const from = driveTrace.length;
    let segment;
    if (i > 1) {
      const captureStarted = Date.now();
      await page.evaluate(() => { window.__dkSetTestAutoDrive?.(true); window.__dkSetTestSteer?.(0); });
      let flew = false, landed = false;
      // En los runners sin GPU el juego avanza en cámara lenta: dar tiempo de sobra para despegar y aterrizar.
      const landingDeadline = Date.now() + 150000;
      while (!landed && Date.now() < landingDeadline) {
        await raceFor(100);
        const q = await page.evaluate(() => window.__dkRaceProbe || null);
        if (q?.fly) flew = true; else if (flew) landed = true;
      }
      if (!flew || !landed) errors.push("El kart no completó el vuelo (despegue: " + flew + ", aterrizaje: " + landed + ", muestras: " + (driveTrace.length - from) + "): " + JSON.stringify(await page.evaluate(() => window.__dkRaceProbe || null)));
      await raceFor(Math.max(0, 20000 - (Date.now() - captureStarted)));
      segment = driveTrace.slice(from);
    } else {
      await raceFor(20000);
      segment = driveTrace.slice(from);
    }
    const maxLat = segment.reduce((m, q) => Math.max(m, Math.abs(q.lat)), 0);
    const maxLatSample = segment.reduce((best, q) => !best || Math.abs(q.lat) > Math.abs(best.lat) ? q : best, null);
    const maxHeading = segment.reduce((m, q) => Math.max(m, Math.abs(q.headingError)), 0);
    const minSpeed = segment.reduce((m, q) => Math.min(m, q.speed), Infinity);
    const spinSamples = segment.filter(q => Number.isFinite(q.spin) && q.spin > 0.02);
    const maxSpin = segment.reduce((m, q) => Math.max(m, Number(q.spin) || 0), 0);
    const probe = await page.evaluate(() => window.__dkRaceProbe || null);
    if (segment.length < 5) errors.push("Muestras insuficientes de trayectoria en captura " + i + " (" + segment.length + "/5): " + JSON.stringify(probe));
    if (!probe || !probe.finite || !Number.isFinite(maxLat) || maxLat > 8.8) errors.push("Kart pierde estabilidad lateral en captura " + i + " (máx. lateral " + maxLat.toFixed(2) + "): " + JSON.stringify({ probe, maxLatSample }));
    if (!Number.isFinite(maxHeading) || maxHeading > 0.85) errors.push("Kart pierde alineación con la pista en captura " + i + " (máx. error " + maxHeading.toFixed(2) + " rad): " + JSON.stringify({ probe, maxLatSample }));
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
  const allWorldAudit = await page.evaluate(() => window.__dkAuditAllWorlds());
  fs.writeFileSync(path.join(out, "all-world-geometry-audit.json"), JSON.stringify(allWorldAudit, null, 2));
  console.log("ALL_WORLD_GEOMETRY_AUDIT", JSON.stringify(allWorldAudit.map(w=>({...w,terrainAboveRoad:w.terrainAboveSamples,terrainEdgeIntrusions:w.terrainEdgeSamples}))));
  if (allWorldAudit.length !== 5) errors.push("La auditoría no cubrió los cinco mundos: " + allWorldAudit.length);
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
  if (!trackReview.available || trackReview.kind !== "glb" || trackReview.actualPoints !== trackLayout.pts.length || trackReview.pointCountMatches !== true) {
    errors.push("La auditoría geométrica real del Toqui no está disponible o no cubre todo el recorrido: " + JSON.stringify(reviewSummary));
  }
  if (!diagnosticDownload.suggestedFilename().endsWith(".json")) {
    errors.push("El diagnóstico debe descargarse con extensión .json: " + diagnosticDownload.suggestedFilename());
  }
  await browser.close(); server.close();
  const real = errors.filter((e) => !/WebGPU/i.test(e));
  if (real.length) { console.error("FALLÓ la prueba de humo:\n" + real.join("\n")); process.exit(1); }
  console.log("Prueba de humo OK: carrera sin errores.");
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
