// Controles globales de calidad: todos los mundos, persistencia y estabilidad visual.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "..");
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const server = fs.readFileSync(path.join(root, "server/server.js"), "utf8");
const toquiTrack = JSON.parse(fs.readFileSync(path.join(root, "assets/tracks/toqui.json"), "utf8"));

test("los cinco mundos están definidos y tienen configuración cromática y semilla propia", () => {
  const start = html.indexOf("const L=[");
  const end = html.indexOf("];", start);
  assert.ok(start >= 0 && end > start, "catálogo L completo");
  const catalog = html.slice(start, end);
  const names = [...catalog.matchAll(/^\{n:'([^']+)'/gm)].map(x => x[1]);
  assert.equal(names.length, 5, "deben existir los cinco mundos");
  assert.equal(new Set(names).size, 5, "nombres únicos");
  const seeds = [...catalog.matchAll(/seed:(\d+)/g)].map(x => Number(x[1]));
  assert.equal(seeds.length, 5, "cada mundo debe declarar semilla");
  assert.equal(new Set(seeds).size, 5, "semillas únicas por mundo");
  for (const field of ["road:", "rock:", "deep:", "top:", "sky:", "fog:", "dec:"]) {
    assert.ok((catalog.match(new RegExp(field, "g")) || []).length >= 5, "falta " + field);
  }
});

test("la carga conserva los desbloqueos guardados y no fuerza todos los dinosaurios", () => {
  assert.ok(html.includes("S.own=Array.from({length:5},(_,i)=>i===0||!!(Array.isArray(S.own)&&(S.own[i]===1||S.own[i]===true)))"));
  assert.ok(!html.includes("S.own=[1,1,1,1,1]"));
});

test("los materiales transparentes conservan doble cara y los opacos conservan culling", () => {
  assert.ok(html.includes("q.backFaceCulling=!(m.alpha<1||m.transparencyMode===2);return q"));
  assert.ok(!html.includes("q.backFaceCulling=false;") || html.includes("q.backFaceCulling=!(m.alpha<1||m.transparencyMode===2)"));
});

test("las mallas GLB sincronizan sus límites mundiales para frustum culling", () => {
  assert.ok(html.includes("m.doNotSyncBoundingInfo=false"));
  assert.ok(!html.includes("m.doNotSyncBoundingInfo=true"));
});

test("la calidad dinámica no apaga efectos visuales durante la carrera", () => {
  const start = html.indexOf("let dgSt='',qualitySlow=0,qualityFast=0;engine.runRenderLoop");
  const end = html.indexOf("</script>", start);
  assert.ok(start >= 0 && end > start);
  const loop = html.slice(start, end);
  assert.ok(loop.includes("dres=Math.max(.62,dres*.92)"));
  assert.ok(loop.includes("dres=Math.min(1,dres+.025)"));
  assert.ok(!loop.includes("dl.shadowEnabled=false"));
  assert.ok(!loop.includes("pipe.bloomEnabled=false"));
  assert.ok(!loop.includes("pipe.fxaaEnabled=false"));
});

test("el diagnóstico puede seguir el recorrido de mundos procedurales y GLB", () => {
  assert.ok(html.includes("C&&C.length?Array.from(C,p=>[p.x,p.y,p.z]):null"));
  assert.ok(html.includes("kind:q?'glb':'procedural'"));
  assert.ok(html.includes("segmentLength:{min:"));
  assert.ok(html.includes("DG.review=DG.reviewTrack()"));
});

test("el diagnóstico registra límites inválidos de mallas", () => {
  assert.ok(html.includes("badBoundsCount:badBounds.length"));
  assert.ok(html.includes("m.getBoundingInfo().boundingBox"));
});

test("el servidor rechaza salas multijugador ya iniciadas o finalizadas", () => {
  assert.ok(server.includes("room.started || room.finished"));
});

test("el diagnóstico detecta mallas retiradas y cambios de límites", () => {
  assert.ok(html.includes("MALLA ELIMINADA O RETIRADA DE ESCENA"));
  assert.ok(html.includes("GEOMETRÍA ESTRUCTURAL CAMBIÓ"));
  assert.ok(html.includes("ELEMENTO ESTRUCTURAL REUBICADO"));
  assert.ok(html.includes("JSON.stringify(old.localBounds)!==JSON.stringify(n.localBounds)"));
  assert.ok(!html.includes("boundsChanged=JSON.stringify(old.bounds)!==JSON.stringify(n.bounds)"));
});

test("el diagnóstico inventaría todas las mallas estáticas del mundo y no solo nombres conocidos", () => {
  assert.ok(html.includes("DG.relevant=m=>"));
  assert.ok(html.includes("obst|item|huevo|egg|caja|box"));
  assert.ok(!html.includes("m.parent===world||"));
  assert.ok(html.includes("m.getTotalVertices()>0"));
});

test("las capturas diagnósticas conservan la proporción real de pantalla", () => {
  assert.ok(html.includes("cv.height=Math.max(1,Math.round(640*src.height/src.width))"));
  assert.ok(html.includes("cx.drawImage(src,0,0,cv.width,cv.height)"));
});

test("la decoración y los props mantienen posiciones reproducibles por mundo", () => {
  const decorStart = html.indexOf("function decor(){");
  const decorEnd = html.indexOf("\nfunction mkKarts()", decorStart);
  const propsStart = html.indexOf("async function blenderProps(){");
  const propsEnd = html.indexOf("\nfunction mkKarts()", propsStart);
  assert.ok(decorStart >= 0 && decorEnd > decorStart);
  assert.ok(propsStart >= 0 && propsEnd > propsStart);
  assert.ok(html.slice(decorStart, decorEnd).includes("let seed=((Lv.seed||1)*2246822519)"));
  assert.ok(html.slice(decorStart, decorEnd).includes("rnd()"));
  assert.ok(!html.slice(decorStart, decorEnd).includes("Math.random()"));
  assert.ok(!html.slice(propsStart, propsEnd).includes("Math.random()"));
});

test("todos los mundos comparten el mismo pipeline de exposición y tone mapping", () => {
  assert.ok(html.includes("ip.toneMappingEnabled=true;ip.toneMappingType=B.ImageProcessingConfiguration.TONEMAPPING_ACES;ip.exposure=1.3;ip.contrast=1.12"));
  const buildStart = html.indexOf("function build(forMenu)");
  const buildEnd = html.indexOf("function grid()", buildStart);
  const build = html.slice(buildStart, buildEnd);
  assert.ok(build.includes("if(Lv.glb&&WAC[Lv.glb])"));
  assert.ok(!build.includes("ip.toneMappingEnabled=false"));
  assert.ok(!build.includes("globalSaturation=48"));
  assert.ok(!build.includes("globalSaturation=0"));
  assert.ok(!build.includes("hemi.intensity=1;"));
});

test("se conserva la auditoría profunda de puente, túnel y color de calzada Toqui", () => {
  assert.ok(html.includes("bridgeRange=q&&Array.isArray(q.bridge)?q.bridge:null"));
  assert.ok(html.includes("tunnelRange=q&&Array.isArray(q.tunnel)?q.tunnel:null"));
  assert.ok(html.includes("roadSurfaceSamples=[]"));
  assert.ok(html.includes("roadSurface:{sampleCount:roadSurfaceSamples.length"));
  assert.ok(html.includes("bridge:{range:bridgeRange"));
  assert.ok(html.includes("tunnel:{range:tunnelRange"));
});

test("el cambio de mundo limpia proyectiles, efectos, cajas, pads y colisionadores anteriores", () => {
  const start = html.indexOf("function build(forMenu){");
  const end = html.indexOf("function grid()", start);
  const build = html.slice(start, end);
  for (const marker of ["projs=[]", "fxm=[]", "ambers=[]", "boxes=[]", "pads=[]", "WCOL_GRID.clear()"]) {
    assert.ok(build.includes(marker), "falta limpieza " + marker);
  }
});

test("el diagnóstico detecta cambios de gamma, UV, tamaño y wrapping de texturas", () => {
  for (const marker of ["gammaSpace:t.gammaSpace", "coordinatesIndex:t.coordinatesIndex", "uScale:t.uScale", "wrapU:t.wrapU", "TEXTURA CAMBIÓ CONFIGURACIÓN"]) {
    assert.ok(html.includes(marker), "falta telemetría de textura " + marker);
  }
});

test("el diagnóstico detecta cambios de color, emissive y textura por material", () => {
  assert.ok(html.includes("materialState=mats.filter(Boolean).map"));
  assert.ok(html.includes("MATERIAL ESTRUCTURAL CAMBIÓ"));
  assert.ok(html.includes("useVertexColors:!!m.useVertexColors"));
});

test("la semilla de props no depende de variables fuera de alcance", () => {
  const start = html.indexOf("async function blenderProps(){");
  const end = html.indexOf("\nasync function eggBoxes", start);
  const props = html.slice(start, end);
  assert.ok(props.includes("let seed=((Lv.seed||1)*2654435761)"));
  assert.ok(!props.includes("n.length"));
  assert.ok(!props.includes("Math.random()"));
});

test("la migración sanea valores corruptos sin reiniciar monedas, mundo ni dinosaurio válidos", () => {
  assert.ok(html.includes("S.coins=Math.max(0,Math.floor(Number.isFinite(S.coins)?S.coins:0))"));
  assert.ok(html.includes("S.dino=Math.min(D.length-1,Math.max(0,Number.isInteger(S.dino)?S.dino:0))"));
  assert.ok(html.includes("S.lvl=Math.min(L.length-1,Math.max(0,Number.isInteger(S.lvl)?S.lvl:0))"));
  assert.ok(html.includes("S.own[i]===1||S.own[i]===true"));
});

test("la cuadrícula no falla si todavía no existe una lista de karts", () => {
  assert.ok(html.includes("function grid(){if(!Array.isArray(K)||!K.length)return;K.forEach"));
});

test("el RNG determinista de decoración no contamina la inicialización de karts", () => {
  const start = html.indexOf("function mkKarts(){");
  const end = html.indexOf("\nfunction props2()", start);
  const kartFactory = html.slice(start, end);
  assert.ok(kartFactory.includes("Math.random()"));
  assert.ok(!kartFactory.includes("rnd()"));
});

test("la auditoría de superficie no serializa referencias circulares de Babylon", () => {
  assert.ok(html.includes("meshUniqueId:h.pickedMesh&&h.pickedMesh.uniqueId"));
  assert.ok(html.includes("scene.meshes.find(m=>m.uniqueId===h.meshUniqueId)"));
  assert.ok(!html.includes("mesh:h.pickedMesh"));
});

test("los contadores de histéresis de calidad están declarados antes del bucle de render", () => {
  assert.match(html, /let dgSt=\x27\x27,qualitySlow=0,qualityFast=0/);
  assert.match(html, /if\(qualitySlow>=2&&dres>\.62\)/);
  assert.match(html, /if\(qualityFast>=12&&dres<1\)/);
  assert.ok(html.includes("dres=Math.max(.62,dres*.92)"));
  assert.ok(html.includes("dres=Math.min(1,dres+.025)"));
});


test("el diagnóstico profundo también audita la geometría de los mundos procedurales", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("pts=q&&q.pts&&q.pts.length?q.pts:(C&&C.length?Array.from(C,(p,i)=>[p.x,HT[i],p.z]):[])"));
  assert.ok(review.includes("kind:q?'glb':'procedural'"));
  assert.ok(review.includes("roadCenterMissing"));
  assert.ok(review.includes("terrainAboveRoad"));
  assert.ok(review.includes("fenceIntrusions"));
  assert.ok(review.includes("segmentLength:{min:"));
  assert.ok(review.includes("invalidPointCount:invalid.length"));
  assert.ok(review.includes("duplicatePointCount:duplicates.length"));
  assert.ok(!review.includes("if(!q||!q.pts||!q.pts.length){"));
});

