(() => {
  "use strict";

  const canvas = document.getElementById("gameCanvas");
  const engine = new BABYLON.Engine(canvas, true, { preserveDrawingBuffer: true, antialias: true, stencil: true });
  const scene = new BABYLON.Scene(engine);
  scene.clearColor = new BABYLON.Color4(0.58, 0.78, 0.82, 1);
  scene.fogMode = BABYLON.Scene.FOGMODE_EXP;
  scene.fogColor = new BABYLON.Color3(0.58, 0.78, 0.82);
  scene.fogDensity = 0.0032;

  const camera = new BABYLON.FollowCamera("raceCamera", new BABYLON.Vector3(0, 8, -14), scene);
  camera.radius = 17;
  camera.heightOffset = 8;
  camera.rotationOffset = 180;
  camera.cameraAcceleration = 0.09;
  camera.maxCameraSpeed = 18;
  camera.lowerRadiusLimit = 10;
  camera.upperRadiusLimit = 24;

  const hemi = new BABYLON.HemisphericLight("hemi", new BABYLON.Vector3(0, 1, 0), scene);
  hemi.intensity = 1.18;
  hemi.diffuse = new BABYLON.Color3(1, 0.94, 0.78);
  hemi.groundColor = new BABYLON.Color3(0.20, 0.28, 0.19);

  const sun = new BABYLON.DirectionalLight("sun", new BABYLON.Vector3(-0.7, -1.2, 0.35), scene);
  sun.position = new BABYLON.Vector3(90, 130, -70);
  sun.intensity = 1.55;

  const shadow = new BABYLON.ShadowGenerator(2048, sun);
  shadow.useBlurExponentialShadowMap = true;
  shadow.blurKernel = 32;
  shadow.darkness = 0.42;

  function mat(name, color, roughness = 0.7) {
    const result = new BABYLON.PBRMaterial(name, scene);
    result.albedoColor = color;
    result.metallic = 0;
    result.roughness = roughness;
    return result;
  }

  const terrainMat = mat("terrain", new BABYLON.Color3(0.30, 0.48, 0.25), 0.92);
  const sandMat = mat("sand", new BABYLON.Color3(0.65, 0.52, 0.29), 0.94);
  const clayMat = mat("clay", new BABYLON.Color3(0.48, 0.22, 0.12), 0.86);
  const roadMat = mat("road", new BABYLON.Color3(0.20, 0.22, 0.21), 0.82);
  const curbRed = mat("curbRed", new BABYLON.Color3(0.72, 0.18, 0.11), 0.75);
  const curbCream = mat("curbCream", new BABYLON.Color3(0.94, 0.86, 0.67), 0.75);
  const fossilMat = mat("fossil", new BABYLON.Color3(0.95, 0.65, 0.18), 0.45);
  fossilMat.emissiveColor = new BABYLON.Color3(0.34, 0.18, 0.03);

  const world = BABYLON.MeshBuilder.CreateGround("world", { width: 360, height: 280, subdivisions: 32 }, scene);
  world.position.y = -0.42;
  world.material = terrainMat;
  world.receiveShadows = true;

  const trackPoints = [];
  for (let i = 0; i < 96; i++) {
    const t = i / 96 * Math.PI * 2;
    const pulse = 1 + Math.sin(t * 3) * 0.075 + Math.cos(t * 5) * 0.035;
    trackPoints.push(new BABYLON.Vector3(Math.cos(t) * 86 * pulse, 0, Math.sin(t) * 58 * pulse));
  }

  const leftEdge = [];
  const rightEdge = [];
  const leftCurbOuter = [];
  const rightCurbOuter = [];
  const tangents = [];
  for (let i = 0; i < trackPoints.length; i++) {
    const p = trackPoints[i];
    const next = trackPoints[(i + 1) % trackPoints.length];
    const tangent = next.subtract(p).normalize();
    tangents.push(tangent);
    const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
    leftEdge.push(p.add(normal.scale(10.5)));
    rightEdge.push(p.subtract(normal.scale(10.5)));
    leftCurbOuter.push(p.add(normal.scale(12.8)));
    rightCurbOuter.push(p.subtract(normal.scale(12.8)));
  }

  function ribbon(name, innerPath, outerPath, material, y = 0) {
    const paths = [innerPath.map(p => p.clone()).concat(), outerPath.map(p => p.clone()).concat()];
    paths.forEach(path => path.forEach(p => p.y = y));
    const mesh = BABYLON.MeshBuilder.CreateRibbon(name, { pathArray: paths, closePath: true, closeArray: false, sideOrientation: BABYLON.Mesh.DOUBLESIDE }, scene);
    mesh.material = material;
    mesh.receiveShadows = true;
    return mesh;
  }

  ribbon("road", leftEdge, rightEdge, roadMat, 0.02);
  ribbon("leftRunoff", leftCurbOuter, leftEdge, sandMat, 0.018);
  ribbon("rightRunoff", rightEdge, rightCurbOuter, sandMat, 0.018);

  for (let i = 0; i < trackPoints.length; i += 4) {
    const p = trackPoints[i];
    const t = tangents[i];
    const n = new BABYLON.Vector3(-t.z, 0, t.x);
    for (const side of [-1, 1]) {
      const curb = BABYLON.MeshBuilder.CreateBox(`curb${i}-${side}`, { width: 2.4, height: 0.42, depth: 1.0 }, scene);
      curb.position = p.add(n.scale(side * 11.65));
      curb.position.y = 0.20;
      curb.rotation.y = Math.atan2(t.x, t.z);
      curb.material = ((i / 4) % 2 === 0) ? curbCream : curbRed;
      curb.receiveShadows = true;
      shadow.addShadowCaster(curb);
    }
  }

  const finish = BABYLON.MeshBuilder.CreateBox("finishLine", { width: 21, height: 0.08, depth: 3.2 }, scene);
  finish.position = trackPoints[0].clone();
  finish.position.y = 0.09;
  finish.rotation.y = Math.atan2(tangents[0].x, tangents[0].z);
  const finishMat = mat("finish", new BABYLON.Color3(0.94, 0.94, 0.90), 0.5);
  finish.material = finishMat;
  for (let i = 0; i < 8; i++) {
    const tile = BABYLON.MeshBuilder.CreateBox(`finishTile${i}`, { width: 2.5, height: 0.035, depth: 3.2 }, scene);
    tile.position = finish.position.add(new BABYLON.Vector3(-8.75 + i * 2.5, 0.06, 0));
    tile.rotation.y = finish.rotation.y;
    tile.material = i % 2 === 0 ? finishMat : mat(`blackTile${i}`, new BABYLON.Color3(0.08, 0.09, 0.09), 0.7);
  }

  function addMountain(x, z, scale, color) {
    const mountain = BABYLON.MeshBuilder.CreateCylinder(`mountain${x}${z}`, { diameterTop: 0, diameterBottom: 70 * scale, height: 55 * scale, tessellation: 7 }, scene);
    mountain.position = new BABYLON.Vector3(x, 18 * scale - 0.5, z);
    mountain.material = mat(`mountainMat${x}${z}`, color, 0.95);
  }
  addMountain(-145, 105, 1.15, new BABYLON.Color3(0.38, 0.42, 0.38));
  addMountain(155, 115, 1.35, new BABYLON.Color3(0.43, 0.44, 0.40));
  addMountain(-15, 155, 0.85, new BABYLON.Color3(0.30, 0.39, 0.36));

  function addTree(index, angle, radius, scale = 1) {
    const x = Math.cos(angle) * radius;
    const z = Math.sin(angle) * (radius * 0.68);
    const trunk = BABYLON.MeshBuilder.CreateCylinder(`trunk${index}`, { diameter: 1.1 * scale, height: 5.5 * scale, tessellation: 8 }, scene);
    trunk.position = new BABYLON.Vector3(x, 2.35 * scale - 0.25, z);
    trunk.material = mat(`trunkMat${index}`, new BABYLON.Color3(0.30, 0.18, 0.10), 0.95);
    shadow.addShadowCaster(trunk);

    for (let j = 0; j < 3; j++) {
      const crown = BABYLON.MeshBuilder.CreateIcoSphere(`crown${index}-${j}`, { radius: (2.8 - j * 0.35) * scale, subdivisions: 1 }, scene);
      crown.position = new BABYLON.Vector3(x + (j - 1) * 1.1 * scale, (6.2 + j * 0.15) * scale - 0.25, z);
      crown.material = mat(`leafMat${index}-${j}`, new BABYLON.Color3(0.14 + j * 0.025, 0.36 + j * 0.018, 0.17), 0.88);
      crown.receiveShadows = true;
      shadow.addShadowCaster(crown);
    }
  }

  for (let i = 0; i < 34; i++) {
    const angle = i / 34 * Math.PI * 2;
    addTree(i, angle, i % 2 === 0 ? 132 : 118, 0.75 + (i % 5) * 0.07);
  }

  function addFossilSign(index, angle) {
    const p = trackPoints[Math.floor(angle / (Math.PI * 2) * trackPoints.length) % trackPoints.length].clone();
    const post = BABYLON.MeshBuilder.CreateCylinder(`signPost${index}`, { diameter: 0.28, height: 4.2 }, scene);
    post.position = p.add(new BABYLON.Vector3(16, 1.8, 4));
    post.material = clayMat;
    const plate = BABYLON.MeshBuilder.CreateBox(`sign${index}`, { width: 3.8, height: 1.8, depth: 0.18 }, scene);
    plate.position = post.position.add(new BABYLON.Vector3(0, 1.15, 0));
    plate.material = mat(`signMat${index}`, new BABYLON.Color3(0.86, 0.74, 0.48), 0.82);
  }
  addFossilSign(0, 0.4);
  addFossilSign(1, 2.1);
  addFossilSign(2, 4.1);
  addFossilSign(3, 5.4);

  function createDinosaur(name, skinColor, player = false) {
    const root = new BABYLON.TransformNode(name, scene);
    const skin = mat(`${name}Skin`, skinColor, 0.72);
    const dark = mat(`${name}Dark`, new BABYLON.Color3(0.10, 0.09, 0.08), 0.78);

    const body = BABYLON.MeshBuilder.CreateIcoSphere(`${name}Body`, { radius: 2.65, subdivisions: 3 }, scene);
    body.scaling = new BABYLON.Vector3(1.28, 0.78, 0.88);
    body.position = new BABYLON.Vector3(-0.45, 2.2, 0);
    body.material = skin;
    body.parent = root;

    const chest = BABYLON.MeshBuilder.CreateIcoSphere(`${name}Chest`, { radius: 1.55, subdivisions: 2 }, scene);
    chest.scaling = new BABYLON.Vector3(1, 1.12, 0.88);
    chest.position = new BABYLON.Vector3(1.82, 2.72, 0);
    chest.material = skin;
    chest.parent = root;

    const neck = BABYLON.MeshBuilder.CreateCylinder(`${name}Neck`, { diameterTop: 1.18, diameterBottom: 1.65, height: 3.15, tessellation: 12 }, scene);
    neck.position = new BABYLON.Vector3(3.05, 4.05, 0);
    neck.rotation.z = -0.58;
    neck.material = skin;
    neck.parent = root;

    const head = BABYLON.MeshBuilder.CreateIcoSphere(`${name}Head`, { radius: 1.45, subdivisions: 3 }, scene);
    head.scaling = new BABYLON.Vector3(1.35, 0.72, 0.82);
    head.position = new BABYLON.Vector3(4.25, 5.15, 0);
    head.material = skin;
    head.parent = root;

    const jaw = BABYLON.MeshBuilder.CreateIcoSphere(`${name}Jaw`, { radius: 0.78, subdivisions: 2 }, scene);
    jaw.scaling = new BABYLON.Vector3(1.45, 0.35, 0.75);
    jaw.position = new BABYLON.Vector3(4.92, 4.55, 0);
    jaw.material = mat(`${name}JawMat`, new BABYLON.Color3(0.78, 0.62, 0.48), 0.82);
    jaw.parent = root;

    const tail = BABYLON.MeshBuilder.CreateCylinder(`${name}Tail`, { diameterTop: 0.16, diameterBottom: 1.45, height: 6.2, tessellation: 10 }, scene);
    tail.position = new BABYLON.Vector3(-4.25, 2.05, 0);
    tail.rotation.z = 1.18;
    tail.material = skin;
    tail.parent = root;

    for (const z of [-1.45, 1.45]) {
      for (const x of [-1.55, 0.95]) {
        const leg = BABYLON.MeshBuilder.CreateCylinder(`${name}Leg${x}${z}`, { diameter: 0.82, height: 2.35, tessellation: 10 }, scene);
        leg.position = new BABYLON.Vector3(x, 0.65, z);
        leg.material = player ? dark : skin;
        leg.parent = root;
        const foot = BABYLON.MeshBuilder.CreateIcoSphere(`${name}Foot${x}${z}`, { radius: 0.72, subdivisions: 2 }, scene);
        foot.scaling = new BABYLON.Vector3(1.18, 0.42, 0.75);
        foot.position = new BABYLON.Vector3(x - 0.15, -0.18, z);
        foot.material = dark;
        foot.parent = root;
      }
    }

    if (player) {
      const saddle = BABYLON.MeshBuilder.CreateCylinder(`${name}Saddle`, { diameter: 2.7, height: 0.38, tessellation: 16 }, scene);
      saddle.position = new BABYLON.Vector3(-0.25, 3.05, 0);
      saddle.material = mat(`${name}SaddleMat`, new BABYLON.Color3(0.98, 0.62, 0.16), 0.58);
      saddle.parent = root;
      const raceNumber = BABYLON.MeshBuilder.CreateBox(`${name}Number`, { width: 1.25, height: 0.12, depth: 1.05 }, scene);
      raceNumber.position = new BABYLON.Vector3(-0.25, 3.28, 0);
      raceNumber.material = mat(`${name}NumberMat`, new BABYLON.Color3(0.95, 0.92, 0.78), 0.5);
      raceNumber.parent = root;
    }

    root.scaling.setAll(0.62);
    return root;
  }

  const player = createDinosaur("Chilesaurus", new BABYLON.Color3(0.70, 0.24, 0.12), true);
  const aiNames = ["Gonkoken", "Arackar", "Atacamatitan", "Stegouros", "Jakapil"];
  const aiProfiles = [
    { aggression: 0.018, skill: 0.75, laneStyle: 1 },
    { aggression: 0.012, skill: 0.58, laneStyle: -1 },
    { aggression: 0.020, skill: 0.82, laneStyle: 1 },
    { aggression: 0.010, skill: 0.68, laneStyle: -1 },
    { aggression: 0.016, skill: 0.72, laneStyle: 1 }
  ];
  const aiColors = [
    new BABYLON.Color3(0.20, 0.43, 0.36), new BABYLON.Color3(0.60, 0.48, 0.18),
    new BABYLON.Color3(0.32, 0.50, 0.28), new BABYLON.Color3(0.47, 0.25, 0.18),
    new BABYLON.Color3(0.24, 0.40, 0.48)
  ];
  const racers = aiNames.map((name, i) => {
    const racer = createDinosaur(name, aiColors[i], false);
    racer.userData = { name, index: 68 - i * 5, speed: 0.30 + i * 0.012, profile: aiProfiles[i], laneBias: aiProfiles[i].laneStyle };
    return racer;
  });

  [player, ...racers].forEach(racer => {
    racer.getChildMeshes(false).forEach(mesh => {
      mesh.receiveShadows = true;
      shadow.addShadowCaster(mesh);
    });
  });

  const powerUps = [];
  for (let i = 0; i < 12; i++) {
    const index = Math.floor(i * trackPoints.length / 12);
    const root = new BABYLON.TransformNode(`fossilRoot${i}`, scene);
    root.position = trackPoints[index].clone();
    root.position.y = 2.2;

    const base = BABYLON.MeshBuilder.CreateCylinder(`fossilBase${i}`, { diameter: 2.7, height: 0.28, tessellation: 20 }, scene);
    base.material = mat(`fossilBaseMat${i}`, i % 4 === 0 ? new BABYLON.Color3(0.18, 0.54, 0.58) : new BABYLON.Color3(0.92, 0.57, 0.12), 0.38);
    base.parent = root;

    const gem = BABYLON.MeshBuilder.CreateIcoSphere(`fossilGem${i}`, { radius: 1.05, subdivisions: 2 }, scene);
    gem.position.y = 1.15;
    gem.material = i % 4 === 0 ? mat(`fossilBlue${i}`, new BABYLON.Color3(0.18, 0.64, 0.72), 0.25) : fossilMat;
    gem.parent = root;

    root.userData = { active: true, respawn: 720, type: i % 4 === 0 ? "shield" : (i % 2 === 0 ? "boost" : "slow") };
    powerUps.push(root);
  }

  const dustMat = new BABYLON.ParticleSystem("dust", 220, scene);
  dustMat.particleTexture = null;
  dustMat.emitter = player;
  dustMat.minEmitBox = new BABYLON.Vector3(-1.2, 0.1, -1);
  dustMat.maxEmitBox = new BABYLON.Vector3(1.2, 0.2, 1);
  dustMat.color1 = new BABYLON.Color4(0.66, 0.55, 0.36, 0.52);
  dustMat.color2 = new BABYLON.Color4(0.78, 0.68, 0.48, 0.18);
  dustMat.colorDead = new BABYLON.Color4(0.78, 0.68, 0.48, 0);
  dustMat.minSize = 0.18;
  dustMat.maxSize = 0.65;
  dustMat.minLifeTime = 0.25;
  dustMat.maxLifeTime = 0.7;
  dustMat.emitRate = 18;
  dustMat.speed = 0.8;
  dustMat.start();
  dustMat.stop();

  let running = false;
  let paused = false;
  let countdownActive = false;
  let countdownTimer = null;
  let lap = 1;
  let boost = 100;
  let shield = 0;
  let collisionCooldown = 0;
  let speed = 0;
  let angle = 0;
  let previousTrackIndex = 0;
  let playerTrackIndex = 0;
  let toastTimer = null;
  const passedCheckpoints = new Set();
  const checkpointIndexes = [24, 48, 72];
  const keys = {};

  window.addEventListener("keydown", event => {
    const key = event.key.toLowerCase();
    keys[key] = true;
    if (["arrowup", "arrowdown", "arrowleft", "arrowright", " ", "shift"].includes(key)) event.preventDefault();
    if (event.key === "Escape" && running) togglePause();
  });
  window.addEventListener("keyup", event => keys[event.key.toLowerCase()] = false);

  function nearestTrackIndex(position) {
    let nearest = 0;
    let distance = Infinity;
    for (let i = 0; i < trackPoints.length; i++) {
      const d = BABYLON.Vector3.DistanceSquared(position, trackPoints[i]);
      if (d < distance) { distance = d; nearest = i; }
    }
    return nearest;
  }

  function tangentFor(index) {
    return tangents[index].clone();
  }

  function resetRace() {
    lap = 1;
    boost = 100;
    shield = 0;
    speed = 0;
    previousTrackIndex = 0;
    playerTrackIndex = 0;
    passedCheckpoints.clear();

    const start = trackPoints[0];
    const tangent = tangentFor(0);
    player.position = start.add(tangent.scale(-5));
    player.position.y = 0.55;
    angle = Math.atan2(tangent.x, tangent.z);
    player.rotation.y = angle;

    racers.forEach((racer, i) => {
      const side = i % 2 === 0 ? -1 : 1;
      const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
      racer.position = start.add(tangent.scale(-7 - i * 3)).add(normal.scale(side * (2.8 + Math.floor(i / 2) * 2.2)));
      racer.position.y = 0.55;
      racer.rotation.y = angle;
      racer.userData.index = (68 - i * 5 + 96) % 96;
    });

    powerUps.forEach((power, i) => {
      power.setEnabled(true);
      power.userData.active = true;
      power.userData.respawn = 720;
    });
  }

  function togglePause() {
    paused = !paused;
    document.getElementById("pause").style.display = paused ? "block" : "none";
  }

  function endRace() {
    running = false;
    const finalPosition = document.getElementById("position").textContent;
    document.getElementById("result").textContent = `Terminaste en ${finalPosition} · ERA final completada`;
    document.getElementById("hud").style.display = "none";
    document.getElementById("controls").style.display = "none";
    document.getElementById("speed").style.display = "none";
    document.getElementById("furiaBar").style.display = "none";
    document.getElementById("drift").style.display = "none";
    document.getElementById("shieldRing").style.display = "none";
    document.getElementById("victory").style.display = "block";
  }

  function showMenu() {
    running = false;
    paused = false;
    countdownActive = false;
    clearInterval(countdownTimer);
    document.getElementById("countdown").style.display = "none";
    document.getElementById("menu").style.display = "block";
    document.getElementById("victory").style.display = "none";
    document.getElementById("pause").style.display = "none";
    document.getElementById("hud").style.display = "none";
    document.getElementById("controls").style.display = "none";
    document.getElementById("speed").style.display = "none";
    document.getElementById("furiaBar").style.display = "none";
    document.getElementById("drift").style.display = "none";
    document.getElementById("shieldRing").style.display = "none";
    document.getElementById("powerToast").style.display = "none";
  }

  function startRace() {
    resetRace();
    running = true;
    paused = false;
    countdownActive = true;
    document.getElementById("menu").style.display = "none";
    document.getElementById("victory").style.display = "none";
    document.getElementById("pause").style.display = "none";
    document.getElementById("hud").style.display = "block";
    document.getElementById("controls").style.display = "block";
    document.getElementById("speed").style.display = "block";
    document.getElementById("furiaBar").style.display = "block";

    const countdown = document.getElementById("countdown");
    countdown.style.display = "block";
    const stages = ["3", "2", "1", "¡CORRE!"];
    let stage = 0;
    countdown.textContent = stages[stage];
    clearInterval(countdownTimer);
    countdownTimer = setInterval(() => {
      stage++;
      if (stage < stages.length) {
        countdown.textContent = stages[stage];
      } else {
        clearInterval(countdownTimer);
        countdown.style.display = "none";
        countdownActive = false;
      }
    }, 700);
  }

  document.getElementById("start").addEventListener("click", startRace);
  document.getElementById("again").addEventListener("click", startRace);
  document.getElementById("resume").addEventListener("click", togglePause);
  document.getElementById("menuBtn").addEventListener("click", showMenu);
  document.getElementById("how").addEventListener("click", () => alert("← →: girar\n↑: acelerar\n↓: frenar\nEspacio: furia\nShift: derrape\nEsc: pausa"));

  resetRace();
  camera.lockedTarget = player;

  function updatePlayer() {
    if (!running || paused || countdownActive) return;
    const accelerate = keys["arrowup"] || keys["w"];
    const reverse = keys["arrowdown"] || keys["s"];
    const left = keys["arrowleft"] || keys["a"];
    const right = keys["arrowright"] || keys["d"];
    const drifting = keys["shift"];

    if (accelerate) speed = Math.min(drifting ? 1.12 : 0.88, speed + 0.027);
    else if (reverse) speed = Math.max(-0.30, speed - 0.019);
    else speed *= 0.986;

    if (keys[" "] && boost > 0) {
      speed = Math.min(1.38, speed + 0.045);
      boost = Math.max(0, boost - 1);
      dustMat.start();
    } else {
      boost = Math.min(100, boost + 0.20);
      dustMat.emitRate = speed > 0.5 ? 28 : 7;
      if (speed < 0.45) dustMat.stop();
    }

    if (left) angle += (speed >= 0 ? 1 : -1) * (drifting ? 0.038 : 0.024);
    if (right) angle -= (speed >= 0 ? 1 : -1) * (drifting ? 0.038 : 0.024);

    document.getElementById("drift").style.display = (drifting && Math.abs(speed) > 0.35) ? "block" : "none";
    camera.fov = BABYLON.Scalar.Lerp(camera.fov, 0.78 + Math.min(speed, 1.38) * 0.09, 0.08);

    const forward = new BABYLON.Vector3(Math.sin(angle), 0, Math.cos(angle));
    player.position.addInPlace(forward.scale(speed));
    player.position.y = 0.55;
    player.rotation.y = angle;

    playerTrackIndex = nearestTrackIndex(player.position);
    checkpointIndexes.forEach(index => {
      if (playerTrackIndex >= index && previousTrackIndex < index) passedCheckpoints.add(index);
    });

    if (previousTrackIndex > 88 && playerTrackIndex < 9 && passedCheckpoints.size === checkpointIndexes.length) {
      lap++;
      passedCheckpoints.clear();
      if (lap > 3) { lap = 3; endRace(); }
    }
    previousTrackIndex = playerTrackIndex;

    if (shield > 0) shield--;
    if (collisionCooldown > 0) collisionCooldown--;

    if (collisionCooldown === 0) {
      for (const racer of racers) {
        if (BABYLON.Vector3.Distance(player.position, racer.position) < 3.6) {
          if (shield > 0) {
            speed *= 0.72;
            shield = Math.max(0, shield - 90);
            showPowerToast("ESCUDO RESISTIÓ EL GOLPE");
          } else {
            speed *= 0.38;
            racer.position.addInPlace(player.position.subtract(racer.position).normalize().scale(-2));
            showPowerToast("CHOQUE · RECUPÉRATE");
          }
          collisionCooldown = 120;
          break;
        }
      }
    }
  }

  function updateRacers() {
    if (!running || paused || countdownActive) return;
    racers.forEach(racer => {
      const data = racer.userData;
      const pursuitPressure = (lap - 1) * data.profile.aggression;
      data.index = (data.index + data.speed + pursuitPressure) % trackPoints.length;
      const nextIndex = Math.floor(data.index);
      const target = trackPoints[nextIndex].clone();
      const tangent = tangentFor(nextIndex);
      const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
      const laneWave = Math.sin(performance.now() * 0.0012 + aiNames.indexOf(data.name)) * data.profile.skill;
      const lane = (2.1 + laneWave) * data.laneBias;
      target.addInPlace(normal.scale(lane));
      target.y = 0.55;
      const direction = target.subtract(racer.position).normalize();
      racer.position.addInPlace(direction.scale(Math.min(data.speed * 0.22, 0.82)));
      racer.position.y = 0.55;
      racer.rotation.y = Math.atan2(direction.x, direction.z);
    });
  }

  function showPowerToast(label) {
    const toast = document.getElementById("powerToast");
    toast.textContent = label;
    toast.style.display = "block";
    requestAnimationFrame(() => { toast.style.opacity = "1"; toast.style.transform = "translateX(-50%) translateY(0)"; });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(-50%) translateY(12px)";
      setTimeout(() => { if (toast.style.opacity === "0") toast.style.display = "none"; }, 180);
    }, 1400);
  }

  function updatePowerUps() {
    if (!running || paused || countdownActive) return;
    powerUps.forEach(power => {
      power.rotation.y += 0.018;
      power.position.y = 2.2 + Math.sin(performance.now() * 0.002 + power.name.length) * 0.28;
      if (!power.userData.active) {
        power.userData.respawn -= 1;
        if (power.userData.respawn <= 0) {
          power.userData.active = true;
          power.userData.respawn = 720;
          power.setEnabled(true);
        }
        return;
      }
      if (BABYLON.Vector3.Distance(player.position, power.position) < 3.9) {
        power.userData.active = false;
        power.userData.respawn = 720;
        power.setEnabled(false);
        if (power.userData.type === "boost") {
          boost = Math.min(100, boost + 38);
          speed = Math.min(1.38, speed + 0.18);
          showPowerToast("IMPULSO DE FÓSIL");
        }
        if (power.userData.type === "shield") {
          shield = 300;
          showPowerToast("ESCUDO ACTIVADO");
        }
        if (power.userData.type === "slow") {
          speed *= 0.45;
          racers.forEach(racer => racer.userData.speed *= 0.96);
          showPowerToast("TORMENTA DE POLVO");
        }
      }
    });

    document.getElementById("shieldRing").style.display = shield > 0 ? "block" : "none";
  }

  function updateHud() {
    document.getElementById("lap").textContent = `${Math.min(lap, 3)}/3`;
    document.getElementById("boost").textContent = Math.ceil(boost);
    document.getElementById("speedValue").textContent = Math.round(Math.abs(speed) * 220);
    document.getElementById("furiaFill").style.width = `${boost}%`;
    let position = 1;
    for (const racer of racers) {
      const forwardDistance = (racer.userData.index - playerTrackIndex + trackPoints.length) % trackPoints.length;
      if (forwardDistance > 0 && forwardDistance < trackPoints.length / 2) position++;
    }
    document.getElementById("position").textContent = `${Math.min(position, 6)}/6`;
  }

  engine.runRenderLoop(() => {
    updatePlayer();
    updateRacers();
    updatePowerUps();
    updateHud();
    scene.render();
  });

  window.addEventListener("resize", () => engine.resize());
})();
