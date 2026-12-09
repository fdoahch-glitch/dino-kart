// Track Manager - Genera pistas curvas a partir de puntos de control
class TrackManager {
  constructor(scene) {
    this.scene = scene;
    this.width = 20;
    this.wallHeight = 2;
  }

  // Interpolación Catmull-Rom para suavizar la pista
  catmullRom(points, segmentsPerSegment = 8) {
    const result = [];
    const n = points.length;
    for (let i = 0; i < n; i++) {
      const p0 = points[(i - 1 + n) % n];
      const p1 = points[i];
      const p2 = points[(i + 1) % n];
      const p3 = points[(i + 2) % n];
      for (let s = 0; s < segmentsPerSegment; s++) {
        const t = s / segmentsPerSegment;
        const t2 = t * t;
        const t3 = t2 * t;
        const x =
          0.5 *
          (2 * p1.x +
            (-p0.x + p2.x) * t +
            (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 +
            (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3);
        const z =
          0.5 *
          (2 * p1.z +
            (-p0.z + p2.z) * t +
            (2 * p0.z - 5 * p1.z + 4 * p2.z - p3.z) * t2 +
            (-p0.z + 3 * p1.z - 3 * p2.z + p3.z) * t3);
        result.push({ x, z });
      }
    }
    return result;
  }

  // Construir pista a partir de definición
  build(trackDef) {
    const points = trackDef.points;
    const width = trackDef.width || this.width;
    const path = this.catmullRom(points, 10);

    // Calcular tangentes y normales
    const tangents = path.map((p, i) => {
      const next = path[(i + 1) % path.length];
      const dx = next.x - p.x;
      const dz = next.z - p.z;
      const len = Math.hypot(dx, dz) || 1;
      return { x: dx / len, z: dz / len };
    });

    // Bordes izquierdo/derecho
    const leftEdge = [];
    const rightEdge = [];
    path.forEach((p, i) => {
      const t = tangents[i];
      const nx = -t.z; // normal izquierda
      const nz = t.x;
      leftEdge.push(new BABYLON.Vector3(p.x + nx * (width / 2), 0, p.z + nz * (width / 2)));
      rightEdge.push(new BABYLON.Vector3(p.x - nx * (width / 2), 0, p.z - nz * (width / 2)));
    });

    // Suelo (ribbon)
    const ground = BABYLON.MeshBuilder.CreateRibbon(
      "trackGround",
      { pathArray: [leftEdge, rightEdge], closePath: true, closeArray: false },
      this.scene,
    );
    const groundMat = new BABYLON.StandardMaterial("trackGroundMat", this.scene);
    groundMat.diffuseColor = new BABYLON.Color3(0.35, 0.35, 0.35);
    ground.material = groundMat;

    // Paredes laterales
    const wallMat = new BABYLON.StandardMaterial("wallMat", this.scene);
    wallMat.diffuseColor = new BABYLON.Color3(0.8, 0.2, 0.2);
    const wallSegments = 40;
    const step = Math.max(1, Math.floor(path.length / wallSegments));
    for (let i = 0; i < path.length; i += step) {
      const p = path[i];
      const t = tangents[i];
      const nx = -t.z;
      const nz = t.x;
      const leftWall = BABYLON.MeshBuilder.CreateBox(
        `leftWall${i}`,
        { width: 1, height: this.wallHeight, depth: 4 },
        this.scene,
      );
      leftWall.position = new BABYLON.Vector3(
        p.x + nx * (width / 2 + 0.5),
        this.wallHeight / 2,
        p.z + nz * (width / 2 + 0.5),
      );
      leftWall.rotation.y = Math.atan2(t.x, t.z);
      leftWall.material = wallMat;

      const rightWall = BABYLON.MeshBuilder.CreateBox(
        `rightWall${i}`,
        { width: 1, height: this.wallHeight, depth: 4 },
        this.scene,
      );
      rightWall.position = new BABYLON.Vector3(
        p.x - nx * (width / 2 + 0.5),
        this.wallHeight / 2,
        p.z - nz * (width / 2 + 0.5),
      );
      rightWall.rotation.y = Math.atan2(t.x, t.z);
      rightWall.material = wallMat;
    }

    // Checkpoints (invisibles) a lo largo de la pista
    const checkpoints = [];
    const cpCount = 6;
    const cpStep = Math.floor(path.length / cpCount);
    for (let c = 0; c < cpCount; c++) {
      const idx = (c * cpStep) % path.length;
      const p = path[idx];
      const cp = BABYLON.MeshBuilder.CreateBox(
        `checkpoint${c}`,
        { width: width, height: 0.1, depth: 2 },
        this.scene,
      );
      cp.position = new BABYLON.Vector3(p.x, 0.05, p.z);
      cp.isVisible = false;
      checkpoints.push(cp);
    }

    // Línea de meta en el primer punto
    const finish = BABYLON.MeshBuilder.CreateBox(
      "finishLine",
      { width: width, height: 0.1, depth: 2 },
      this.scene,
    );
    finish.position = new BABYLON.Vector3(path[0].x, 0.05, path[0].z);
    const finishMat = new BABYLON.StandardMaterial("finishMat", this.scene);
    finishMat.diffuseColor = new BABYLON.Color3(1, 1, 1);
    finish.material = finishMat;

    // Cajas de power-up (item boxes) a lo largo de la pista
    const itemBoxes = [];
    const boxCount = 8;
    const boxStep = Math.floor(path.length / boxCount);
    for (let b = 0; b < boxCount; b++) {
      const idx = (b * boxStep + Math.floor(boxStep / 2)) % path.length;
      const p = path[idx];
      const box = BABYLON.MeshBuilder.CreateBox(
        `itemBox${b}`,
        { size: 1.5 },
        this.scene,
      );
      box.position = new BABYLON.Vector3(p.x, 1.5, p.z);
      const boxMat = new BABYLON.StandardMaterial(`itemBoxMat${b}`, this.scene);
      boxMat.diffuseColor = new BABYLON.Color3(1, 0.84, 0);
      boxMat.emissiveColor = new BABYLON.Color3(0.3, 0.25, 0);
      box.material = boxMat;
      itemBoxes.push(box);
    }

    // Posición de inicio
    const startP = path[0];
    const startT = tangents[0];
    const startRotation = Math.atan2(startT.x, startT.z);

    return {
      path,
      checkpoints,
      itemBoxes,
      start: {
        position: new BABYLON.Vector3(startP.x, 1, startP.z - 5),
        rotation: startRotation,
      },
      finish,
    };
  }
}

// Definiciones de pistas
const TRACKS = [
  {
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
  },
  {
    name: "Ovalo Rápido",
    width: 18,
    laps: 3,
    points: [
      { x: 0, z: 200 },
      { x: 80, z: 100 },
      { x: 80, z: -100 },
      { x: 0, z: -200 },
      { x: -80, z: -100 },
      { x: -80, z: 100 },
    ],
  },
];

// Exportar para uso global
window.TrackManager = TrackManager;
window.TRACKS = TRACKS;