test("la auditoría de huecos usa el offset real según el tipo de mundo", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("fenceOffsets=q?[11.6]:(proceduralFenceExpected?[10.7,12.0]:[10.7])"));
  assert.ok(html.includes("MB.CreateBox('fence_post'"));
  assert.ok(html.includes("MB.CreateBox('fence_rail'"));
  assert.ok(html.includes("MB.CreateGround('terrain_ground',{width:2400,height:2400})"));
  assert.ok(review.includes("ribsRange=q&&Array.isArray(q.ribs)?q.ribs:null"));
  assert.ok(html.includes("m.thinInstanceEnablePicking=true"));
  assert.ok(review.includes("proceduralFenceExpected=!q&&proceduralFenceBase>=18"));
  assert.ok(review.includes("fenceSkip=!!q&&"));
  assert.ok(review.includes("firstSamples:heightChecks.slice(0,8)"));
  assert.ok(review.includes("tunnelRange[0]-4"));
  assert.ok(review.includes("ribsRange[1]+2"));
  assert.ok(review.includes("fenceOffsets.some(offset=>rayHits(p[0]+nx*side*offset,p[1],p[2]+nz*side*offset,fences)"));
});

test("el puente se valida en sus barandas laterales y no sobre el centro de la calzada", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("bridgeRailProbeOffset=13.52"));
  assert.ok(review.includes("rayHits(p[0]+nx*side*bridgeRailProbeOffset"));
  assert.ok(review.includes("bridgeMissing.push(i)"));
});

