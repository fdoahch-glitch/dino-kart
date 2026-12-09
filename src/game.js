// Game - Motor principal del juego Boom Karts Clone
class Game {
  constructor() {
    this.engine = null;
    this.scene = null;
    this.camera = null;
    this.canvas = null;
    this.playerCar = null;
    this.raceManager = null;
    this.audioManager = null;
    this.socket = null;
    this.isRunning = false;
    this.isAudioOn = true;
    this.keys = {};
    this.speed = 0;
    this.maxSpeed = 0.5;
    this.acceleration = 0.02;
    this.deceleration = 0.01;
    this.turnSpeed = 0.03;
    this.boost = 100;
    this.boostConsumption = 0.5;
    this.boostRecharge = 0.2;
    this.lap = 1;
    this.maxLaps = 3;
    this.score = 0;
    this.position = 1;
    this.trackLength = 500;
    this.trackWidth = 20;
    this.checkpoints = [];
    this.currentCheckpoint = 0;
    this.lastTime = 0;
    this.deltaTime = 0;
    this.track = null; // Added: store track as class property
  }

  init() {
    // Ocultar loading
    const loading = document.getElementById("loading");
    if (loading) loading.style.display = "none";

    // Obtener canvas
    this.canvas = document.createElement("canvas");
    this.canvas.id = "renderCanvas";
    document.getElementById("canvas-container").appendChild(this.canvas);

    // Crear engine Babylon.js
    this.engine = new BABYLON.Engine(this.canvas, true, {
      preserveDrawingBuffer: true,
      stencil: true,
    });

    // Crear escena
    this.scene = new BABYLON.Scene(this.engine);
    this.scene.clearColor = new BABYLON.Color4(0.53, 0.81, 0.92, 1.0); // Cielo azul

    // Crear cámara
    this.camera = new BABYLON.FollowCamera(
      "followCam",
      new BABYLON.Vector3(0, 10, -20),
      this.scene,
    );
    this.camera.radius = 15;
    this.camera.heightOffset = 8;
    this.camera.rotationOffset = 180;
    this.camera.cameraAcceleration = 0.05;
    this.camera.maxCameraSpeed = 10;

    // Crear luces
    const hemiLight = new BABYLON.HemisphericLight(
      "hemiLight",
      new BABYLON.Vector3(0, 1, 0),
      this.scene,
    );
    hemiLight.intensity = 0.7;

    const dirLight = new BABYLON.DirectionalLight(
      "dirLight",
      new BABYLON.Vector3(-1, -2, -1),
      this.scene,
    );
    dirLight.intensity = 0.5;

    // Crear pista curva con TrackManager
    this.trackManager = new TrackManager(this.scene);
    const trackDef = (window.TRACKS && window.TRACKS[0]) || {
      name: "Circuito Clásico",
      width: 20,
      laps: 3,
      points: [
        { x: 0, z: 240 },
        { x: 0, z: 120 },
        { x: 60, z: 60 },
        { x: 120, z: 0 },
        { x: 60, z: -60 },
        { x: 0, z: -120 },
        { x: -60, z: -60 },
        { x: -120, z: 0 },
        { x: -60, z: 60 },
      ],
    };
    this.track = this.trackManager.build(trackDef); // Store track as class property
    this.checkpoints = this.track.checkpoints;
    this.itemBoxes = this.track.itemBoxes;

    // Crear RaceManager
    this.raceManager = new RaceManager(this.scene, this.camera);
    this.playerCar = this.raceManager.createPlayerCar();
    this.raceManager.createOpponents();

    // Posicionar jugador en el inicio
    this.playerCar.position = this.track.start.position.clone();
    this.playerCar.rotation.y = this.track.start.rotation;

    // Configurar cámara para seguir al jugador
    this.camera.lockedTarget = this.playerCar;

    // Inicializar audio
    this.audioManager = window.audioManager;
    if (this.audioManager) {
      this.audioManager.init();
    }

    // Conectar socket
    this.connectSocket();

    // Configurar controles
    this.setupControls();

    // Iniciar bucle de renderizado
    this.engine.runRenderLoop(() => {
      this.update();
      this.scene.render();
    });

    // Redimensionar ventana
    window.addEventListener("resize", () => {
      this.engine.resize();
    });

    console.log("🎮 Juego inicializado");
  }

