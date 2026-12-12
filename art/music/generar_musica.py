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
ANDES = "ancient and modern together, "
def carrera(sabor, bpm, semilla):
    return dict(caption=BASE + "fast energetic kart race theme, " + sabor + ", driving tribal drums, punchy bass, "
                "catchy hook, exciting, loopable", bpm=bpm, duration=60, seed=semilla)
PISTAS = {
    "menu": dict(
        caption=BASE + "playful warm adventure theme, wooden marimba, bamboo flute, soft tribal hand drums, "
        "log drum, rainforest birds and insects, gentle groove, catchy memorable melody, loopable",
        bpm=100, duration=45),
    "final": dict(
        caption=BASE + "short triumphant victory fanfare, celebratory tribal drums, brass horns, "
        "bone flute melody, joyful finish line celebration, ends with a big final hit",
        bpm=120, duration=12),
    # una canción por mundo
    "carrera_atacama": carrera("dry desert wind, Andean quena and pan flute, charango plucks, red dunes and salt flats", 148, 11),
    "carrera_aysen": carrera("misty southern forest, mysterious flute, deep frame drums, ferns and mountain fog, birds", 140, 12),
    "carrera_volcan": carrera("erupting volcano, heavy rumbling drums, deep bass, brass stabs, lava and ash, intense", 156, 13),
    "carrera_toqui": carrera("lush cretaceous valley, bouncy marimba, ocarina, cheerful ferns and cycads, bright", 144, 14),
    "carrera_hornitos": carrera("breezy coastal wetlands, water drops, marimba, reed flute, laid back groove, flamingos", 136, 15),
    "carrera_magallanes": carrera("cold open steppe, epic taiko drums, wind, heroic horns, snowy peaks, vast", 152, 16),
    # interfaz
    "seleccion": dict(
        caption=BASE + "calm playful choosing screen music, soft marimba, light shaker, gentle flute, "
        "curious and friendly, relaxed groove, loopable",
        bpm=90, duration=40),
    "derrota": dict(
        caption=BASE + "short gentle try again jingle, soft marimba and flute, hopeful and kind, not sad",
        bpm=90, duration=10),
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
                                  shift=3.0, seed=p.get('seed',2026), thinking=False)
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