test("el túnel se valida por cobertura de su bóveda, no por el centro de su bounding box", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("tunnelMissing=[]"));
  assert.ok(review.includes("i>tunnelRange[0]&&i<tunnelRange[1]"));
  assert.ok(review.includes("bridgeRange[0]-1"));
  assert.ok(review.includes("ribsRange[0]-4"));
  assert.ok(review.includes("h.y>p[1]+3"));
  assert.ok(review.includes("missingPointCount:tunnelMissing.length"));
  assert.ok(review.includes("boundsCenterOffset:tunnelOffset"));
});


test("la calzada procedural tiene un nombre detectable por la auditoría geométrica", () => {
  assert.ok(html.includes("road.name='road_surface';road.id='road_surface'"));
  assert.ok(html.includes("/(pista|road|calzada|track|tramo|segmento|borde|edge)/i.test(nm(m))"));
});


test("la auditoría geométrica lanza rayos en coordenadas mundiales para mallas GLB transformadas", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("const h=ray.intersectsMesh(m,true)"));
  assert.ok(!review.includes("m.intersects(ray,true)"));
});


test("la auditoría restringe cada raycast a las familias de malla que necesita", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("rayHits=(x,y,z,targets=surfaceMeshes)=>"));
  assert.ok(review.includes("p[0]+nx*side*9.2,p[1],p[2]+nz*side*9.2,roads"));
  assert.ok(review.includes("p[0]+nx*side*bridgeRailProbeOffset,p[1],p[2]+nz*side*bridgeRailProbeOffset,bridges"));
  assert.ok(review.includes("fenceOffsets.some(offset=>rayHits(p[0]+nx*side*offset,p[1],p[2]+nz*side*offset,fences)"));
  assert.ok(review.includes("p[0]+nx*side*8.5,p[1],p[2]+nz*side*8.5,[...roads,...fences]"));
});


