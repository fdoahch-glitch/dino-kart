"""Genera la música de Dino Kart con ACE-Step 1.5 (licencia MIT) en CPU.
Concepto: una carrera de karts veloz que trae el pasado al presente: selva,
tambores tribales, flautas de hueso y marimbas mezclados con bajo y ritmo moderno.
Salida: assets/audio/raw/*.wav (el workflow los convierte a mp3)."""
import os, sys, traceback
from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music

ROOT = os.environ.get("ACE_ROOT", os.getcwd())
OUT = os.path.join(os.environ.get("GITHUB_WORKSPACE", "."), "assets/audio/raw")
os.makedirs(OUT, exist_ok=True)

BASE = ("instrumental, no vocals, family friendly kids video game music, "
        "prehistoric jungle meets modern racing, ancient and present together, ")
PISTAS = {
    "menu": dict(
        caption=BASE + "playful warm adventure theme, wooden marimba, bamboo flute, soft tribal hand drums, "
        "log drum, rainforest birds and insects, gentle groove, catchy memorable melody, loopable",
        bpm=100, duration=45),
    "carrera": dict(
        caption=BASE + "high energy fast kart race, driving djembe and taiko drums, bone flutes, "
        "punchy synth bass, energetic tribal percussion with modern electronic beat, speed, excitement, "
        "catchy hook, loopable",
        bpm=150, duration=60),
    "final": dict(
        caption=BASE + "short triumphant victory fanfare, celebratory tribal drums, brass horns, "
        "bone flute melody, joyful finish line celebration, ends with a big final hit",
        bpm=120, duration=12),
}
SOLO = [a for a in sys.argv[1:] if a in PISTAS] or list(PISTAS)

dit = AceStepHandler()
llm = LLMHandler()
dit.initialize_service(project_root=ROOT, config_path="acestep-v15-turbo", device="cpu")
fallos = 0
for nombre in SOLO:
    p = PISTAS[nombre]
    print(f"== {nombre} ({p['duration']} s)", flush=True)
    try:
        params = GenerationParams(caption=p["caption"], lyrics="[Instrumental]", instrumental=True,
                                  duration=p["duration"], bpm=p["bpm"], inference_steps=8,
                                  shift=3.0, seed=2026, thinking=False)
        cfg = GenerationConfig(batch_size=1, use_random_seed=False, audio_format="wav")
        r = generate_music(dit, llm, params, cfg, save_dir=os.path.join(OUT, nombre))
        if not r.success:
            raise RuntimeError(r.error)
        os.replace(r.audios[0]["path"], os.path.join(OUT, nombre + ".wav"))
        print("listo", nombre, flush=True)
    except Exception:
        fallos += 1
        traceback.print_exc()
sys.exit(1 if fallos == len(SOLO) else 0)
