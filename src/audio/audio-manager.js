// Audio Manager - Sistema de audio con música loop y efectos mejorados
class AudioManager {
  constructor() {
    this.context = null;
    this.isInitialized = false;
    this.musicPlaying = false;
    this.sounds = {};
    this.musicTrack = null;
  }

  // Inicializar el contexto de audio
  init() {
    if (this.isInitialized) return;

    try {
      this.context = new (window.AudioContext || window.webkitAudioContext)();
      this.isInitialized = true;
      console.log("🔊 AudioContext inicializado");
    } catch (e) {
      console.error("❌ Error initializing AudioContext:", e);
    }
  }

  // Reproducir música de fondo en loop
  playMusic() {
    if (!this.context) this.init();

    if (this.musicPlaying) return;

    try {
      // Crear oscilador para música simple
      this.musicTrack = this.context.createOscillator();
      const gainNode = this.context.createGain();

      // Conectar oscilador -> ganificador -> destino
      this.musicTrack.connect(gainNode);
      gainNode.connect(this.context.destination);

      // Configurar oscilador para tono suave
      this.musicTrack.frequency.value = 220; // La3
      this.musicTrack.type = "sine";

      // Configurar ganificador para volumen
      gainNode.gain.value = 0.1; // Volumen bajo

      // Empezar música
      this.musicTrack.start();
      this.musicPlaying = true;

      console.log("🎵 Música de fondo iniciada");
    } catch (e) {
      console.error("❌ Error playing music:", e);
    }
  }

  // Detener música de fondo
  stopMusic() {
    if (this.musicTrack && this.musicPlaying) {
      this.musicTrack.stop();
      this.musicPlaying = false;
      console.log("🔇 Música detenida");
    }
  }

  // Reproducir efecto de sonido
  playSound(name, options = {}) {
    if (!this.context) this.init();

    try {
      // Crear oscilador para efecto de sonido
      const oscillator = this.context.createOscillator();
      const gainNode = this.context.createGain();

      // Conectar oscilador -> ganificador -> destino
      oscillator.connect(gainNode);
      gainNode.connect(this.context.destination);

      // Configurar según el tipo de sonido
      switch (name) {
        case "boost":
          oscillator.frequency.value = 440;
          oscillator.type = "sine";
          gainNode.gain.value = 0.3;
          gainNode.gain.exponentialRampToValueAtTime(
            0.3,
            this.context.currentTime + 0.1,
          );
          gainNode.gain.exponentialRampToValueAtTime(
            0.01,
            this.context.currentTime + 0.5,
          );
          break;

        case "nitro":
          oscillator.frequency.value = 880;
          oscillator.type = "sawtooth";
          gainNode.gain.value = 0.4;
          gainNode.gain.exponentialRampToValueAtTime(
            0.4,
            this.context.currentTime + 0.1,
          );
          gainNode.gain.exponentialRampToValueAtTime(
            0.01,
            this.context.currentTime + 0.3,
          );
          break;

        case "crash":
          oscillator.frequency.value = 200;
          oscillator.type = "triangle";
          gainNode.gain.value = 0.5;
          gainNode.gain.exponentialRampToValueAtTime(
            0.5,
            this.context.currentTime + 0.05,
          );
          gainNode.gain.exponentialRampToValueAtTime(
            0.01,
            this.context.currentTime + 0.2,
          );
          break;

        case "engine":
          oscillator.frequency.value = 110;
          oscillator.type = "sine";
          gainNode.gain.value = 0.2;
          gainNode.gain.setTargetAtTime(
            0.2,
            this.context.currentTime + 0.1,
            0.01,
          );
          break;

        default:
          oscillator.frequency.value = 220;
          oscillator.type = "sine";
          gainNode.gain.value = 0.1;
      }

      // Empezar sonido
      oscillator.start();

      // Programar fade out
      setTimeout(() => {
        oscillator.stop();
      }, options.duration || 500);

      console.log(`🔊 Sonido ${name} reproducido`);
    } catch (e) {
      console.error(`❌ Error playing sound ${name}:`, e);
    }
  }

  // Sonido de motor
  playEngineSound(intensity = 1) {
    if (!this.context) this.init();

    try {
      const oscillator = this.context.createOscillator();
      const gainNode = this.context.createGain();

      oscillator.connect(gainNode);
      gainNode.connect(this.context.destination);

      // Frecuencia basada en velocidad (más rápida = tono más alto)
      const baseFreq = 80 + Math.random() * 40;
      oscillator.frequency.value = baseFreq * intensity;
      oscillator.type = "sine";
      gainNode.gain.value = 0.1 * intensity;

      oscillator.start();

      // Dejar sonar mientras haya intensidad
      setTimeout(() => {
        oscillator.stop();
      }, 100);
    } catch (e) {
      console.error("❌ Error playing engine sound:", e);
    }
  }
}

// Exportar para uso global
window.AudioManager = AudioManager;
window.audioManager = new AudioManager();