test("la auditoría no confunde costuras entre chunks de una misma superficie con solapamientos", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("surfaceGroup=n=>/(pista|road|calzada|track|tramo|segmento|borde|edge)/i.test(n)?'road'"));
  assert.ok(review.includes("surfaceGroup(sorted[j].name)!==surfaceGroup(sorted[j+1].name)"));
});


test("los dinosaurios GLB se normalizan al volumen del modelo base para no tapar el kart", () => {
  const start = html.indexOf("async function swapDino");
  const end = html.indexOf("function animGK", start);
  const swap = html.slice(start, end);
  assert.ok(swap.includes("targetBounds=d.getHierarchyBoundingVectors(true)"));
  assert.ok(swap.includes("targetHeight=Math.min(2.7,baseTargetHeight)"));
  assert.ok(html.includes("targetHeight=Math.min(2.7,sourceHeight)"));
  assert.ok(html.includes("dg.scaling.setAll(scale)"));
  assert.ok(swap.includes("sourceBounds=root.getHierarchyBoundingVectors(true)"));
  assert.ok(swap.includes("w.scaling.setAll(scale)"));
  assert.ok(swap.includes("const invParent=parent.getWorldMatrix().clone();invParent.invert()"));
  assert.ok(swap.includes("B.Vector3.TransformCoordinates(new V3(x,y,z),invParent)"));
  assert.ok(swap.includes("w.position.y=targetBottomLocal.y-(sourceBottomLocal.y-w.position.y)*scale"));
  assert.ok(swap.includes("window.__dkDinoScaleAudit"));
});


