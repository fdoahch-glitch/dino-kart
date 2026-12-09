(() => {
  const canvas = document.getElementById("gameCanvas");
  const engine = new BABYLON.Engine(canvas, true, { preserveDrawingBuffer: true, stencil: true });

  const scene = new BABYLON.Scene(engine);
  scene.clearColor = new BABYLON.Color4(0.62, 0.78, 0.71, 1);
  scene.collisionsEnabled = true;

  const camera = new BABYLON.FollowCamera("raceCamera", new BABYLON.Vector3(0, 8, -12), scene);
  camera.radius = 14;
  camera.heightOffset = 7;
  camera.rotationOffset = 180;
  camera.cameraAcceleration = 0.08;
  camera.maxCameraSpeed = 12;

  new BABYLON.HemisphericLight("sun", new BABYLON.Vector3(0, 1, 0), scene).intensity = 1.1;
  const sun = new BABYLON.DirectionalLight("shadowSun", new BABYLON.Vector3(-1, -2, -1), scene);
  sun.intensity = 1.0;

  const trackPoints = [];
  for (let i = 0; i < 72; i++) {
    const t = i / 72 * Math.PI * 2;
    const wobble = 1 + Math.sin(t * 3) * 0.08 + Math.sin(t * 7) * 0.025;
    trackPoints.push(new BABYLON.Vector3(Math.cos(t) * 72 * wobble, 0, Math.sin(t) * 46 * wobble));
  }

  const leftEdge = [];
  const rightEdge = [];
  for (let i = 0; i < trackPoints.length; i++) {
    const p = trackPoints[i];
    const next = trackPoints[(i + 1) % trackPoints.length];
    const tangent = next.subtract(p).normalize();
    const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
    leftEdge.push(p.add(normal.scale(9)));
    rightEdge.push(p.subtract(normal.scale(9)));
  }

  const ground = BABYLON.MeshBuilder.CreateRibbon("track", {
    pathArray: [leftEdge, rightEdge], closePath: true, closeArray: false, sideOrientation: BABYLON.Mesh.DOUBLESIDE
  }, scene);
  ground.receiveShadows = true;
  const trackMat = new BABYLON.StandardMaterial("trackMat", scene);
  trackMat.diffuseColor = new BABYLON.Color3(0.38, 0.36, 0.30);
  trackMat.specularColor = new BABYLON.Color3(0.05, 0.05, 0.05);
  ground.material = trackMat;

  const scenery = BABYLON.MeshBuilder.CreateGround("world", { width: 240, height: 180 }, scene);
  scenery.position.y = -0.25;
  const terrainMat = new BABYLON.StandardMaterial("terrain", scene);
  terrainMat.diffuseColor = new BABYLON.Color3(0.35, 0.48, 0.27);
  scenery.material = terrainMat;

  const wallMat = new BABYLON.StandardMaterial("wallMat", scene);
  wallMat.diffuseColor = new BABYLON.Color3(0.55, 0.28, 0.17);
  for (let i = 0; i < trackPoints.length; i += 4) {
    const p = trackPoints[i];
    const next = trackPoints[(i + 1) % trackPoints.length];
    const tangent = next.subtract(p).normalize();
    const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
    for (const side of [-1, 1]) {
      const wall = BABYLON.MeshBuilder.CreateBox(`barrera${i}-${side}`, { width: 2.8, height: 1.4, depth: 0.25 }, scene);
      wall.position = p.add(normal.scale(side * 10));
      wall.position.y = 0.7;
      wall.rotation.y = Math.atan2(tangent.x, tangent.z);
      wall.material = wallMat;
    }
  }

  for (let i = 0; i < 7; i += 1) {
    const t = i / 7 * Math.PI * 2 + 0.8;
    const tree = BABYLON.MeshBuilder.CreateCylinder(`tree${i}`, { diameterTop: 0, diameterBottom: 3.2, height: 7 }, scene);
    tree.position = new BABYLON.Vector3(Math.cos(t) * 112, 3.5, Math.sin(t) * 76);
    const treeMat = new BABYLON.StandardMaterial(`treeMat${i}`, scene);
    treeMat.diffuseColor = new BABYLON.Color3(0.18 + i * 0.01, 0.38, 0.19);
    tree.material = treeMat;
  }

  function makeDinosaur(name, color, isPlayer) {
    const root = new BABYLON.TransformNode(name, scene);
    root.position.y = 0.55;

    const bodyMat = new BABYLON.StandardMaterial(`${name}Body`, scene);
    bodyMat.diffuseColor = color;
    bodyMat.specularColor = new BABYLON.Color3(0.12, 0.12, 0.12);

    const body = BABYLON.MeshBuilder.CreateSphere(`${name}BodyMesh`, { diameterX: 4.2, diameterY: 2.4, diameterZ: 2.4, segments: 16 }, scene);
    body.scaling.z = 1.25;
    body.position.y = 1.25;
    body.material = bodyMat;
    body.parent = root;

    const neck = BABYLON.MeshBuilder.CreateCylinder(`${name}Neck`, { diameterTop: 1.3, diameterBottom: 1.8, height: 2.4 }, scene);
    neck.position = new BABYLON.Vector3(2.15, 2.2, 0);
    neck.rotation.z = -0.7;
    neck.material = bodyMat;
    neck.parent = root;

    const head = BABYLON.MeshBuilder.CreateSphere(`${name}Head`, { diameterX: 2.2, diameterY: 1.45, diameterZ: 1.8 }, scene);
    head.position = new BABYLON.Vector3(3.15, 3.15, 0);
    head.material = bodyMat;
    head.parent = root;

    const tail = BABYLON.MeshBuilder.CreateCylinder(`${name}Tail`, { diameterTop: 0.15, diameterBottom: 1.2, height: 4.2 }, scene);
    tail.position = new BABYLON.Vector3(-3.2, 1.15, 0);
    tail.rotation.z = 1.15;
    tail.material = bodyMat;
    tail.parent = root;

    const legMat = new BABYLON.StandardMaterial(`${name}LegMat`, scene);
    legMat.diffuseColor = new BABYLON.Color3(0.18, 0.15, 0.12);
    for (const x of [-1.35, 1.35]) {
      for (const z of [-0.85, 0.85]) {
        const leg = BABYLON.MeshBuilder.CreateCylinder(`${name}Leg`, { diameter: 0.7, height: 1.8 }, scene);
        leg.position = new BABYLON.Vector3(x, 0.45, z);
        leg.material = legMat;
        leg.parent = root;
      }
    }

    if (isPlayer) {
      const shellMat = new BABYLON.StandardMaterial(`${name}Shell`, scene);
      shellMat.diffuseColor = new BABYLON.Color3(0.95, 0.63, 0.18);
      const saddle = BABYLON.MeshBuilder.CreateBox(`${name}Saddle`, { width: 1.8, height: 0.18, depth: 1.7 }, scene);
      saddle.position = new BABYLON.Vector3(-0.2, 2.25, 0);
      saddle.material = shellMat;
      saddle.parent = root;
    }

    root.scaling.setAll(0.72);
    return root;
  }

  const player = makeDinosaur("Chilesaurus", new BABYLON.Color3(0.72, 0.27, 0.16), true);
  const aiColors = [
    new BABYLON.Color3(0.22, 0.43, 0.33), new BABYLON.Color3(0.72, 0.60, 0.23),
    new BABYLON.Color3(0.38, 0.48, 0.24), new BABYLON.Color3(0.58, 0.34, 0.20),
    new BABYLON.Color3(0.32, 0.51, 0.52)
  ];
  const names = ["Gonkoken", "Arackar", "Atacamatitan", "Stegouros", "Jakapil"];
  const racers = [];
  aiColors.forEach((color, i) => {
    const racer = makeDinosaur(names[i], color, false);
    racer.userData = { name: names[i], index: (i + 2) * 2, speed: 0.24 + i * 0.012 };
    racers.push(racer);
  });

  const powerUps = [];
  for (let i = 0; i < 10; i++) {
    const index = Math.floor(i * trackPoints.length / 10);
    const box = BABYLON.MeshBuilder.CreateBox(`fosil${i}`, { size: 2.2 }, scene);
    box.position = trackPoints[index].clone();
    box.position.y = 1.8;
    const mat = new BABYLON.StandardMaterial(`fosilMat${i}`, scene);
    mat.diffuseColor = i % 3 === 0 ? new BABYLON.Color3(0.20, 0.48, 0.60) : new BABYLON.Color3(0.95, 0.65, 0.20);
    mat.emissiveColor = mat.diffuseColor.scale(0.18);
    box.material = mat;
    box.userData = { active: true, type: i % 3 === 0 ? "shield" : (i % 2 === 0 ? "boost" : "slow") };
    powerUps.push(box);
  }

  const shadowGenerator = new BABYLON.ShadowGenerator(1024, sun);
  shadowGenerator.useBlurExponentialShadowMap = true;
  [player, ...racers].forEach(racer => racer.getDescendants().forEach(mesh => mesh.receiveShadows = true));

  let running = false;
  let paused = false;
  let lap = 1;
  let boost = 100;
  let shield = 0;
  let speed = 0;
  let angle = 0;
  let previousTrackIndex = 0;
  let playerTrackIndex = 0;
  const passedCheckpoints = new Set();
  const checkpointIndexes = [18, 36, 54];

  const keys = {};
  window.addEventListener("keydown", event => {
    const controlKeys = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " ", "Shift"];
    keys[event.key.toLowerCase()] = true;
    if (controlKeys.includes(event.key)) event.preventDefault();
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
    const next = trackPoints[(index + 1) % trackPoints.length];
    return next.subtract(trackPoints[index]).normalize();
  }

  function placeStarterGrid() {
    const start = trackPoints[0];
    const tangent = tangentFor(0);
    player.position = start.add(tangent.scale(-4));
    player.rotation.y = Math.atan2(tangent.x, tangent.z);
    angle = player.rotation.y;
    racers.forEach((racer, i) => {
      const side = i % 2 === 0 ? -1 : 1;
      const lane = 2.5 + Math.floor(i / 2) * 2;
      const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
      racer.position = start.add(tangent.scale(-5 - i * 2)).add(normal.scale(side * lane));
      racer.rotation.y = player.rotation.y;
      racer.userData.index = (trackPoints.length - 5 - i * 2) % trackPoints.length;
    });
  }

  function resetRace() {
    lap = 1;
    boost = 100;
    shield = 0;
    speed = 0;
    previousTrackIndex = 0;
    playerTrackIndex = 0;
    passedCheckpoints.clear();
    placeStarterGrid();
  }

  function togglePause() {
    paused = !paused;
    document.getElementById("pause").style.display = paused ? "block" : "none";
  }

  function endRace() {
    running = false;
    document.getElementById("hud").style.display = "none";
    document.getElementById("controls").style.display = "none";
    document.getElementById("victory").style.display = "block";
  }

  function showMenu() {
    running = false;
    paused = false;
    document.getElementById("menu").style.display = "block";
    document.getElementById("victory").style.display = "none";
    document.getElementById("pause").style.display = "none";
  }

  function startRace() {
    resetRace();
    running = true;
    paused = false;
    document.getElementById("menu").style.display = "none";
    document.getElementById("victory").style.display = "none";
    document.getElementById("pause").style.display = "none";
    document.getElementById("hud").style.display = "block";
    document.getElementById("controls").style.display = "block";
  }

  document.getElementById("start").addEventListener("click", startRace);
  document.getElementById("again").addEventListener("click", startRace);
  document.getElementById("resume").addEventListener("click", togglePause);
  document.getElementById("menuBtn").addEventListener("click", showMenu);
  document.getElementById("how").addEventListener("click", () => alert("← →: girar\n↑: acelerar\n↓: frenar\nEspacio: furia\nShift: derrape\nEsc: pausa"));

  placeStarterGrid();
  camera.lockedTarget = player;

  function updatePlayer() {
    if (!running || paused) return;

    const accelerate = keys["arrowup"] || keys["w"];
    const reverse = keys["arrowdown"] || keys["s"];
    const left = keys["arrowleft"] || keys["a"];
    const right = keys["arrowright"] || keys["d"];
    const drifting = keys["shift"];

    if (accelerate) speed = Math.min(drifting ? 1.05 : 0.82, speed + 0.025);
    else if (reverse) speed = Math.max(-0.28, speed - 0.018);
    else speed *= 0.985;

    if (keys[" "] && boost > 0) {
      speed = Math.min(1.28, speed + 0.04);
      boost = Math.max(0, boost - 0.9);
    } else {
      boost = Math.min(100, boost + 0.18);
    }

    if (left) angle += (speed >= 0 ? 1 : -1) * (drifting ? 0.035 : 0.023);
    if (right) angle -= (speed >= 0 ? 1 : -1) * (drifting ? 0.035 : 0.023);

    const forward = new BABYLON.Vector3(Math.sin(angle), 0, Math.cos(angle));
    player.position.addInPlace(forward.scale(speed));
    player.rotation.y = angle;

    playerTrackIndex = nearestTrackIndex(player.position);
    const nearest = trackPoints[playerTrackIndex];
    if (BABYLON.Vector3.Distance(player.position, nearest) > 16) {
      speed *= 0.94;
    }

    checkpointIndexes.forEach(index => {
      if (playerTrackIndex >= index && previousTrackIndex < index) {
        passedCheckpoints.add(index);
      }
    });

    if (previousTrackIndex > 62 && playerTrackIndex < 8 && passedCheckpoints.size === checkpointIndexes.length) {
      lap++;
      passedCheckpoints.clear();
      if (lap > 3) {
        lap = 3;
        endRace();
      }
    }
    previousTrackIndex = playerTrackIndex;

    if (shield > 0) shield--;
  }

  function updateRacers() {
    if (!running || paused) return;
    racers.forEach(racer => {
      const data = racer.userData;
      data.index = (data.index + data.speed) % trackPoints.length;
      const nextIndex = Math.floor(data.index);
      const target = trackPoints[nextIndex].clone();
      const tangent = tangentFor(nextIndex);
      const normal = new BABYLON.Vector3(-tangent.z, 0, tangent.x);
      const lane = names.indexOf(data.name) % 2 === 0 ? -2.2 : 2.2;
      target.addInPlace(normal.scale(lane));
      const direction = target.subtract(racer.position).normalize();
      racer.position.addInPlace(direction.scale(Math.min(data.speed * 0.16, 0.7)));
      racer.rotation.y = Math.atan2(direction.x, direction.z);
    });
  }

  function updatePowerUps() {
    if (!running || paused) return;
    powerUps.forEach(box => {
      box.rotation.y += 0.025;
      box.rotation.x += 0.008;
      if (!box.userData.active) return;
      if (BABYLON.Vector3.Distance(player.position, box.position) < 3.8) {
        box.userData.active = false;
        box.setEnabled(false);
        if (box.userData.type === "boost") boost = Math.min(100, boost + 38);
        if (box.userData.type === "shield") shield = 300;
        if (box.userData.type === "slow") {
          speed *= 0.45;
          racers.forEach(racer => racer.userData.speed *= 0.96);
        }
      }
    });
  }

  function updateHud() {
    document.getElementById("lap").textContent = `${Math.min(lap, 3)}/3`;
    document.getElementById("boost").textContent = Math.ceil(boost);
    let position = 1;
    for (const racer of racers) {
      const forwardDistance = (racer.userData.index - playerTrackIndex + trackPoints.length) % trackPoints.length;
      if (forwardDistance > 0 && forwardDistance < trackPoints.length / 2) position++;
    }
    position = Math.min(position, racers.length + 1);
    document.getElementById("position").textContent = `${position}/6`;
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
