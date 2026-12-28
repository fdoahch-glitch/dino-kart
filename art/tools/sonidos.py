#!/usr/bin/env python3
"""Recorta los efectos de assets/audio/sfx desde los paquetes CC0 de OpenGameArt.
Uso: python3 art/tools/sonidos.py CARPETA   (CARPETA con los paquetes ya descomprimidos, una subcarpeta por paquete). Necesita ffmpeg."""
import pathlib, re, subprocess, sys

# nombre: (archivo, inicio s, duración s o None, tono)
R = {
 'golpe1': ('hits/hits/hit19.mp3.flac', 0, None, 1), 'golpe2': ('hits/hits/hit21.mp3.flac', 0, None, 1), 'golpe3': ('hits/hits/hit35.mp3.flac', 0, None, 1),
 'choque1': ('hits/hits/hit01.mp3.flac', 0, None, 1), 'choque2': ('hits/hits/hit07.mp3.flac', 0, None, 1), 'choque3': ('hits/hits/hit09.mp3.flac', 0, None, 1),
 'muro1': ('sfx_100_v2/sfx100v2_wood_hit_01.ogg', 0, None, 1), 'muro2': ('sfx_100_v2/sfx100v2_wood_hit_02.ogg', 0, None, 1),
 'suelo': ('100-CC0-SFX_0/slam_03.ogg', 0, None, 1), 'salto': ('100-CC0-SFX_0/spring_04.ogg', 0, None, 1),
 'silbido1': ('swishes/swishes/swish-3.wav', 0, None, 1), 'silbido2': ('swishes/swishes/swish-7.wav', 0, None, 1), 'silbido3': ('swishes/swishes/swish-2.wav', 0, None, 1),
 'huevo1': ('water-splash-slime-sfx/splash_04.ogg', 0, None, 1), 'huevo2': ('water-splash-slime-sfx/slime_03.ogg', 0, None, 1),
 'ay1': ('80-CC0-creature-SFX_0/hurt_03.ogg', 0, None, 1), 'ay2': ('80-CC0-creature-SFX_0/hurt_04.ogg', 0, None, 1), 'ay3': ('80-CC0-creature-SFX_0/cute_04.ogg', 0, None, 1),
 'alegre1': ('80-CC0-creature-SFX_0/cute_01.ogg', 0, None, 1), 'alegre2': ('80-CC0-creature-SFX_0/cute_05.ogg', 0, None, 1), 'alegre3': ('80-CC0-creature-SFX_0/cute_09.ogg', 0, None, 1),
 'rugido1': ('80-CC0-creature-SFX_0/roar_02.ogg', 0, None, 1), 'rugido2': ('80-CC0-creature-SFX_0/monster_04.ogg', 0, None, 1), 'rugido3': ('80-CC0-creature-SFX_0/monster_06.ogg', 0, None, 1),
 'escudo': ('sfx_100_v2/sfx100v2_glass_02.ogg', 0, None, 1), 'moneda': ('RPGsounds_Kenney/OGG/handleCoins.ogg', 0, .5, 1),
 'guata1': ('gastricdistress_bylfa_0.wav', 16.95, .7, 1), 'guata2': ('gastricdistress_bylfa_0.wav', 10.35, .55, 1),
 'risa1': ('ogalaughter_2.ogg', 2.75, 1.45, 1.2), 'risa2': ('ogalaughter_2.ogg', 9.9, 1.15, 1.2),
 'aplauso': ('applause-clapping-church-crowd-immersive.wav', 0, 5, 1),
}

def main(base):
    base, out = pathlib.Path(base), pathlib.Path(__file__).resolve().parents[2] / 'assets/audio/sfx'
    out.mkdir(parents=True, exist_ok=True)
    for n, (f, ss, t, tono) in R.items():
        corte = ['-ss', str(ss)] + (['-t', str(t)] if t else [])
        # sin silencio al principio ni al final, para que suene justo en el momento
        quita = 'silenceremove=start_periods=1:start_threshold=-40dB'
        fl = f'aformat=channel_layouts=mono,aresample=44100,asetrate={int(44100*tono)},aresample=44100,{quita},areverse,{quita},areverse'
        wav = subprocess.run(['ffmpeg', '-v', 'error', *corte, '-i', str(base / f), '-af', fl, '-f', 'wav', '-'], check=True, capture_output=True).stdout
        det = subprocess.run(['ffmpeg', '-i', '-', '-af', 'volumedetect', '-f', 'null', '-'], input=wav, capture_output=True).stderr.decode()
        gan = -3 - float(re.search(r'max_volume: (-?[\d.]+)', det).group(1))  # todos con el mismo pico
        dur = len(wav) / 88200
        fin = .9 if n == 'aplauso' else .03
        af = f'volume={gan:.2f}dB,afade=t=out:st={max(0, dur - fin):.3f}:d={fin}'
        if n == 'aplauso':
            af += ',afade=t=in:d=0.15'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '-', '-af', af, '-b:a', '64k', str(out / f'{n}.mp3')], input=wav, check=True)

if __name__ == '__main__':
    main(sys.argv[1])