test("el inicio de mundo devuelve promesa y permite auditar los seis mundos en modo de prueba", () => {
  assert.ok(html.includes("if(!l.glb){go2();return Promise.resolve(true)}"));
  assert.ok(html.includes("return loadWorldAssets(l).then("));
  assert.ok(html.includes("window.__dkAuditAllWorlds=async()=>"));
  assert.ok(html.includes("for(let i=0;i<L.length;i++)"));
  assert.ok(html.includes("paused=1;cdHold=1"));
  assert.ok(html.includes("paused=0;cdHold=0;await go()"));
  assert.ok(html.includes("DG.reviewTrack()"));
});


test("el diagnóstico no registra movimiento normal de mallas y conserva cambios estructurales locales", () => {
  const start = html.indexOf("DG.scanVisual=");
  const end = html.indexOf("DG.capture=", start);
  const scan = html.slice(start, end);
  assert.ok(!scan.includes("JSON.stringify(old.bounds)!==JSON.stringify(n.bounds)"));
  assert.ok(scan.includes("DG.structural(m)"));
  assert.ok(scan.includes("positionDelta>1.25"));
  assert.ok(scan.includes("GEOMETRÍA ESTRUCTURAL CAMBIÓ"));
  assert.ok(scan.includes("ELEMENTO ESTRUCTURAL REUBICADO"));
  const stopStart = html.indexOf("DG.stop=reason=>");
  const stopEnd = html.indexOf("DG.build=", stopStart);
  const stop = html.slice(stopStart, stopEnd);
  assert.ok(stop.indexOf("DG.scanVisual()") < stop.indexOf("DG.record('FIN DEL REGISTRO'"));
  assert.ok(stop.indexOf("DG.record('FIN DEL REGISTRO'") < stop.indexOf("DG.stopAt=performance.now()"));
  assert.ok(stop.indexOf("DG.stopAt=performance.now()") < stop.indexOf("DG.review=DG.reviewTrack()"));
});

test("el diagnóstico conserva toda la carrera y mide duración desde el cierre real", () => {
  assert.ok(html.includes("DG.stopAt=performance.now()"));
  assert.ok(html.includes("durationMs:Math.round((DG.stopAt||performance.now())-DG.t0)"));
  assert.ok(html.includes("events:DG.ev.slice(),samples:DG.sm.slice()"));
  assert.ok(html.includes("DG.ev.push({ms,type,data:data||null})"));
});


test("la auditoría global recorre todos los puntos de los seis mundos", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("sampleStep=Math.max(1,Math.floor(rayStep)||1)"));
  assert.ok(review.includes("for(let i=0;i<count;i+=sampleStep)"));
  assert.ok(review.includes("raySampleStep:sampleStep"));
  assert.ok(html.includes("DG.reviewTrack(1)"));
});


test("la auditoría transforma los puntos procedurales a coordenadas mundiales antes de raycast", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("world.computeWorldMatrix(true)"));
  assert.ok(review.includes("B.Vector3.TransformCoordinates(new V3(p[0],p[1],p[2]),wm)"));
  assert.ok(review.includes("const p=rayPts[i]"));
  assert.ok(review.includes("sourceCoordinateSpace:q?'world':'world-parent-transformed'"));
});


test("la auditoría procedural usa la altura real del trazado antes de transformar a coordenadas mundiales", () => {
  assert.ok(html.includes("Array.from(C,(p,i)=>[p.x,HT[i],p.z])"));
  assert.ok(html.includes("B.Vector3.TransformCoordinates(new V3(p[0],p[1],p[2]),wm)"));
});


