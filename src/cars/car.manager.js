// Car Manager - Fábrica de coches con personalización
class CarManager {
  constructor(scene) {
    this.scene = scene;
  }

  createCar(options = {}) {
    const color = options.color || new BABYLON.Color3(1, 0.5, 0);
    const size = options.size || 2;

    const car = BABYLON.MeshBuilder.CreateBox(
      options.name || "car",
      { size },
      this.scene,
    );
    car.position.y = 1;
    const mat = new BABYLON.StandardMaterial("carMat", this.scene);
    mat.diffuseColor = color;
    car.material = mat;

    // Ruedas
    const wheelMat = new BABYLON.StandardMaterial("wheelMat", this.scene);
    wheelMat.diffuseColor = new BABYLON.Color3(0, 0, 0);
    const wheelPositions = [
      new BABYLON.Vector3(-0.8, 0.2, -0.8),
      new BABYLON.Vector3(0.8, 0.2, -0.8),
      new BABYLON.Vector3(-0.8, 0.2, 0.8),
      new BABYLON.Vector3(0.8, 0.2, 0.8),
    ];
    wheelPositions.forEach((pos, i) => {
      const w = BABYLON.MeshBuilder.CreateCylinder(
        `wheel${i}`,
        { diameter: 1.2, height: 0.4 },
        this.scene,
      );
      w.position = pos.clone();
      w.rotation.x = Math.PI / 2;
      w.material = wheelMat;
      w.parent = car;
    });

    const root = new BABYLON.TransformNode(options.name + "Root", this.scene);
    car.parent = root;
    root.position.y = 1;

    return root;
  }
}

window.CarManager = CarManager;
