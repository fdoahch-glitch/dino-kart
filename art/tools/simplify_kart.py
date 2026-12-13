"""Simplifica offline la malla del kart (GK_KART en index.html) conservando UV y normales.
Uso: python3 art/tools/simplify_kart.py assets/data/modelos.js [triangulos_cuerpo] [triangulos_rueda]
Requiere: pip install pyfqmr trimesh scipy numpy rtree"""
import sys, re, json, base64
import numpy as np, trimesh, pyfqmr
src = sys.argv[1]; tb = int(sys.argv[2]) if len(sys.argv) > 2 else 30000; tw = int(sys.argv[3]) if len(sys.argv) > 3 else 3600
s = open(src, encoding='utf-8').read()
j = s.index('const GK_KART='); k = s.index('\n', j); line = s[j:k]
kart = json.loads(line[len('const GK_KART='):].rstrip(';'))
dec = lambda b, t: np.frombuffer(base64.b64decode(b), dtype=t)
enc = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def simp(p, target):
    pos = dec(p['pos'], '<u2').reshape(-1, 3).astype(np.float64)
    P = np.array(p['lo']) + pos * np.array(p['sc'])
    N = dec(p['nor'], 'i1').reshape(-1, 3).astype(np.float64) / 127
    U = dec(p['uv'], '<u2').reshape(-1, 2).astype(np.float64) / 65535
    F = dec(p['idx'], '<u4' if p.get('i32') else '<u2').reshape(-1, 3).astype(np.int64)
    if len(F) <= target: return p
    m = pyfqmr.Simplify(); m.setMesh(P, F)
    m.simplify_mesh(target_count=target, aggressiveness=6, preserve_border=True, verbose=False)
    V2, F2, _ = m.getMesh()
    orig = trimesh.Trimesh(P, F, process=False)
    # una muestra por esquina, acercada al centro de su cara (queda dentro de la isla UV correcta)
    cen = V2[F2].mean(1, keepdims=True)
    pts = (V2[F2] * .85 + cen * .15).reshape(-1, 3)
    cp, _, tid = trimesh.proximity.closest_point(orig, pts)
    tri = P[F[tid]]; a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    v0, v1, v2 = b - a, c - a, cp - a
    d00, d01, d11 = (v0*v0).sum(1), (v0*v1).sum(1), (v1*v1).sum(1); d20, d21 = (v2*v0).sum(1), (v2*v1).sum(1)
    den = d00*d11 - d01*d01; den[den == 0] = 1
    w1 = (d11*d20 - d01*d21)/den; w2 = (d00*d21 - d01*d20)/den; w0 = 1 - w1 - w2
    W = np.stack([w0, w1, w2], 1).clip(0, 1); W /= W.sum(1, keepdims=True)
    uv = (U[F[tid]] * W[:, :, None]).sum(1); nr = (N[F[tid]] * W[:, :, None]).sum(1)
    nr /= np.linalg.norm(nr, axis=1, keepdims=True).clip(1e-9)
    vi = F2.reshape(-1)
    key = np.concatenate([vi[:, None], np.round(uv * 160)], 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1); nv = len(first); cnt = np.bincount(inv, minlength=nv)[:, None]
    Pn = V2[vi[first]]
    Un = np.zeros((nv, 2)); np.add.at(Un, inv, uv); Un /= cnt
    Nn = np.zeros((nv, 3)); np.add.at(Nn, inv, nr); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True).clip(1e-9)
    Fn = inv.reshape(-1, 3)
    lo = Pn.min(0); sc = (Pn.max(0) - lo) / 65535; sc[sc == 0] = 1
    q = ((Pn - lo) / sc).round().astype('<u2')
    i32 = nv > 65535
    out = dict(p); out.update(lo=lo.tolist(), sc=sc.tolist(), pos=enc(q), nor=enc((Nn*127).round().astype('i1')),
        uv=enc((Un*65535).round().astype('<u2')), idx=enc(Fn.astype('<u4' if i32 else '<u2')), i32=1 if i32 else 0, nv=nv, nt=len(Fn))
    print(p['n'], len(F), '->', len(Fn), 'tris', p['nv'], '->', nv, 'verts'); return out
kart['parts'] = [simp(p, tb if p['n'] == 4 else tw) for p in kart['parts']]
s = s[:j] + 'const GK_KART=' + json.dumps(kart, separators=(',', ':')) + ';' + s[k:]
open(src, 'w', encoding='utf-8').write(s)
