// Free textures for Boom Karts clone
// These are placeholder URLs for CC0/free textures
// In a real project, you would download actual PNG texture files

export const TEXTURES = {
  // Kart body textures
  kartBody: [
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/orange.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/blue.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/green.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/yellow.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/red.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/purple.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/cyan.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/body/pink.png",
  ],

  // Wheel textures
  wheels: [
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/wheels/alloy.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/wheels/off-road.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/wheels/racing.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/wheels/monster.png",
  ],

  // Spoiler textures
  spoilers: [
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/spoilers/small.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/spoilers/large.png",
    "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/spoilers/racing.png",
  ],

  // Power-up textures
  powerUps: {
    boost:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/power-ups/boost.png",
    nitro:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/power-ups/nitro.png",
    shield:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/power-ups/shield.png",
    repair:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/power-ups/repair.png",
    slow: "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/power-ups/slow.png",
  },

  // Track textures
  track: {
    asphalt:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/track/asphalt.png",
    grass:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/track/grass.png",
    finishLine:
      "https://cdn.jsdelivr.net/gh/ghosindia38/Boom-Karts-Assets@main/track/finish-line.png",
  },
};

// Default colors if textures fail to load (Boom Karts original colors)
export const DEFAULT_COLORS = {
  orange: new BABYLON.Color3(1, 0.5, 0),
  blue: new BABYLON.Color3(0, 0.5, 1),
  green: new BABYLON.Color3(0, 1, 0.2),
  yellow: new BABYLON.Color3(1, 1, 0),
  red: new BABYLON.Color3(1, 0, 0),
  purple: new BABYLON.Color3(0.8, 0, 0.8),
  cyan: new BABYLON.Color3(0, 1, 1),
  pink: new BABYLON.Color3(1, 0.7, 0.8),
};