  createTrack() {
    // Suelo de la pista
    const ground = BABYLON.MeshBuilder.CreateGround(
      "ground",
      { width: this.trackWidth * 2, height: this.trackLength },
      this.scene,
    );
    const groundMat = new BABYLON.StandardMaterial("groundMat", this.scene);
    groundMat.diffuseColor = new BABYLON.Color3(0.3, 0.3, 0.3);
    ground.material = groundMat;

    // Paredes laterales
    const leftWall = BABYLON.MeshBuilder.CreateBox(
      "leftWall",
      { width: 1, height: 2, depth: this.trackLength },
      this.scene,
    );
    leftWall.position.x = -this.trackWidth;
    leftWall.position.y = 1;
    const wallMat = new BABYLON.StandardMaterial("wallMat", this.scene);
    wallMat.diffuseColor = new BABYLON.Color3(0.8, 0.2, 0.2);
    leftWall.material = wallMat;

    const rightWall = BABYLON.MeshBuilder.CreateBox(
      "rightWall",
      { width: 1, height: 2, depth: this.trackLength },
      this.scene,
    );
    rightWall.position.x = this.trackWidth;
    rightWall.position.y = 1;
    rightWall.material = wallMat;

    // Línea de meta
    const finishLine = BABYLON.MeshBuilder.CreateBox(
      "finishLine",
      { width: this.trackWidth * 2, height: 0.1, depth: 2 },
      this.scene,
    );
    finishLine.position.z = -this.trackLength / 2 + 10;
    finishLine.position.y = 0.05;
    const finishMat = new BABYLON.StandardMaterial("finishMat", this.scene);
    finishMat.diffuseColor = new BABYLON.Color3(1, 1, 1);
    finishLine.material = finishMat;

    // Checkpoints
    for (let i = 0; i < 5; i++) {
      const cp = BABYLON.MeshBuilder.CreateBox(
        `checkpoint${i}`,
        { width: this.trackWidth * 2, height: 0.1, depth: 1 },
        this.scene,
      );
      cp.position.z = -this.trackLength / 2 + 10 + (i + 1) * (this.trackLength / 6);
      cp.position.y = 0.05;
      cp.isVisible = false;
      this.checkpoints.push(cp);
    }

    // Cielo
    const skybox = BABYLON.MeshBuilder.CreateBox("skyBox", { size: 1000 }, this.scene);
    const skyboxMaterial = new BABYLON.StandardMaterial("skyBox", this.scene);
    skyboxMaterial.backFaceCulling = false;
    skyboxMaterial.diffuseColor = new BABYLON.Color3(0.53, 0.81, 0.92);
    skybox.material = skyboxMaterial;
  }

  connectSocket() {
    try {
      this.socket = io("http://localhost:8080");
      this.socket.on("connect", () => {
        console.log("🔌 Conectado al servidor");
      });
      this.socket.on("disconnect", () => {
        console.log("🔌 Desconectado del servidor");
      });
    } catch (e) {
      console.warn("⚠️ No se pudo conectar al servidor:", e);
    }
  }

  setupControls() {
    window.addEventListener("keydown", (e) => {
      this.keys[e.key.toLowerCase()] = true;
      if (e.key === " ") e.preventDefault();
    });

    window.addEventListener("keyup", (e) => {
      this.keys[e.key.toLowerCase()] = false;
    });
  }

  update() {
    if (!this.isRunning) return;

    const now = performance.now();
    this.deltaTime = (now - this.lastTime) / 1000;
    this.lastTime = now;

    if (this.deltaTime > 0.1) this.deltaTime = 0.1;

    this.handleInput();
    this.updatePlayer();
    this.updateOpponents();
    this.updateHUD();
    this.checkLap();
  }

  handleInput() {
    const up = this.keys["w"] || this.keys["arrowup"];
    const down = this.keys["s"] || this.keys["arrowdown"];
    const left = this.keys["a"] || this.keys["arrowleft"];
    const right = this.keys["d"] || this.keys["arrowright"];
    const brake = this.keys[" "];
    const boost = this.keys["shift"];

    // Aceleración
    if (up) {
      this.speed = Math.min(this.maxSpeed, this.speed + this.acceleration);
    } else if (down) {
      this.speed = Math.max(-this.maxSpeed / 2, this.speed - this.acceleration);
    } else {
      this.speed *= 0.98;
    }

    // Freno
    if (brake) {
      this.speed *= 0.9;
    }

    // Turbo
    if (boost && this.boost > 0) {
      this.speed = Math.min(this.maxSpeed * 1.5, this.speed + this.acceleration * 2);
      this.boost = Math.max(0, this.boost - this.boostConsumption);
      if (this.audioManager) this.audioManager.playSound("nitro", { duration: 200 });
    } else {
      this.boost = Math.min(100, this.boost + this.boostRecharge);
    }

    // Giro
    if (left) {
      this.playerCar.rotation.y += this.turnSpeed * (this.speed > 0 ? 1 : -1);
    }
    if (right) {
      this.playerCar.rotation.y -= this.turnSpeed * (this.speed > 0 ? 1 : -1);
    }
  }

