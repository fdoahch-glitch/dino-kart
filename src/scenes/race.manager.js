// Race Manager - Controla la lógica de la carrera y oponentes mejorados
class RaceManager {
  constructor(scene, camera) {
    this.scene = scene;
    this.camera = camera;
    this.lapCount = 1;
    this.maxLaps = 3;
    this.players = [];
    this.opponents = [];
    this.checkpoints = [];
    this.currentLap = 0;
    this.score = 0;

    // Configuración de carrera
    this.trackWidth = 20;
    this.trackLength = 500;
    this.numLanes = 3;

    // Configuración de oponentes mejorada
    this.opponentSpeeds = [0.8, 1.0, 1.2, 1.1, 0.9, 1.3, 1.0]; // Velocidades variadas
    this.opponentDriftAngles = [0.3, 0.35, 0.28, 0.32, 0.31, 0.29, 0.33]; // Ángulos de drift
    this.opponentLanePositions = [0, 0, 0, 0, 0, 0, 0]; // Posiciones en carril
    this.opponentTargetSpeeds = []; // Objetivos de velocidad para cada oponente
  }

  // Crear el coche del jugador
  createPlayerCar() {
    // Cuerpo del carro
    const car = BABYLON.MeshBuilder.CreateBox(
      "playerCar",
      { size: 2 },
      this.scene,
    );
    car.position.y = 1; // Altura del suelo

    // Color naranja estilo Boom Karts
    car.material = new BABYLON.StandardMaterial("carMaterial", this.scene);
    car.material.diffuseColor = new BABYLON.Color3(1, 0.5, 0); // Naranja

    // Ruedas
    const wheelMaterial = new BABYLON.StandardMaterial("wheelMat", this.scene);
    wheelMaterial.diffuseColor = new BABYLON.Color3(0, 0, 0);

    // Ruedas delanteras
    const frontLeftWheel = BABYLON.MeshBuilder.CreateCylinder(
      "frontLeftWheel",
      { diameter: 1.2, height: 0.4 },
      this.scene,
    );
    frontLeftWheel.position = new BABYLON.Vector3(-0.8, 0.2, -0.8);
    frontLeftWheel.rotation.x = Math.PI / 2;
    frontLeftWheel.material = wheelMaterial;

    const frontRightWheel = BABYLON.MeshBuilder.CreateCylinder(
      "frontRightWheel",
      { diameter: 1.2, height: 0.4 },
      this.scene,
    );
    frontRightWheel.position = new BABYLON.Vector3(0.8, 0.2, -0.8);
    frontRightWheel.rotation.x = Math.PI / 2;
    frontRightWheel.material = wheelMaterial;

    // Ruedas traseras
    const backLeftWheel = BABYLON.MeshBuilder.CreateCylinder(
      "backLeftWheel",
      { diameter: 1.2, height: 0.4 },
      this.scene,
    );
    backLeftWheel.position = new BABYLON.Vector3(-0.8, 0.2, 0.8);
    backLeftWheel.rotation.x = Math.PI / 2;
    backLeftWheel.material = wheelMaterial;

    const backRightWheel = BABYLON.MeshBuilder.CreateCylinder(
      "backRightWheel",
      { diameter: 1.2, height: 0.4 },
      this.scene,
    );
    backRightWheel.position = new BABYLON.Vector3(0.8, 0.2, 0.8);
    backRightWheel.rotation.x = Math.PI / 2;
    backRightWheel.material = wheelMaterial;

    // Agregar al carro como padre
    const carRoot = new BABYLON.TransformNode("carRoot", this.scene);
    car.parent = carRoot;
    carRoot.position.y = 1;

    // Agregar información del jugador
    this.players.push({
      car,
      root: carRoot,
      speed: 0,
      drift: 0,
      boost: 100,
      lane: 1, // Carril central (0=izquierda, 1=central, 2=derecha)
    });

    return carRoot;
  }