test("la auditoría incluye taludes, paredes rocosas y montañas de los mundos procedurales", () => {
  assert.ok(html.includes("sh.name='terrain_shelf_'"));
  assert.ok(html.includes("cliff.name='terrain_cliff_'"));
  assert.ok(html.includes("m.name='terrain_mountain_'+k"));
  assert.ok(html.includes("/(terreno|terrain|ground)/i.test(nm(m))"));
});


test("la auditoría obtiene el material desde el mesh impactado por raycast y no pierde sus etiquetas", () => {
  assert.ok(html.includes("const materialAt=h=>{const mesh=h&&(h.pickedMesh||scene.meshes.find(m=>m.uniqueId===h.meshUniqueId));"));
});


test("la auditoría detecta terreno que invade ambos bordes de la calzada", () => {
  const start = html.indexOf("DG.reviewTrack=(rayStep=1)=>{");
  const end = html.indexOf("DG.tick=", start);
  const review = html.slice(start, end);
  assert.ok(review.includes("terrainEdgeIntrusions=[]"));
  assert.ok(review.includes("const inTunnel=!!(q&&tunnelRange&&i>=tunnelRange[0]&&i<=tunnelRange[1]);if(i%2===0&&!inTunnel)"));
  assert.ok(review.includes("const offset=9.8,eh=rayHits"));
  assert.ok(review.includes("h.pickedPoint.y>p[1]-.02"));
  assert.ok(review.includes("terrainEdgeIntrusions:{count:terrainEdgeIntrusions.length"));
});


test("el progreso por mundo sanea posiciones inválidas y conserva valores válidos", () => {
  assert.ok(html.includes("Number.isInteger(S.bp&&S.bp[i])&&S.bp[i]>=1&&S.bp[i]<=9?S.bp[i]:9"));
  assert.ok(html.includes("Number.isFinite(S.bt&&S.bt[i])&&S.bt[i]>=0?S.bt[i]:0"));
});

test("existe un único limpiador para todos los controles de carrera", () => {
  assert.ok(html.includes("function clearRaceControls(){"));
  for (const key of ["q.l=q.r=q.d=q.it=q.ax=q.gd=q.gi=q._it=q.gt=q._tn=0", "inp=PI[0]", "tiltSt=0", "step.pd=0"]) assert.ok(html.includes(key));
});

test("al perder el foco se liberan inmediatamente los controles físicos", () => {
  assert.ok(html.includes("addEventListener('blur',clearRaceControls)"));
});

test("al ocultar la aplicación la carrera queda pausada y ofrece reanudar o salir", () => {
  const start = html.indexOf("document.addEventListener('visibilitychange',()=>{");
  const end = html.indexOf("addEventListener('resize'", start);
  const handler = html.slice(start, end);
  assert.ok(start >= 0 && end > start);
  assert.ok(handler.includes("document.hidden&&(state==='race'||state==='cd')"));
  assert.ok(handler.includes("clearRaceControls();paused=1"));
  assert.ok(handler.includes("data-a=resume"));
  assert.ok(handler.includes("data-a=quit"));
});

test("la finalización de carrera es idempotente y no duplica recompensas", () => {
  assert.ok(html.includes("function endRace(){if(state!=='race')return;clearRaceControls();"));
});

test("el inicio de una nueva carrera elimina entradas residuales", () => {
  assert.ok(html.includes("function go2(){clearRaceControls();rev=0;"));
});

test("el botón de pausa libera los controles antes de mostrar el menú", () => {
  assert.ok(html.includes("if(state!='race'&&state!='cd')return;clearRaceControls();paused=1;"));
});

test("reanudar no hereda teclas o botones que estaban pulsados antes de la pausa", () => {
  assert.ok(html.includes("else if(a=='resume'){clearRaceControls();paused=0;"));
});

test("salir de una carrera pausada también limpia las entradas de todos los jugadores", () => {
  assert.ok(html.includes("else if(a=='quit'){clearRaceControls();paused=0;"));
});

test("los cambios de progreso inválidos no pueden crear tiempos negativos ni puestos fraccionarios", () => {
  assert.ok(html.includes("S.bp[i]>=1&&S.bp[i]<=9"));
  assert.ok(html.includes("S.bt[i]>=0?S.bt[i]:0"));
});


