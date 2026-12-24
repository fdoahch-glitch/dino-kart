"""Genera la malla del kart del juego (GK_KART en assets/data/modelos.js) desde art/fuente/kart_hd.json.

Cada vértice lleva una clase de pintura (0 carrocería, 1 detalle, 2 blanco, 3 goma, 4 metal) en vez de textura:
La malla original trae rendijas, así que se reconstruye como un volumen cerrado.
Así no hay rayas ni agujeros, pesa menos y el garaje puede pintar cada clase.
Uso: python3 art/tools/kart_colores.py   (requiere numpy scipy scikit-image pillow pyfqmr)"""
import os, json, base64
import numpy as np, pyfqmr
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage
from skimage import measure

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
dec = lambda b, t: np.frombuffer(base64.b64decode(b), dtype=t)
enc = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
TRIS = {'body': 30000}; TRIS_RUEDA = 3600
VOXEL = .005  # el kart mide ~1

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

def voto(caras, n_vert, votos, vueltas):
    """Difunde los votos de cada clase entre caras vecinas y los deja por vértice: bordes de color parejos."""
    p = votos / votos.sum(1, keepdims=True).clip(1)
    for _ in range(vueltas):
        v = np.zeros((n_vert, 5)); n = np.zeros((n_vert, 1))
        for i in range(3): np.add.at(v, caras[:, i], p); np.add.at(n, caras[:, i], 1)
        v /= n.clip(1)
        p = v[caras].mean(1)
    return v

def cortar(V, F, p):
    """Parte los triángulos justo donde cambia la clase (p = puntaje por vértice), así el borde es una línea limpia."""
    V = list(V); p = list(p); etq = [int(x.argmax()) for x in p]; medios = {}; caras = []; clase = []
    def medio(i, j):
        k = (min(i, j), max(i, j))
        if k not in medios:
            x, y = k; a, b = etq[x], etq[y]
            d0 = p[x][a] - p[x][b]; d1 = p[y][a] - p[y][b]
            t = min(.98, max(.02, d0 / (d0 - d1) if d0 != d1 else .5))
            medios[k] = len(V); V.append(V[x] + (V[y] - V[x]) * t); p.append(p[x] + (p[y] - p[x]) * t)
        return medios[k]
    def cara(t, c): caras.append(t); clase.append(c)
    for f in F:
        f = [int(x) for x in f]; l = [etq[x] for x in f]
        if l[0] == l[1] == l[2]:
            cara(f, l[0]); continue
        if len(set(l)) == 2:
            r = next(r for r in range(3) if l[r] != l[(r + 1) % 3] and l[r] != l[(r + 2) % 3])
            a, b, c = f[r], f[(r + 1) % 3], f[(r + 2) % 3]
            m1, m2 = medio(a, b), medio(a, c)
            cara((a, m1, m2), etq[a]); cara((m1, b, c), etq[b]); cara((m1, c, m2), etq[b])
            continue
        o = len(V); V.append((V[f[0]] + V[f[1]] + V[f[2]]) / 3); p.append((p[f[0]] + p[f[1]] + p[f[2]]) / 3)
        for r in range(3):
            a, b, c = f[r], f[(r + 1) % 3], f[(r + 2) % 3]
            cara((a, medio(a, b), o), etq[a]); cara((a, o, medio(c, a)), etq[a])
    return np.array(V), np.array(caras, np.int64), np.array(clase)

def volumen(P, F):
    """Malla cerrada: se marcan los vóxeles que toca la superficie, se cierran huecos y se extrae la piel."""
    T = P[F]; n = 12
    bar = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)], np.float64) / n
    pts = np.einsum('kc,fcx->fkx', bar, T).reshape(-1, 3)
    lo = pts.min(0) - VOXEL * 4
    ijk = ((pts - lo) / VOXEL).round().astype(int)
    occ = np.zeros(ijk.max(0) + 5, bool); occ[tuple(ijk.T)] = True
    occ = ndimage.binary_dilation(occ)
    occ = ndimage.binary_closing(occ, iterations=2)
    occ = ndimage.binary_fill_holes(occ)
    campo = ndimage.gaussian_filter(occ.astype(np.float32), 1.0)
    V, G, _, _ = measure.marching_cubes(campo, .62)
    return lo + V * VOXEL, G[:, ::-1].astype(np.int64)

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
        V, G = volumen(P, F)
        s = pyfqmr.Simplify(); s.setMesh(V, G)
        s.simplify_mesh(target_count=TRIS.get(p['n'], TRIS_RUEDA), aggressiveness=5, preserve_border=False, verbose=False)
        V2, F2, _ = s.getMesh(); V2 = np.asarray(V2); F2 = np.asarray(F2)
        # la clase de cada cara nueva se vota entre las caras originales cercanas
        _, cerca = cKDTree(P[F].mean(1)).query(V2[F2].mean(1), k=24)
        cl = clases(col)[cerca]
        votos = np.stack([(cl == i).sum(1) for i in range(5)], 1)
        if p['n'].startswith('w'):  # ruedas por anillos: eje metálico, llanta de color y goma
            centro = (V2.max(0) + V2.min(0)) / 2
            rel = np.linalg.norm((V2 - centro)[:, 1:], axis=1); rel /= rel.max()
            puntos = np.zeros((len(V2), 5)) - 9
            puntos[:, 1] = 0; puntos[:, 3] = rel - .6; puntos[:, 4] = .17 - rel
        else:
            puntos = voto(F2, len(V2), votos.astype(float), 10)
        V2, F2, c2 = cortar(V2, F2, puntos)
        # normales suaves, orientadas como las del original
        nf = np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]])
        N = np.zeros_like(V2)
        for i in range(3): np.add.at(N, F2[:, i], nf)
        N /= np.linalg.norm(N, axis=1, keepdims=True).clip(1e-12)
        N[np.linalg.norm(N, axis=1) < .5] = (0, 1, 0)  # una normal nula da píxeles NaN (manchas negras con el brillo)
        No = dec(p['nor'], 'i1').reshape(-1, 3) / 127
        _, j = cKDTree(P).query(V2)
        if (N * No[j]).sum(1).mean() < 0: N = -N; F2 = F2[:, ::-1]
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
