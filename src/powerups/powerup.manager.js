// Power-up Manager - Gestiona cajas de items y efectos
class PowerUpManager {
  constructor(scene) {
    this.scene = scene;
    this.activePowerUps = [];
  }

  spawnBox(position) {
    const box = BABYLON.MeshBuilder.CreateBox("powerUpBox", { size: 1.5 }, this.scene);
    box.position = position.clone();
    const mat = new BABYLON.StandardMaterial("powerUpMat", this.scene);
    mat.diffuseColor = new BABYLON.Color3(1, 0.84, 0);
    mat.emissiveColor = new BABYLON.Color3(0.3, 0.25, 0);
    box.material = mat;
    this.activePowerUps.push(box);
    return box;
  }

  applyPowerUp(car, type) {
    switch (type) {
      case "boost":
        car.boost = Math.min(100, (car.boost || 0) + 50);
        break;
      case "nitro":
        car.speed = (car.speed || 0) * 1.5;
        break;
      case "shield":
        car.shielded = true;
        setTimeout(() => (car.shielded = false), 5000);
        break;
      case "slow":
        car.speed = (car.speed || 0) * 0.5;
        break;
      default:
        break;
    }
  }
}

window.PowerUpManager = PowerUpManager;