test("los gamepads desconectados liberan todos sus controles sin dejar entradas pegadas", () => {
  const start=html.indexOf("function pollPads(){"),end=html.indexOf("\nfunction respawn",start),src=html.slice(start,end);
  assert.ok(start>=0&&end>start);
  assert.ok(src.includes("const g=navigator.getGamepads?navigator.getGamepads():[]"));
  assert.ok(src.includes("q.ax=0;q.gd=q.gi=q.gt=0;if(!p)continue"));
});

test("el eje analógico del gamepad se valida y limita antes de entrar a la física", () => {
  const start=html.indexOf("function pollPads(){"),end=html.indexOf("\nfunction respawn",start),src=html.slice(start,end);
  assert.ok(src.includes("Number(p.axes&&p.axes[0])"));
  assert.ok(src.includes("Number.isFinite(raw)?clamp(raw,-1,1):0"));
  assert.ok(src.includes("Math.abs(x)>.15?x:0"));
});

test("las colisiones consultan las nueve celdas vecinas y no pierden obstáculos en los bordes de la cuadrícula", () => {
  const start=html.indexOf("function worldCollision(k){"),end=html.indexOf("\nfunction resolveKartPair",start),src=html.slice(start,end);
  assert.ok(src.includes("for(let x=gx-1;x<=gx+1;x++)for(let z=gz-1;z<=gz+1;z++)"));
  assert.ok(src.includes("near.add(c)"));
});

test("la consulta de colisiones elimina duplicados cuando un collider ocupa varias celdas", () => {
  const start=html.indexOf("function worldCollision(k){"),end=html.indexOf("\nfunction resolveKartPair",start),src=html.slice(start,end);
  assert.ok(src.includes("const gx=Math.floor(k.x/24),gz=Math.floor(k.z/24),near=new Set()"));
  assert.ok(src.includes("for(const c of near)"));
});

test("la física de obstáculos rechaza posiciones y velocidades no finitas", () => {
  const start=html.indexOf("function worldCollision(k){"),end=html.indexOf("\nfunction resolveKartPair",start),src=html.slice(start,end);
  assert.ok(src.includes("!Number.isFinite(k.x)||!Number.isFinite(k.z)||!Number.isFinite(k.vx)||!Number.isFinite(k.vz)"));
});

test("las colisiones entre karts ignoran estados vectoriales corruptos", () => {
  const start=html.indexOf("function resolveKartPair(A,Q){"),end=html.indexOf("\nfunction mkTrack",start),src=html.slice(start,end);
  assert.ok(src.includes("![A.x,A.z,Q.x,Q.z,A.vx,A.vz,Q.vx,Q.vz].every(Number.isFinite)"));
});

test("la masa usada al resolver choques entre karts siempre es positiva y finita", () => {
  assert.ok(html.includes("ma=Math.max(.1,Number.isFinite(KW(A))?KW(A):1)"));
  assert.ok(html.includes("mb=Math.max(.1,Number.isFinite(KW(Q))?KW(Q):1)"));
});

test("el respawn valida la pista y normaliza índices fuera de rango", () => {
  const start=html.indexOf("function respawn(k){"),end=html.indexOf("\nfunction rank",start),src=html.slice(start,end);
  assert.ok(src.includes("!Array.isArray(C)||!Array.isArray(Tg)||!C.length||C.length!==Tg.length"));
  assert.ok(src.includes("((raw%C.length)+C.length)%C.length"));
  assert.ok(src.includes("return true}"));
});

test("el paso de simulación neutraliza deltas temporales inválidos o excesivos", () => {
  const start=html.indexOf("function step(dt){");
  assert.ok(start>=0&&html.slice(start,start+100).includes("dt=Number.isFinite(dt)?clamp(dt,0,.06):0"));
});

test("la conducción limita el delta y el giro antes de aplicar fuerzas", () => {
  const start=html.indexOf("function drive(k,dt,st,dr){");
  const src=html.slice(start,start+240);
  assert.ok(src.includes("!Number.isFinite(dt)"));
  assert.ok(src.includes("dt=clamp(dt,0,.06)"));
  assert.ok(src.includes("st=Number.isFinite(st)?clamp(st,-1,1):0"));
});

