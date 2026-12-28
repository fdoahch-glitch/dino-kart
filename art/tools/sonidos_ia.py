#!/usr/bin/env python3
"""Genera los efectos con MOSS-SoundEffect v2 (Apache 2.0) en CPU (~15 GB de RAM, ~8 min por sonido).
Uso: python3 art/tools/sonidos_ia.py REPO_MOSS_TTS CARPETA_MODELO SALIDA
Antes: en diffsynth/pipelines/wan_audio.py del repo, recortar `latents` a unos 5 s justo antes del VAE (si no, falta RAM).
El latente debe quedar de 30 s al generar: acortarlo da ruido. Después: mono, pico -4 dB y sin silencios."""
import json, sys, torch, soundfile as sf
torch.jit.script = lambda f, *a, **k: f  # torch nuevo ya no trae jit.script
sys.path.insert(0, sys.argv[1])
from moss_soundeffect_v2.pipeline_moss_soundeffect import MossSoundEffectPipeline

# (nombre, segundos, descripción, semilla)
JOBS = [
 [
  "moneda",
  2,
  "A single cartoon video game coin pickup: one bright, clean, short bell-like 'bling'. No music, no voices.",
  1
 ],
 [
  "motor",
  4,
  "A small cartoon go-kart engine running at a constant steady speed, soft rounded putter, seamless, no music, no voices.",
  1
 ],
 [
  "lanzar",
  2,
  "A single fast cartoon whoosh of an object being thrown, short and clean, video game effect. No voices.",
  1
 ],
 [
  "impacto",
  2,
  "A single cartoon impact: a soft punchy bonk with a short wobble, video game hit. No voices.",
  1
 ],
 [
  "huevo",
  2,
  "A single egg cracking and splatting with a wet cartoon splat. No voices.",
  1
 ],
 [
  "coletazo",
  2,
  "A single big heavy tail swing whoosh ending in a soft thud, cartoon video game attack. No voices.",
  1
 ]
]

pipe = MossSoundEffectPipeline.from_pretrained(sys.argv[2], torch_dtype=torch.bfloat16, device='cpu')
for nombre, seg, texto, semilla in JOBS:
    a = pipe(texto, seconds=seg, num_inference_steps=40, seed=semilla)
    sf.write(f'{sys.argv[3]}/{nombre}.wav', a[0].float().cpu().numpy().T, 48000)
