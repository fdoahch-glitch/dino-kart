"""Genera la malla del kart del juego (GK_KART en assets/data/modelos.js) desde art/fuente/kart_hd.json.

Cada vértice lleva una clase de pintura (0 carrocería, 1 detalle, 2 blanco, 3 goma, 4 metal) en vez de textura:
así no hay rayas en los bordes de los parches, pesa menos y el garaje puede pintar cada clase.
Uso: python3 art/tools/kart_colores.py   (requiere numpy scipy pillow pyfqmr)"""
import os, json, base64
import numpy as np, pyfqmr
from PIL import Image
from scipy.spatial import cKDTree

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
dec = lambda b, t: np.frombuffer(base64.b64decode(b), dtype=t)
enc = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
TRIS = {'body': 30000}; TRIS_RUEDA = 3600
SOLDAR = .004  # el kart mide ~1: cierra las rendijas sin deformar

def clases(rgb):
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    mx, mn = rgb.max(1), rgb.min(1); d = mx - mn; sat = d / mx.clip(1e-6)
    dd = d.clip(1e-6)
    h = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
    c = np.full(len(rgb), 4)
    c[mx < .36] = 3
    c[(mx > .74) & (sat < .2)] = 2
    c[(sat > .35) & (mx > .36) & (h > 170) & (h < 260)] = 0
    c[(sat > .45) & (mx > .45) & (h > 25) & (h < 70)] = 1
    return c

def voto(caras, n_vert, clase, vueltas):
    """Suaviza los bordes: cada cara toma la clase más común entre las que la rodean."""
    for _ in range(vueltas):
        v = np.zeros((n_vert, 5))
        for i in range(3): np.add.at(v, (caras[:, i], clase), 1)
        v /= v.sum(1, keepdims=True).clip(1)
        s = v[caras].sum(1); s[np.arange(len(caras)), clase] += .35
        clase = s.argmax(1)
    return clase

def main():
    tex = np.asarray(Image.open(os.path.join(ROOT, 'art', 'fuente', 'kart_tex.jpg')).convert('RGB'), np.float32) / 255
    H, W = tex.shape[:2]
    kart = json.load(open(os.path.join(ROOT, 'art', 'fuente', 'kart_hd.json')))
    partes = []
    for p in kart['parts']:
        P = np.array(p['lo']) + dec(p['pos'], '<u2').reshape(-1, 3) * np.array(p['sc'])
        U = dec(p['uv'], '<u2').reshape(-1, 2) / 65535
        F = dec(p['idx'], '<u4' if p.get('i32') else '<u2').reshape(-1, 3).astype(np.int64)
        # color de cada cara: mediana de cuatro muestras
        uv = U[F]; m = np.concatenate([uv.mean(1, keepdims=True), uv.mean(1, keepdims=True) * .5 + uv * .5], 1)
        col = np.median(tex[np.clip((m[..., 1] * H).astype(int), 0, H - 1), np.clip((m[..., 0] * W).astype(int), 0, W - 1)], 1)
        # soldar vértices cercanos
        _, primero, inv = np.unique(np.round(P / SOLDAR).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        V = P[primero]; G = inv.reshape(-1)[F]
        vivas = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 2] != G[:, 0]); G = G[vivas]
        clase = voto(G, len(V), clases(col[vivas]), 6)
        s = pyfqmr.Simplify(); s.setMesh(V, G)
        s.simplify_mesh(target_count=TRIS.get(p['n'], TRIS_RUEDA), aggressiveness=6, preserve_border=False, verbose=False)
        V2, F2, _ = s.getMesh(); V2 = np.asarray(V2); F2 = np.asarray(F2)
        _, cerca = cKDTree(V[G].mean(1)).query(V2[F2].mean(1))
        c2 = voto(F2, len(V2), clase[cerca], 2)
        # normales suaves, orientadas como las del original
        nf = np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]])
        N = np.zeros_like(V2)
        for i in range(3): np.add.at(N, F2[:, i], nf)
        N /= np.linalg.norm(N, axis=1, keepdims=True).clip(1e-12)
        No = dec(p['nor'], 'i1').reshape(-1, 3) / 127
        _, j = cKDTree(P).query(V2)
        if (N * No[j]).sum(1).mean() < 0: N = -N
        # un vértice por (posición, clase): bordes de color nítidos
        llave, inv2 = np.unique(F2.reshape(-1) * 8 + np.repeat(c2, 3), return_inverse=True)
        vi = llave // 8; Fn = inv2.reshape(-1, 3); Pn = V2[vi]
        lo = Pn.min(0); sc = (Pn.max(0) - lo) / 65535; sc[sc == 0] = 1
        i32 = len(Pn) > 65535
        out = {k: p[k] for k in ('n', 'c') if k in p}
        out.update(lo=lo.tolist(), sc=sc.tolist(), pos=enc(((Pn - lo) / sc).round().astype('<u2')), nor=enc((N[vi] * 127).round().astype('i1')),
                   cls=enc((llave % 8).astype('u1')), idx=enc(Fn.astype('<u4' if i32 else '<u2')), i32=int(i32), nv=len(Pn), nt=len(Fn))
        print(p['n'], len(F), '->', len(Fn), 'triángulos,', len(Pn), 'vértices; clases', np.bincount(llave % 8, minlength=5))
        partes.append(out)
    ruta = os.path.join(ROOT, 'assets', 'data', 'modelos.js')
    js = open(ruta, encoding='utf-8').read()
    j = js.index('const GK_KART='); k = js.index('\n', j)
    js = js[:j] + 'const GK_KART=' + json.dumps({'parts': partes}, separators=(',', ':')) + ';' + js[k:]
    open(ruta, 'w', encoding='utf-8').write(js)

main()