  // Crear oponentes con IA mejorada
  createOpponents() {
    const opponentColors = [
      new BABYLON.Color3(0, 0.5, 1), // Azul
      new BABYLON.Color3(0, 1, 0.2), // Verde
      new BABYLON.Color3(1, 1, 0), // Amarillo
      new BABYLON.Color3(1, 0, 0), // Rojo
      new BABYLON.Color3(0.8, 0, 0.8), // Morado
      new BABYLON.Color3(0, 1, 1), // Cyan
      new BABYLON.Color3(1, 0.7, 0.8), // Rosa
    ];

    for (let i = 0; i < 7; i++) {
      // Crear cuerpo del oponente
      const opponentCar = BABYLON.MeshBuilder.CreateBox(
        `opponentCar${i}`,
        { size: 2 },
        this.scene,
      );
      opponentCar.position.y = 1;
      opponentCar.material = new BABYLON.StandardMaterial(
        `opponentMaterial${i}`,
        this.scene,
      );
      opponentCar.material.diffuseColor = opponentColors[i];

      // Ruedas del oponente
      const opponentWheelMaterial = new BABYLON.StandardMaterial(
        `opponentWheelMat${i}`,
        this.scene,
      );
      opponentWheelMaterial.diffuseColor = new BABYLON.Color3(0, 0, 0);

      for (let j = 0; j < 4; j++) {
        const opponentWheel = BABYLON.MeshBuilder.CreateCylinder(
          `opponentWheel${i}${j}`,
          { diameter: 1.2, height: 0.4 },
          this.scene,
        );
        opponentWheel.position.y = 0.2;
        opponentWheel.rotation.x = Math.PI / 2;
        opponentWheel.material = opponentWheelMaterial;

        // Posicionar ruedas según posición del oponente en carril
        const laneOffset = this.opponentLanePositions[i] * 0.8;
        if (j === 0) {
          // Delantera izquierda
          opponentWheel.position.z = -0.8 + laneOffset;
        } else if (j === 1) {
          // Delantera derecha
          opponentWheel.position.z = -0.8 - laneOffset;
        } else if (j === 2) {
          // Trasera izquierda
          opponentWheel.position.z = 0.8 + laneOffset;
        } else {
          // Trasera derecha
          opponentWheel.position.z = 0.8 - laneOffset;
        }
      }

      // Nodo raíz del oponente
      const opponentRoot = new BABYLON.TransformNode(
        `opponentRoot${i}`,
        this.scene,
      );
      opponentCar.parent = opponentRoot;

      // Configurar comportamiento de IA para este oponente
      this.opponents.push({
        car: opponentCar,
        root: opponentRoot,
        speed: 0,
        drift: 0,
        boost: 100,
        lane: Math.floor(Math.random() * 3), // Carril aleatorio inicial
        targetLane: Math.floor(Math.random() * 3), // Objetivo de carril
        timer: 0,
        baseSpeed: this.opponentSpeeds[i] || 1.0,
      });
    }

    return this.opponents;
  }

  // Actualizar lógica de IA de oponentes
  updateOpponents(deltaTime) {
    // Actualizar cada oponente
    this.opponents.forEach((opponent, index) => {
      // Lógica de drift inteligente
      this.updateOpponentDrift(opponent, deltaTime);

      // Lógica de cambio de carril
      this.updateOpponentLane(opponent, deltaTime);

      // Actualizar posición y velocidad
      this.updateOpponentPosition(opponent, deltaTime);

      // Aplicar gravedad y física básica
      opponent.root.position.y = 1; // Mantener en el suelo
    });
  }

  // Lógica de drift inteligente para oponentes
  updateOpponentDrift(opponent, deltaTime) {
    // Los oponentes hacen drift en curvas para mantener velocidad
    const trackWidth = 20;
    const driftThreshold = 15; // Grados aproximadamente

    // Verificar si el oponente está en una "curva" (simulado)
    const isInCurve = Math.abs(opponent.root.position.x) > trackWidth / 2 - 2;

    if (isInCurve && opponent.boost > 20) {
      // Aplicar drift para mantener velocidad en curvas
      opponent.drift = Math.min(1, opponent.drift + deltaTime * 0.1);
      opponent.speed = opponent.baseSpeed * (1 + opponent.drift * 0.5);
    } else {
      // Reducir drift cuando sale de la curva
      opponent.drift = Math.max(0, opponent.drift - deltaTime * 0.2);
      opponent.speed = opponent.baseSpeed * (1 - opponent.drift * 0.2);
    }
  }

  // Lógica de cambio de carril para oponentes
  updateOpponentLane(opponent, deltaTime) {
    // Los oponentes cambian de carril para adelantar o evitar obstáculos
    opponent.timer += deltaTime;

    // Cambiar de carril cada 2-3 segundos
    if (opponent.timer > 2000 + Math.random() * 1000) {
      // Elegir nuevo carril aleatorio (o ligeramente mejor/peor)
      const possibleLanes = [0, 1, 2].filter((lane) => lane !== opponent.lane);
      opponent.targetLane =
        possibleLanes[Math.floor(Math.random() * possibleLanes.length)];

      opponent.timer = 0;
    }

    // Mover suavemente hacia el carril objetivo
    const laneDiff = opponent.targetLane - opponent.lane;
    if (Math.abs(laneDiff) === 1) {
      // Un carril lejos - moverse gradualmente
      opponent.lane += Math.sign(laneDiff) * deltaTime * 0.05;
      if (Math.abs(opponent.lane - opponent.targetLane) < 0.1) {
        opponent.lane = opponent.targetLane;
        opponent.timer = 0;
      }
    }
  }

  // Actualizar posición del oponente
  updateOpponentPosition(opponent, deltaTime) {
    // Movimiento básico en su carril
    const lanePositions = [
      -1, // Izquierda
      0, // Centro
      1, // Derecha
    ];

    const targetX = lanePositions[opponent.lane] || 0;

    // Moverse hacia la posición objetivo con suavidad
    opponent.root.position.x += (targetX - opponent.root.position.x) * 0.1;

    // Avanzar en z (dirección de la carrera)
    opponent.root.position.z -= opponent.speed * deltaTime * 10;

    // Rotación simple para que parezca que están conduciendo
    opponent.root.rotation.z = -Math.PI / 2;
  }
}