  updatePlayer() {
    // Mover el coche en la dirección que apunta
    const forward = new BABYLON.Vector3(
      Math.sin(this.playerCar.rotation.y),
      0,
      Math.cos(this.playerCar.rotation.y),
    );
    this.playerCar.position.addInPlace(forward.scale(this.speed));

    // Mantener en la pista
    this.playerCar.position.x = Math.max(
      -this.trackWidth + 1,
      Math.min(this.trackWidth - 1, this.playerCar.position.x),
    );

    // Sonido de motor
    if (this.audioManager && Math.abs(this.speed) > 0.01) {
      this.audioManager.playEngineSound(Math.abs(this.speed) / this.maxSpeed);
    }
  }

  updateOpponents() {
    if (this.raceManager) {
      this.raceManager.updateOpponents(this.deltaTime);
    }
  }

  updateHUD() {
    const speedHud = document.getElementById("speed-hud");
    const lapHud = document.getElementById("lap-hud");
    const posHud = document.getElementById("position-hud");

    if (speedHud) {
      speedHud.textContent = `Velocidad: ${Math.round(Math.abs(this.speed) * 200)} km/h`;
    }
    if (lapHud) {
      lapHud.textContent = `Vuelta: ${this.lap}/${this.maxLaps}`;
    }
    if (posHud) {
      posHud.textContent = `Posición: ${this.position}º`;
    }
  }

  checkLap() {
    // Verificar si cruzó la línea de meta
    const finishZ = -this.trackLength / 2 + 10;
    if (this.playerCar.position.z < finishZ + 2 && this.playerCar.position.z > finishZ - 2) {
      if (this.currentCheckpoint >= this.checkpoints.length - 1) {
        this.lap++;
        this.currentCheckpoint = 0;
        this.score += 100;
        if (this.audioManager) this.audioManager.playSound("boost", { duration: 300 });

        if (this.lap > this.maxLaps) {
          this.endGame();
        }
      }
    }

    // Verificar checkpoints
    for (let i = this.currentCheckpoint; i < this.checkpoints.length; i++) {
      const cp = this.checkpoints[i];
      if (this.playerCar.position.z < cp.position.z + 2 && this.playerCar.position.z > cp.position.z - 2) {
        this.currentCheckpoint = i + 1;
        break;
      }
    }
  }

  startGame() {
    document.getElementById("main-menu").style.display = "none";
    document.getElementById("game-over").style.display = "none";
    this.isRunning = true;
    this.lap = 1;
    this.score = 0;
    this.boost = 100;
    this.speed = 0;
    this.currentCheckpoint = 0;

    // Resetear posición del jugador (usando this.track en lugar de track suelto)
    this.playerCar.position = this.track ? this.track.start.position.clone() : new BABYLON.Vector3(0, 1, this.trackLength / 2 - 20);
    this.playerCar.rotation.y = this.track ? this.track.start.rotation : 0;

    // Resetear oponentes
    if (this.raceManager) {
      this.raceManager.opponents.forEach((opp, i) => {
        opp.root.position = new BABYLON.Vector3(
          (i % 3 - 1) * 3,
          1,
          this.trackLength / 2 - 20 - (i + 1) * 5,
        );
        opp.speed = 0;
      });
    }

    this.lastTime = performance.now();

    if (this.audioManager && this.isAudioOn) {
      this.audioManager.playMusic();
    }

    console.log("🏁 Carrera iniciada");
  }

  endGame() {
    this.isRunning = false;
    if (this.audioManager) this.audioManager.stopMusic();

    const gameOver = document.getElementById("game-over");
    const finalPos = document.getElementById("final-position");
    if (gameOver) gameOver.style.display = "flex";
    if (finalPos) finalPos.textContent = `Posición: ${this.position}º - Puntuación: ${this.score}`;

    console.log("🏁 Carrera terminada");
  }

  resetToMenu() {
    document.getElementById("game-over").style.display = "none";
    document.getElementById("main-menu").style.display = "flex";
  }

  toggleAudio() {
    this.isAudioOn = !this.isAudioOn;
    const btns = document.querySelectorAll(".btn.secondary");
    btns.forEach((btn) => {
      btn.textContent = this.isAudioOn ? "🔊 Audio: ON" : "🔇 Audio: OFF";
    });

    if (this.audioManager) {
      if (this.isAudioOn && this.isRunning) {
        this.audioManager.playMusic();
      } else {
        this.audioManager.stopMusic();
      }
    }
  }
}

// Exportar para uso global
window.Game = Game;