test("el escalado de resolución protege DPR y resolución interna de valores inválidos", () => {
  assert.ok(html.includes("Number.isFinite(raw)&&raw>0?clamp(raw,.75,3):1"));
  assert.ok(html.includes("Number.isFinite(dres)?clamp(dres,.62,1):1"));
});


test("el cargador rechaza identificadores de mundo no válidos antes de formar rutas", () => {
  assert.ok(html.includes("!/^[a-z0-9_-]{1,48}$/i.test(l.glb)"));
});

test("las solicitudes simultáneas del mismo mundo comparten una única carga", () => {
  assert.ok(html.includes("const WLOAD=new Map()"));
  assert.ok(html.includes("if(WLOAD.has(id))return WLOAD.get(id)"));
  assert.ok(html.includes("WLOAD.set(id,task)"));
  assert.ok(html.includes("WLOAD.delete(id)"));
});

test("la descarga del JSON de pista tiene timeout y libera el temporizador", () => {
  assert.ok(html.includes("new AbortController()"));
  assert.ok(html.includes("setTimeout(()=>__controller.abort(),20000)"));
  assert.ok(html.includes("finally{clearTimeout(__timeout)}"));
});

test("el JSON de pista valida estructura y limita el tamaño antes de almacenarse", () => {
  assert.ok(html.includes("Array.isArray(__trackData.pts)"));
  assert.ok(html.includes("__trackData.pts.length>20000"));
  assert.ok(html.includes("p.every(Number.isFinite)"));
  assert.equal(toquiTrack.originalPoints, 575);
  assert.ok(toquiTrack.extension && Number.isInteger(toquiTrack.extension.pointCount));
  assert.equal(toquiTrack.expectedPoints, toquiTrack.pts.length);
  assert.equal(toquiTrack.pts.length, toquiTrack.originalPoints + toquiTrack.extension.pointCount);
  assert.ok(toquiTrack.pts.every(p => Array.isArray(p) && p.length === 3 && p.every(Number.isFinite)));
  assert.ok(html.includes("Array.isArray(__trackData.colliders)"));
  assert.ok(html.includes("__trackData.colliders.length>20000"));
});

test("los colliders del mundo validan tipo, radio y coordenadas finitas", () => {
  assert.ok(html.includes("!['c','s'].includes(c.t)"));
  assert.ok(html.includes("!Number.isFinite(c.r)||c.r<0||c.r>1000"));
  assert.ok(html.includes("!keys.every(k=>Number.isFinite(c[k]))"));
});

test("el progreso de importación GLB no divide por cero ni acepta bytes inválidos", () => {
  assert.ok(html.includes("Number.isFinite(e.loaded)&&Number.isFinite(e.total)&&e.total>0"));
  assert.ok(html.includes("clamp(e.loaded/e.total,0,1)"));
});

test("la importación GLB rechaza contenedores sin mallas renderizables", () => {
  assert.ok(html.includes("!Array.isArray(ac.meshes)||!ac.meshes.length||!ac.meshes.some(m=>m&&m.getTotalVertices&&m.getTotalVertices()>0)"));
  assert.ok(html.includes("ac.dispose();delete TRK[id]"));
});

test("el contenedor de assets se publica en caché solo después de convertir materiales", () => {
  const start=html.indexOf("async function loadWorldAssetsCore(l){"),end=html.indexOf("\nfunction ",start);
  const src=html.slice(start,end);
  assert.ok(src.indexOf("ac.meshes.forEach")>=0);
  assert.ok(src.indexOf("WAC[id]=ac")>src.indexOf("ac.meshes.forEach"));
});

test("el guardado calcula JSON una sola vez y limita el tamaño de datos persistidos", () => {
  assert.ok(html.includes("const data=JSON.stringify(S)"));
  assert.ok(html.includes("data.length<=2_000_000"));
});

test("el guardado informa correctamente si la persistencia local falla", () => {
  assert.ok(html.includes("return true}catch(e){return false}}"));
});
