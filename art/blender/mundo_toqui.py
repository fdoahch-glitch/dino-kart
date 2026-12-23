"""Mundo 3D completo: Valle del Toqui. Pista en 8 con puente, tunel, costillas gigantes, acantilados con pasto,
arboles, helechos, huevos gigantes, cercas y montanas. Salida: GLB + JSON de la linea central + vistas previas.
Todo se modela aqui (Blender en GitHub); el juego solo carga el GLB y recorre la pista con el JSON."""
import sys, os, math, json, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import _tex as TX
import numpy as np
from mathutils import Matrix, Vector, Euler

ID = 'toqui'
EXT_INSERT_AFTER = 427  # el tramo nuevo sustituye el enlace original entre estos dos puntos
HALF = 9.6          # semiancho de la calzada (con solera)
DS = 2.5            # separacion entre muestras de la linea central
ROAD_DECK_DEPTH = .8  # tablero cerrado: evita que el terreno atraviese la cara inferior
rs = np.random.RandomState(7); random.seed(7)

# ------------------------------------------------------------------ linea central (trazado en 8 con puente)
def centerline(n=6000):
    t = np.linspace(0, 2*np.pi, n, endpoint=False); A, B = 250, 220
    x = A*np.sin(t) + 12*np.sin(3*t + .6)
    y = B*np.sin(t)*np.cos(t) + 14*np.sin(2*t + 1.1)*np.sin(t)**2
    z = 13 + 10*np.sin(t/2) + 3*np.sin(2*t + .5) + 2*np.sin(4*t + 1.2)
    return np.c_[x, y, z]
def resample(P, ds):
    Q = np.vstack([P, P[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(Q[:, :2], axis=0).T))]
    L = d[-1]; m = int(round(L/ds)); s = np.linspace(0, L, m, endpoint=False)
    return np.c_[[np.interp(s, d, Q[:, k]) for k in range(3)]].T
S = resample(centerline(), DS); N = len(S)
COLLIDERS = []  # proxies 2D ligeros para colisiones del kart en Babylon (X/Y Blender -> X/Z Babylon)
def tang(S):
    T = np.roll(S[:, :2], -1, 0) - np.roll(S[:, :2], 1, 0); return T/np.linalg.norm(T, axis=1)[:, None]
T = tang(S)
# cruce: par de muestras lejanas en indice y casi iguales en planta
Dm = np.hypot(S[:, None, 0] - S[None, :, 0], S[:, None, 1] - S[None, :, 1]); ix = np.abs(np.arange(N)[:, None] - np.arange(N)[None, :]); ix = np.minimum(ix, N - ix); Dm[ix < 80] = 1e9
ci, cj = np.unravel_index(Dm.argmin(), Dm.shape); CX = (S[ci, :2] + S[cj, :2])/2; ZLOW = min(S[ci, 2], S[cj, 2]); ZHIGH = max(S[ci, 2], S[cj, 2])
CROSSING_CLEARANCE = float(ZHIGH - ZLOW - ROAD_DECK_DEPTH)
if CROSSING_CLEARANCE < 6.0:
    raise RuntimeError('Cruce Toqui sin despeje vertical suficiente bajo el tablero: %.2fm' % CROSSING_CLEARANCE)
print('despeje vertical bajo puente', round(CROSSING_CLEARANCE, 2), 'm')
dist_cross = np.hypot(S[:, 0] - CX[0], S[:, 1] - CX[1])
low_pts = (dist_cross > 1e8)  # se rellena abajo
# muestras "de abajo" cerca del cruce
zmid = (ZLOW + ZHIGH)/2; low_pts = (dist_cross < 140) & (S[:, 2] < zmid)
# arrancar en un tramo recto lejos del cruce
curv = np.linalg.norm(np.gradient(T, axis=0), axis=1)/DS
win = np.convolve(curv, np.ones(41)/41, mode='same'); score = win + (dist_cross < 120)*1.0
s0 = int(np.argmin(score)); S = np.roll(S, -s0, 0); T = np.roll(T, -s0, 0); dist_cross = np.roll(dist_cross, -s0); low_pts = np.roll(low_pts, -s0); curv = np.roll(curv, -s0)
# la meta debe ir en direccion del recorrido; el juego recorre por indice creciente
def pick_window(frac, length, need_far=150):
    best = None
    for i0 in range(int(N*(frac - .15)), int(N*(frac + .15))):
        idx = (np.arange(i0, i0 + length)) % N
        if dist_cross[idx].min() < need_far: continue
        c = curv[idx].max()
        if best is None or c < best[0]: best = (c, i0)
    return best[1] if best else int(N*frac)
TUN = pick_window(.55, 36); RIB = pick_window(.24, 24, 120)
print('muestras', N, 'largo m', N*DS, 'cruce', CX, 'z', ZLOW, ZHIGH, 'tunel', TUN, 'costillas', RIB)

# ------------------------------------------------------------------ utilidades de malla
class Acc:
    def __init__(s): s.V = []; s.F = []; s.M = []; s.n = 0
    def add(s, v, f, mat_i, M=None):
        v = np.asarray(v, float)
        if M is not None: v = (np.c_[v, np.ones(len(v))] @ np.asarray(M).T)[:, :3]
        s.V.append(v); s.F += [tuple(i + s.n for i in q) for q in f]; s.M += [mat_i]*len(f); s.n += len(v)
    def build(s, name, mats, uv=None, uvf=None):
        me = bpy.data.meshes.new(name); V = np.vstack(s.V)
        me.from_pydata(V.tolist(), [], s.F); me.update()
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.M); me.polygons.foreach_set('use_smooth', [True]*len(s.F))
        lp = np.array([l.vertex_index for l in me.loops])
        if uv is not None:
            u = me.uv_layers.new(name='uv'); u.data.foreach_set('uv', uv[lp].ravel())
        elif uvf is not None:
            npoly = len(me.polygons); tot = np.zeros(npoly, int); me.polygons.foreach_get('loop_total', tot)
            fidx = np.repeat(np.arange(npoly), tot); nrm = np.zeros(npoly*3); me.polygons.foreach_get('normal', nrm); nrm = nrm.reshape(-1, 3)
            u = me.uv_layers.new(name='uv'); u.data.foreach_set('uv', uvf(V[lp], nrm[fidx], np.array(s.M)[fidx]).ravel())
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def g_sphere(seg=8, rings=5):
    v = [(0, 0, 1)]; f = []
    for r in range(1, rings):
        ph = math.pi*r/rings
        for k in range(seg): th = 2*math.pi*k/seg; v.append((math.sin(ph)*math.cos(th), math.sin(ph)*math.sin(th), math.cos(ph)))
    v.append((0, 0, -1))
    for k in range(seg): f.append((0, 1 + k, 1 + (k + 1) % seg))
    for r in range(rings - 2):
        for k in range(seg):
            a = 1 + r*seg + k; b = 1 + r*seg + (k + 1) % seg; f.append((a, a + seg, b + seg, b))
    last = len(v) - 1
    for k in range(seg): f.append((last, last - seg + (k + 1) % seg, last - seg + k))
    return v, f
def g_frustum(r0, r1, h, seg=8, cap0=True, cap1=True):
    v = []; f = []
    for k in range(seg): th = 2*math.pi*k/seg; v.append((r0*math.cos(th), r0*math.sin(th), 0))
    for k in range(seg): th = 2*math.pi*k/seg; v.append((r1*math.cos(th), r1*math.sin(th), h))
    for k in range(seg): f.append((k, (k + 1) % seg, seg + (k + 1) % seg, seg + k))
    if cap0: f.append(tuple(reversed(range(seg))))
    if cap1: f.append(tuple(range(seg, 2*seg)))
    return v, f
def g_box():
    v = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, f
SPH = g_sphere(18, 11); SPH_M = g_sphere(16, 9); SPH_L = g_sphere(12, 7); SPH_S = g_sphere(7, 4); SPH_T = g_sphere(6, 3); BOX = g_box()
def LRS(loc, rot=(0, 0, 0), sc=(1, 1, 1)): return np.array(Matrix.LocRotScale(Vector(loc), Euler(rot, 'XYZ'), Vector(sc)))
def between(acc, p, q, r0, r1, mi, seg=6):
    p = Vector(p); q = Vector(q); d = q - p; h = d.length
    if h < 1e-4: return
    R = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4(); M = Matrix.Translation(p) @ R
    v, f = g_frustum(r0, r1, h, seg); acc.add(v, f, mi, np.array(M))
def sstep(a, b, x): t = np.clip((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t)
_tb = rs.rand(256, 256)
def vnoise(x, y):
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); fx = x - xi; fy = y - yi; fx = fx*fx*(3 - 2*fx); fy = fy*fy*(3 - 2*fy)
    a = _tb[xi & 255, yi & 255]; b = _tb[(xi + 1) & 255, yi & 255]; c = _tb[xi & 255, (yi + 1) & 255]; d = _tb[(xi + 1) & 255, (yi + 1) & 255]
    return a*(1 - fx)*(1 - fy) + b*fx*(1 - fy) + c*(1 - fx)*fy + d*fx*fy
def fbm(x, y, o=3):
    s = 0; a = 1; tot = 0
    for k in range(o): s += a*vnoise(x*2**k, y*2**k); tot += a; a *= .5
    return s/tot

# ------------------------------------------------------------------ materiales (plastico brillante + texturas reales)
sc = reset()
def pm(name, col, rough=.38, **k): return mat(name, col, rough, **k)
def tmat(name, arr, rough=.45):
    h, w, _ = arr.shape; im = bpy.data.images.new(name, w, h, alpha=False); px = np.ones((h, w, 4), np.float32); px[..., :3] = arr
    im.pixels.foreach_set(px[::-1].ravel()); im.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    return m
def tri_uv(sizes):
    """UV por esquina: caras horizontales -> (x,y); caras verticales -> (largo horizontal, altura). sizes = metros por repeticion, por material"""
    sizes = np.asarray(sizes, float)
    def f(P, n, m):
        sz = sizes[np.clip(m, 0, len(sizes) - 1)]; top = np.abs(n[:, 2]) > .62
        h = P[:, 0]*(-n[:, 1]) + P[:, 1]*n[:, 0]; hn = np.hypot(n[:, 0], n[:, 1]); h = np.where(hn > 1e-6, h/np.maximum(hn, 1e-6), P[:, 0])
        return np.c_[np.where(top, P[:, 0], h)/sz, np.where(top, P[:, 1], P[:, 2])/sz]
    return f
MAT = {
    'tierra': tmat('tierra', TX.dirt_road(512), .55), 'solera_a': pm('solera_a', (.95, .93, .88)), 'solera_b': pm('solera_b', (.9, .25, .2)),
    'faldon': tmat('faldon', TX.verge_dirt(256, 22), .6), 'tierra_borde': tmat('tierra_borde', TX.verge_dirt(512), .6),
    'pasto': tmat('pasto', TX.grass2(512), .42), 'roca': tmat('roca', TX.soft(256, 5, (.74, .74, .72), (.94, .92, .88), 0), .5), 'arena': tmat('arena', TX.verge_dirt(256, 31)*np.array([1.1, 1.08, 1.0]), .6),
    'tronco': tmat('tronco', TX.soft(256, 3, (.66, .44, .26), (.84, .62, .38), 0), .5), 'tronco_c': tmat('tronco_c', TX.soft(256, 16, (.80, .58, .34), (.95, .76, .48), 0), .5), 'hoja': tmat('hoja', TX.soft(256, 7, (.14, .62, .17), (.36, .82, .24), 0), .38), 'hoja2': tmat('hoja2', TX.soft(256, 13, (.38, .78, .18), (.68, .95, .32), 0), .38),
    'huevo': tmat('huevo', TX.egg(256), .3), 'mancha': pm('mancha', (.3, .6, .92), .3), 'madera': tmat('madera', TX.planks(256), .55),
    'piedra': tmat('piedra', np.clip(TX.blocks(512)*1.18 + .04, 0, 1), .5), 'hueso': tmat('hueso', TX.bone(256), .3), 'hueco': pm('hueco', (.1, .07, .08), .8),
    'roca_g': tmat('roca_g', TX.soft(256, 6, (.78, .76, .72), (.96, .93, .88), 0), .55),
    'muro_piedra': tmat('muro_piedra', TX.soft(256, 18, (.70, .71, .70), (.90, .90, .87), 0), .58),
    'tunel_in': tmat('tunel_in', TX.strata(512, 14, [(.92, .66, .42), (.84, .56, .36), (.98, .78, .52), (.76, .48, .34)], 5), .7), 'lampara': pm('lampara', (1, .8, .3), .3, emit=(1, .62, .12), emit_s=4),
    'monte_a': tmat('monte_a', TX.soft(256, 11, (.62, .48, .34), (.82, .66, .46), 7), .5), 'monte_b': tmat('monte_b', TX.grass2(512, 7), .5),
    'volcan': tmat('volcan', TX.soft(256, 15, (.36, .22, .20), (.55, .34, .26), 9), .6), 'lava': tmat('lava', TX.lava(256), .3),
    'humo': pm('humo', (.96, .94, .96), .8), 'nieve': pm('nieve', (.98, .97, 1), .35), 'suelo': pm('suelo', (.34, .6, .3), .7),
    'flor1': pm('flor1', (1, .35, .6), .4), 'flor2': pm('flor2', (1, .86, .2), .4), 'flor3': pm('flor3', (.96, .96, 1), .4), 'flor4': pm('flor4', (.7, .45, 1), .4),
    'cartel': pm('cartel', (1, .78, .12), .4), 'flecha': pm('flecha', (.18, .1, .28), .5),
}
w_ = MAT['hueco']
aw = bpy.data.materials.new('agua'); aw.use_nodes = True; _b = aw.node_tree.nodes['Principled BSDF']; _b.inputs['Base Color'].default_value = (.12, .62, .98, 1); _b.inputs['Roughness'].default_value = .12; _b.inputs['Alpha'].default_value = .72
try: aw.surface_render_method = 'BLENDED'
except Exception: pass
MAT['agua'] = aw

# ------------------------------------------------------------------ terreno (campo de alturas)
def terrain(X, Y):
    shp = X.shape; Xf = X.ravel(); Yf = Y.ravel(); out_h = np.empty(len(Xf)); out_b = np.empty(len(Xf)); out_d = np.empty(len(Xf)); out_z = np.empty(len(Xf))
    low = np.where(low_pts)[0]
    for a in range(0, len(Xf), 4000):
        x = Xf[a:a + 4000]; y = Yf[a:a + 4000]
        d2 = (x[:, None] - S[None, :, 0])**2 + (y[:, None] - S[None, :, 1])**2; j = d2.argmin(1); dA = np.sqrt(d2[np.arange(len(x)), j]); zA = S[j, 2]
        d2l = d2[:, low]; jl = d2l.argmin(1); dB = np.sqrt(d2l[np.arange(len(x)), jl]); zB = S[low[jl], 2]
        r = np.hypot(x - CX[0], y - CX[1]); m = 1 - sstep(26, 66, r)
        d = dA; zr = zA*(1 - m) + zB*m
        shoulder = zr - .4 - 1.0*(1 - sstep(HALF + .5, HALF + 4, d)) - .03*np.clip(d - HALF, 0, 9)
        op = sstep(.32, .62, fbm(x/230 + 3, y/230 + 3, 2))          # tramos abiertos vs encajonados
        ch = (5 + 21*op + 5*(fbm(x/120, y/120, 2) - .5))*(1 - m)
        rise = sstep(19, 31, d)
        top = 3.0*(fbm(x/45, y/45, 3) - .5)*rise
        far = 34*(fbm(x/120 + 9, y/120 + 9, 3) - .38)*sstep(40, 140, d)*(1 - m)
        h = shoulder + rise*ch + top + far
        out_h[a:a + 4000] = h; out_b[a:a + 4000] = shoulder; out_d[a:a + 4000] = d; out_z[a:a + 4000] = zr
    return out_h.reshape(shp), out_d.reshape(shp), out_z.reshape(shp), out_b.reshape(shp)

# ------------------------------------------------------------------ construccion
dirt = MAT['tierra']
# --- calzada
OFF = np.array([-9.6, -8.5, -7.3, -7.2, -3.6, 0, 3.6, 7.2, 7.3, 8.5, 9.6]); DZ = np.array([0, .24, .24, .02, .02, .02, .02, .02, .24, .24, 0])
Nrm = np.c_[T[:, 1], -T[:, 0]]
RV = np.zeros((N, len(OFF), 3)); RV[..., 0] = S[:, None, 0] + Nrm[:, None, 0]*OFF[None]; RV[..., 1] = S[:, None, 1] + Nrm[:, None, 1]*OFF[None]; RV[..., 2] = S[:, 2][:, None] + DZ[None]
cum = np.arange(N + 1)*DS
road = Acc(); verts = []; faces = []; fm = []; uvs = []
for i in range(N + 1):
    ii = i % N
    for k in range(len(OFF)):
        verts.append(RV[ii, k]); uvs.append(((OFF[k] + 7.2)/14.4, cum[i]/9.0))
nv = len(OFF)
for i in range(N):
    if i == EXT_INSERT_AFTER: continue  # el enlace lo ocupa la nueva ruta continua
    for k in range(nv - 1):
        a = i*nv + k; b = a + 1; c = a + nv + 1; d = a + nv; faces.append((a, b, c, d))
        if k in (1, 8):
            # Soleras elevadas: alternancia roja/blanca en bloques de 5 m.
            # El resto de la calzada conserva tierra y no debe parpadear por cambios de material.
            fm.append(1 + ((i // 2) % 2))
        else:
            fm.append(0)
road.V = [np.array(verts)]; road.F = faces; road.M = fm; road.n = len(verts)
UVR = np.array(uvs)
road_obj = road.build('pista', [dirt, MAT['solera_a'], MAT['solera_b']], UVR)
# Cara inferior continua: el tramo alto se ve como un puente cerrado desde la ruta inferior.
_under = Acc(); _under_v = []; _under_f = []; _under_uv = []
for i in range(N + 1):
    ii = i % N
    for k in range(len(OFF)):
        q = RV[ii, k].copy(); q[2] -= ROAD_DECK_DEPTH
        _under_v.append(q); _under_uv.append(((OFF[k] + 7.2)/14.4, cum[i]/9.0))
for i in range(N):
    if i == EXT_INSERT_AFTER: continue
    for k in range(len(OFF) - 1):
        a = i*len(OFF) + k
        _under_f.append((a, a + len(OFF), a + len(OFF) + 1, a + 1))
_under.V = [np.asarray(_under_v)]; _under.F = _under_f; _under.M = [0]*len(_under_f); _under.n = len(_under_v)
under_obj = _under.build('pista_inferior', [MAT['muro_piedra']], np.asarray(_under_uv))
# El export debe conservar las tres bandas de material: tierra, solera clara y solera roja.
road_material_indices = {int(p.material_index) for p in road_obj.data.polygons}
if road_material_indices != {0, 1, 2}:
    raise RuntimeError('Pista Toqui perdió asignaciones de material: %r' % sorted(road_material_indices))
print('materiales pista', [(m.name, sum(1 for p in road_obj.data.polygons if p.material_index == i)) for i, m in enumerate(road_obj.data.materials)])
# --- faldon bajo la calzada (da grosor al puente)
sk = Acc()
for side in (0, nv - 1):
    top = np.c_[RV[:, side, 0], RV[:, side, 1], RV[:, side, 2]]; bot = top.copy(); bot[:, 2] -= ROAD_DECK_DEPTH
    base = sk.n; sk.add(np.vstack([top, bot]), [], 0)
    for i in range(N):
        if i == EXT_INSERT_AFTER: continue
        j = (i + 1) % N; sk.F.append((base + i, base + N + i, base + N + j, base + j) if side == 0 else (base + i, base + j, base + N + j, base + N + i)); sk.M.append(0)
sk_obj = sk.build('faldon', [MAT['muro_piedra']], uvf=tri_uv([6]))

# --- arcen: franja de tierra continua pegada a la calzada (borde suave, sin dientes de la grilla del terreno)
AOFF = np.array([-14.0, -11.5, -9.6, 9.6, 11.5, 14.0]); ADZ = np.array([-1.3, -.5, -.03, -.03, -.5, -1.3])
av = []; auv = []
for i in range(N + 1):
    ii = i % N
    for k in range(len(AOFF)):
        av.append((S[ii, 0] + Nrm[ii, 0]*AOFF[k], S[ii, 1] + Nrm[ii, 1]*AOFF[k], S[ii, 2] + ADZ[k])); auv.append((AOFF[k]/9.0, cum[i]/9.0))
af = []; am = []
for i in range(N):
    if i == EXT_INSERT_AFTER: continue
    for k in (0, 1, 3, 4):
        a = i*len(AOFF) + k; af.append((a, a + 1, a + len(AOFF) + 1, a + len(AOFF))); am.append(0)
arc = Acc(); arc.V = [np.array(av)]; arc.F = af; arc.M = am; arc.n = len(av)
arc_obj = arc.build('arcen', [MAT['tierra_borde']], np.array(auv))

# --- terreno
gs = 3.5; x0, x1, y0, y1 = -364, 364, -252, 252
xs = np.arange(x0, x1 + gs, gs); ys = np.arange(y0, y1 + gs, gs); GX, GY = np.meshgrid(xs, ys, indexing='xy')
H, Dd, ZR, HB = terrain(GX, GY)
def blur(a):
    p = np.pad(a, 1, mode='edge'); return (p[:-2, :-2] + 2*p[:-2, 1:-1] + p[:-2, 2:] + 2*p[1:-1, :-2] + 4*a + 2*p[1:-1, 2:] + p[2:, :-2] + 2*p[2:, 1:-1] + p[2:, 2:])/16
D_ = H - HB
for _ in range(6): D_ = blur(D_)
D_ = D_*sstep(HALF + 3.5, HALF + 11.0, Dd)     # el suavizado no debe subir el terreno hasta la calzada
H = HB + np.maximum(D_, 0)
# Mantener el terreno bajo el nivel de la calzada también en el hombro.
# El desnivel solo puede crecer después de dejar una franja de seguridad de 10 m
# desde el borde de la pista; evita que lomas/pasto cubran la textura de tierra.
H = np.minimum(H, ZR - .5 + 12*sstep(HALF + 10.0, HALF + 24.0, Dd))
edge = np.minimum.reduce([GX - x0, x1 - GX, GY - y0, y1 - GY])
LAG = []      # lagunas: centro, radio, nivel del agua
_ok = (edge > 120) & (Dd > 62) & (np.hypot(GX - CX[0], GY - CX[1]) > 120)
for q in range(0):
    sc_ = np.where(_ok, Dd, -1); jj, ii = np.unravel_index(sc_.argmax(), sc_.shape); cx_, cy_ = GX[jj, ii], GY[jj, ii]; Rl = 46 + 8*q
    rr = np.hypot(GX - cx_, GY - cy_); ring = (rr > Rl*1.15) & (rr < Rl*1.5); lvl = float(H[ring].mean()) if ring.any() else float(H[jj, ii])
    LAG.append((cx_, cy_, Rl, lvl - 2.2)); bowl = 1 - sstep(.3*Rl, Rl*1.1, rr)
    H = H*(1 - bowl) + (lvl - 2.2 - 4.0*(1 - sstep(0, .6*Rl, rr)) + 0*rr)*bowl
    _ok &= (np.hypot(GX - cx_, GY - cy_) > 200)
print('lagunas', [(round(float(a), 0), round(float(b), 0), r, round(float(c), 1)) for a, b, r, c in LAG])
fade = 1 - sstep(0, 85, edge); zfloor = S[:, 2].min() - 16
H = H*(1 - fade) + zfloor*fade
ny, nx = H.shape; tv = np.c_[GX.ravel(), GY.ravel(), H.ravel()]
tf = []; tm = []
gxn, gyn = np.gradient(H, gs, axis=1), np.gradient(H, gs, axis=0); nz_ = 1/np.sqrt(1 + gxn**2 + gyn**2)
for j in range(ny - 1):
    for i in range(nx - 1):
        a = j*nx + i; b = a + 1; c = a + nx + 1; d = a + nx
        zc = (H[j, i] + H[j, i + 1] + H[j + 1, i] + H[j + 1, i + 1])/4; dc = (Dd[j, i] + Dd[j + 1, i + 1])/2; nzc = (nz_[j, i] + nz_[j + 1, i + 1])/2
        cxq = GX[j, i]; cyq = GY[j, i]
        if any(math.hypot(cxq - l[0], cyq - l[1]) < l[2]*1.18 and zc < l[3] + 3.0 for l in LAG): mi = 3                  # arena de la laguna
        elif False: mi = 2                                       # roca en capas
        elif False: mi = 0                                                                                            # la tierra del borde ahora es la malla 'arcen'
        else: mi = 1                                                                                 # pasto
        tf.append((a, b, c, d)); tm.append(mi)
ter = Acc(); ter.V = [tv]; ter.F = tf; ter.M = tm; ter.n = len(tv)
ter_obj = ter.build('terreno', [MAT['tierra_borde'], MAT['pasto'], MAT['roca'], MAT['arena']], uvf=tri_uv([9, 6, 12, 9]))
def th(x, y):
    fx = (x - x0)/gs; fy = (y - y0)/gs; i = int(np.clip(math.floor(fx), 0, nx - 2)); j = int(np.clip(math.floor(fy), 0, ny - 2)); u = min(max(fx - i, 0), 1); v = min(max(fy - j, 0), 1)
    return float(H[j, i]*(1 - u)*(1 - v) + H[j, i + 1]*u*(1 - v) + H[j + 1, i]*(1 - u)*v + H[j + 1, i + 1]*u*v)

# --- expansion nueva: la pista original permanece intacta; este tramo se agrega
# como un bucle conectado tangencialmente en un solo punto, fuera del volumen de la ruta antigua.
EXT_RADIUS = 68.0
EXT_ASYMMETRY = 8.0
_ext_p = S[EXT_INSERT_AFTER].copy(); _ext_t = T[EXT_INSERT_AFTER].copy()
_ext_n = np.array([-_ext_t[1], _ext_t[0]])  # lado exterior del circuito, opuesto a Nrm
_ext_theta = np.linspace(0, 2*math.pi, 12001)
_ext_xy = np.c_[_ext_p[0] + EXT_RADIUS*np.sin(_ext_theta)*_ext_t[0] + (EXT_RADIUS*(1-np.cos(_ext_theta)) + EXT_ASYMMETRY*np.sin(_ext_theta)**2)*_ext_n[0],
                _ext_p[1] + EXT_RADIUS*np.sin(_ext_theta)*_ext_t[1] + (EXT_RADIUS*(1-np.cos(_ext_theta)) + EXT_ASYMMETRY*np.sin(_ext_theta)**2)*_ext_n[1]]
_ext_dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_ext_xy, axis=0), axis=1))]
EXT_LENGTH = float(_ext_dist[-1]); EXT_COUNT = max(80, int(round(EXT_LENGTH/DS)))
EXT_S = np.linspace(0, EXT_LENGTH, EXT_COUNT + 1); EXT_THETA = np.interp(EXT_S, _ext_dist, _ext_theta)
EXT_XY = np.c_[np.interp(EXT_S, _ext_dist, _ext_xy[:, 0]), np.interp(EXT_S, _ext_dist, _ext_xy[:, 1])]
# El bucle reemplaza el segmento original: termina en el siguiente punto de la ruta,
# no vuelve al punto de entrada (eso creaba una rama con retorno exacto).
_ext_end = S[(EXT_INSERT_AFTER + 1) % N].copy()
_ext_blend = sstep(0.0, EXT_LENGTH, EXT_S)
EXT_XY += _ext_blend[:, None] * (_ext_end[:2] - _ext_p[:2])[None, :]
# Una loma larga con subida y bajada. Los saltos se ubican SOLO en
# corredores despejados en planta: no basta con que otro tramo pase a distinta altura.
# Se evalúa toda la zona de aproximación, vuelo y aterrizaje contra la pista original
# y contra los sectores no locales de esta misma extensión.
_ext_base_slope = (S[(EXT_INSERT_AFTER+1)%N, 2] - S[(EXT_INSERT_AFTER-1)%N, 2])/(2*DS)
_ext_profile = _ext_p[2] + 8.0*(1-np.cos(EXT_THETA))*.5 + 2.2*np.sin(2*EXT_THETA)*np.sin(EXT_THETA*.5)**2 + _ext_base_slope*EXT_RADIUS*np.sin(EXT_THETA)
_ext_profile += _ext_blend * (_ext_end[2] - _ext_p[2])
EXT_JUMP_CLEARANCE_REQUIRED = 34.0
EXT_JUMP_WINDOW_BEFORE = 12.0
EXT_JUMP_WINDOW_AFTER = 62.0
_ext_candidates = []
for _start in np.arange(48.0, EXT_LENGTH-90.0, 6.0):
    _lo = _start-EXT_JUMP_WINDOW_BEFORE; _hi = _start+EXT_JUMP_WINDOW_AFTER
    _ids = np.where((EXT_S >= _lo) & (EXT_S <= _hi))[0]
    if len(_ids) < 20: continue
    _other_ids = np.where((EXT_S < _lo-70.0) | (EXT_S > _hi+70.0))[0]
    _near_old = np.hypot(EXT_XY[_ids,0,None]-S[None,:,0], EXT_XY[_ids,None,1]-S[None,:,1]).min()
    _near_ext = (np.hypot(EXT_XY[_ids,0,None]-EXT_XY[None,_other_ids,0], EXT_XY[_ids,1,None]-EXT_XY[None,_other_ids,1]).min()
                 if len(_other_ids) else float('inf'))
    _clearance = float(min(_near_old, _near_ext))
    if _clearance >= EXT_JUMP_CLEARANCE_REQUIRED:
        _c = _start+35.0
        _ext_candidates.append((_clearance, float(_start), _c))
_ext_candidates.sort(reverse=True)
_ext_selected = []
for _candidate in _ext_candidates:
    if all(abs(_candidate[2]-q[2]) >= 130.0 for q in _ext_selected):
        _ext_selected.append(_candidate)
    if len(_ext_selected) == 2: break
if len(_ext_selected) != 2:
    raise RuntimeError('No hay dos corredores de salto alejados de cruces: candidatos seguros=%d; despeje mínimo=%.1fm' % (len(_ext_selected), EXT_JUMP_CLEARANCE_REQUIRED))
EXT_JUMP_STARTS = tuple(sorted(q[1] for q in _ext_selected))
EXT_JUMP_CLEARANCES = [round(q[0], 2) for q in sorted(_ext_selected, key=lambda q:q[1])]
_ext_jumps = [3.2*sstep(0, 16, EXT_S-start)*(1-sstep(22, 38, EXT_S-start)) for start in EXT_JUMP_STARTS]
_ext_kick = np.sum(_ext_jumps, axis=0)
print('corredores de salto Blender', list(zip(EXT_JUMP_STARTS, EXT_JUMP_CLEARANCES)), 'despeje requerido', EXT_JUMP_CLEARANCE_REQUIRED)
# El tramo nuevo pasa por encima de la pista/obstáculos existentes; la rampa de acceso y salida conserva pendiente limitada.
EXT_OVERPASS_HEIGHT = 6.0
_ext_profile += np.minimum(EXT_OVERPASS_HEIGHT, .48*np.minimum(EXT_S, EXT_LENGTH-EXT_S))
EXT_NORMAL = np.c_[np.gradient(EXT_XY[:, 1]), -np.gradient(EXT_XY[:, 0])]
_ext_nlen = np.maximum(np.linalg.norm(EXT_NORMAL, axis=1), 1e-8); EXT_NORMAL /= _ext_nlen[:, None]
EXT_NORMAL[0] = Nrm[EXT_INSERT_AFTER]; EXT_NORMAL[-1] = Nrm[(EXT_INSERT_AFTER + 1) % N]
_ext_ground = np.array([max(th(x, y), th(x + n[0]*9.8, y + n[1]*9.8), th(x - n[0]*9.8, y - n[1]*9.8)) for (x, y), n in zip(EXT_XY, EXT_NORMAL)])
_ext_clearance = .4 + 5.6*sstep(0, 20, np.minimum(EXT_S, EXT_LENGTH-EXT_S))
_ext_required = _ext_ground + _ext_clearance
# Envolvente de pendiente limitada: el tramo sube y baja sin escalones bruscos por el relieve.
EXT_MAX_GRADE = .48
_ext_envelope = np.array([np.max(_ext_required - EXT_MAX_GRADE*np.abs(EXT_S-s)) for s in EXT_S])
EXT_Z = np.maximum(_ext_profile, _ext_envelope) + _ext_kick
if EXT_Z[0] > _ext_p[2]+.05 or EXT_Z[-1] > _ext_end[2]+.05:
    raise RuntimeError('La expansión no puede unirse suavemente a ambos extremos del circuito original con la pendiente permitida')
EXT_Z[0] = _ext_p[2]; EXT_Z[-1] = _ext_end[2]
EXT_MAX_GRADE_ACTUAL = float(np.max(np.abs(np.diff(EXT_Z)/np.diff(EXT_S))))
EXT_POINTS = np.c_[EXT_XY, EXT_Z]
EXT_ROUTE_POINTS = np.vstack([S[:EXT_INSERT_AFTER+1], EXT_POINTS[1:], S[EXT_INSERT_AFTER+2:]])
EXT_JUMP_LOCALS = [int(np.argmin(np.abs(EXT_S - (start + 18.0)))) for start in EXT_JUMP_STARTS]
EXT_JUMP_INDICES = [EXT_INSERT_AFTER + local for local in EXT_JUMP_LOCALS]
EXT_JUMP_LOCAL = EXT_JUMP_LOCALS[0]
EXT_JUMP_INDEX = EXT_JUMP_INDICES[0]
EXT_META = {'insertAfter': EXT_INSERT_AFTER, 'pointCount': EXT_COUNT, 'start': EXT_INSERT_AFTER+1, 'end': EXT_INSERT_AFTER+EXT_COUNT,
            'jumpIndex': EXT_JUMP_INDEX, 'jumpIndices': EXT_JUMP_INDICES, 'jumpStarts': list(EXT_JUMP_STARTS), 'jumpClearances': EXT_JUMP_CLEARANCES, 'jumpClearanceRequired': EXT_JUMP_CLEARANCE_REQUIRED, 'length': round(EXT_LENGTH, 2), 'radius': EXT_RADIUS,
            'minHeight': round(float(EXT_Z.min()), 2), 'maxHeight': round(float(EXT_Z.max()), 2), 'maxSlope': round(EXT_MAX_GRADE_ACTUAL, 3), 'overpassHeight': EXT_OVERPASS_HEIGHT}
print('extension Toqui', EXT_META, 'puntos totales', len(EXT_ROUTE_POINTS))

# Calzada independiente: no se reconstruye ni se desplaza la malla original 'pista'.
EXT_TANGENT = np.zeros_like(EXT_XY); EXT_TANGENT[1:-1] = EXT_XY[2:] - EXT_XY[:-2]
EXT_TANGENT[0] = T[EXT_INSERT_AFTER]; EXT_TANGENT[-1] = T[(EXT_INSERT_AFTER + 1) % N]
EXT_TANGENT /= np.maximum(np.linalg.norm(EXT_TANGENT, axis=1), 1e-8)[:, None]
EXT_NORMAL = np.c_[EXT_TANGENT[:, 1], -EXT_TANGENT[:, 0]]
_ext_rv = np.zeros((EXT_COUNT+1, len(OFF), 3)); _ext_rv[..., 0] = EXT_POINTS[:, None, 0] + EXT_NORMAL[:, None, 0]*OFF[None]
_ext_rv[..., 1] = EXT_POINTS[:, None, 1] + EXT_NORMAL[:, None, 1]*OFF[None]; _ext_rv[..., 2] = EXT_POINTS[:, None, 2] + DZ[None]
_ext_cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(EXT_POINTS[:, :2], axis=0), axis=1))]
_ext_v = []; _ext_faces = []; _ext_mats = []; _ext_uv = []
for i in range(EXT_COUNT+1):
    for k in range(len(OFF)):
        _ext_v.append(_ext_rv[i, k]); _ext_uv.append(((OFF[k]+7.2)/14.4, _ext_cum[i]/9.0))
for i in range(EXT_COUNT):
    for k in range(len(OFF)-1):
        a = i*len(OFF)+k; _ext_faces.append((a, a+1, a+len(OFF)+1, a+len(OFF)))
        _ext_mats.append(1 + (int(_ext_cum[i]//5)%2) if k in (1, 8) else 0)
_ext_road = Acc(); _ext_road.V = [np.asarray(_ext_v)]; _ext_road.F = _ext_faces; _ext_road.M = _ext_mats; _ext_road.n = len(_ext_v)
road_extension_obj = _ext_road.build('pista_extension', [dirt, MAT['solera_a'], MAT['solera_b']], np.asarray(_ext_uv))
if {int(p.material_index) for p in road_extension_obj.data.polygons} != {0, 1, 2}:
    raise RuntimeError('La expansión perdió tierra o las dos soleras')
_ext_under = Acc(); _ext_under_v = []; _ext_under_f = []; _ext_under_uv = []
for i in range(EXT_COUNT + 1):
    for k in range(len(OFF)):
        q = _ext_rv[i, k].copy(); q[2] -= ROAD_DECK_DEPTH
        _ext_under_v.append(q); _ext_under_uv.append(((OFF[k] + 7.2)/14.4, _ext_cum[i]/9.0))
for i in range(EXT_COUNT):
    for k in range(len(OFF) - 1):
        a = i*len(OFF) + k
        _ext_under_f.append((a, a + len(OFF), a + len(OFF) + 1, a + 1))
_ext_under.V = [np.asarray(_ext_under_v)]; _ext_under.F = _ext_under_f; _ext_under.M = [0]*len(_ext_under_f); _ext_under.n = len(_ext_under_v)
ext_under_obj = _ext_under.build('pista_extension_inferior', [MAT['muro_piedra']], np.asarray(_ext_under_uv))

# Hombros y faldón propios del tramo nuevo; no se editan los objetos originales.
_ext_arc_v = []; _ext_arc_uv = []; _ext_arc_f = []
for i in range(EXT_COUNT+1):
    for k, off in enumerate(AOFF):
        _ext_arc_v.append((EXT_POINTS[i, 0]+EXT_NORMAL[i, 0]*off, EXT_POINTS[i, 1]+EXT_NORMAL[i, 1]*off, EXT_POINTS[i, 2]+ADZ[k]))
        _ext_arc_uv.append((off/9.0, _ext_cum[i]/9.0))
for i in range(EXT_COUNT):
    for k in (0, 1, 3, 4):
        a = i*len(AOFF)+k; _ext_arc_f.append((a, a+1, a+len(AOFF)+1, a+len(AOFF)))
_ext_arc = Acc(); _ext_arc.V = [np.asarray(_ext_arc_v)]; _ext_arc.F = _ext_arc_f; _ext_arc.M = [0]*len(_ext_arc_f); _ext_arc.n = len(_ext_arc_v)
arc_extension_obj = _ext_arc.build('arcen_extension', [MAT['tierra_borde']], np.asarray(_ext_arc_uv))
_ext_sk = Acc()
for side in (0, len(OFF)-1):
    top = _ext_rv[:, side, :].copy(); bot = top.copy(); bot[:, 2] -= ROAD_DECK_DEPTH; base = _ext_sk.n; _ext_sk.add(np.vstack([top, bot]), [], 0)
    for i in range(EXT_COUNT):
        j = i+1; _ext_sk.F.append((base+i, base+EXT_COUNT+1+i, base+EXT_COUNT+1+j, base+j) if side == 0 else (base+i, base+j, base+EXT_COUNT+1+j, base+EXT_COUNT+1+i)); _ext_sk.M.append(0)
faldon_extension_obj = _ext_sk.build('faldon_extension', [MAT['muro_piedra']], uvf=tri_uv([6]))

# Cercas y soportes nuevos, separados de las cercas y apoyos que ya existían.
_ext_fence = Acc(); _ext_support = Acc()
for i in range(4, EXT_COUNT-3, 2):
    j = min(i+2, EXT_COUNT)
    for sd in (-1, 1):
        p = np.r_[EXT_POINTS[i, :2] + EXT_NORMAL[i]*11.6*sd, EXT_POINTS[i, 2]-.18]
        q = np.r_[EXT_POINTS[j, :2] + EXT_NORMAL[j]*11.6*sd, EXT_POINTS[j, 2]-.18]
        hp = 2.12 + .16*math.sin(i*.17 + sd*.65); hq = 2.12 + .16*math.sin(j*.17 + sd*.65)
        COLLIDERS.append({'t':'s','ax':round(float(p[0]),2),'az':round(float(p[1]),2),'bx':round(float(q[0]),2),'bz':round(float(q[1]),2),'r':.44,'y':round(float((p[2]+q[2])*.5+1.0),2),'h':.8})
        _ext_fence.add(*g_frustum(.64, .59, hp, 8), 0, LRS((p[0], p[1], p[2]-.18)))
        _ext_fence.add(*SPH_M, 0, LRS((p[0], p[1], p[2]+hp-.18), (0,0,0), (.62,.62,.58)))
        between(_ext_fence, p+[0,0,.72], q+[0,0,.72], .40, .40, 0, 6)
        between(_ext_fence, p+[0,0,1.48], q+[0,0,1.48], .40, .40, 0, 6)
    if i % 8 == 0:
        for sd in (-1, 1):
            sp = EXT_POINTS[i, :2] + EXT_NORMAL[i]*12.8*sd
            if float(np.min(np.linalg.norm(S[:, :2]-sp[None, :], axis=1))) < HALF+2.8: continue
            ground = th(sp[0], sp[1]); top = EXT_POINTS[i, 2]-1.2; hh = top-ground
            if hh > 2.2:
                vv, ff = g_frustum(1.05, 1.28, hh, 12); _ext_support.add(vv, ff, 0, LRS((sp[0], sp[1], ground)))
                _ext_support.add(*SPH_M, 0, LRS((sp[0], sp[1], top), (0,0,0), (1.28,1.28,.72)))
fence_extension_obj = _ext_fence.build('cercas_extension', [MAT['tronco_c']], uvf=tri_uv([2.2]))
if _ext_support.n: support_extension_obj = _ext_support.build('soportes_extension', [MAT['muro_piedra']], uvf=tri_uv([5]))

# --- puente: pilares y parapetos donde la calzada va alta sobre el terreno
# Todos los soportes quedan fuera del ancho completo de la calzada y sus soleras.
BRIDGE_ROAD_EDGE_OFFSET = float(np.max(np.abs(OFF)))
# Los offsets se expresan en metros: Nrm deriva de la tangente y no tiene
# garantizada longitud 1. Normalizarla evita que barandas/pilares terminen
# dentro de la calzada aunque la constante de offset parezca suficiente.
BRIDGE_RAIL_CLEARANCE = HALF + .62 + 1.25 + 1.25
BRIDGE_RAIL_VERTICAL_CLEARANCE = 3.0  # solo compara recorridos que pueden colisionar en altura
BRIDGE_RAIL_OFFSET = BRIDGE_RAIL_CLEARANCE + .8
BRIDGE_PIER_CLEARANCE = HALF + 2.0 + 1.25 + 2.5
BRIDGE_PIER_OFFSET = BRIDGE_PIER_CLEARANCE + 1.2
track_xy = S[:, :2]
br = Acc(); bridge_idx = []
for i in range(N):
    g = S[i, 2] - th(S[i, 0], S[i, 1]) if dist_cross[i] < 130 else 0
    if g > 2.2: bridge_idx.append(i)
if bridge_idx:
    for i in bridge_idx:
        bridge_normal = Nrm[i] / max(float(np.linalg.norm(Nrm[i])), 1e-8)
        for sd in (-1, 1):
            p = S[i, :2] + bridge_normal*BRIDGE_RAIL_OFFSET*sd
            rail_level = np.abs(S[:, 2] - (S[i, 2] + .7)) < BRIDGE_RAIL_VERTICAL_CLEARANCE
            rail_distance = np.hypot(track_xy[rail_level, 0] - p[0], track_xy[rail_level, 1] - p[1]).min() if np.any(rail_level) else float('inf')
            if rail_distance < BRIDGE_RAIL_CLEARANCE:
                print('baranda omitida: invade volumen de pista', i, sd, round(float(rail_distance), 2))
                continue
            br.add(*SPH_M, 0, LRS((p[0], p[1], S[i, 2] + .7), (0, 0, math.atan2(T[i, 1], T[i, 0])), (DS*.58 + .15, .66, .66)))
            COLLIDERS.append({'t':'c','x':round(float(p[0]),2),'z':round(float(p[1]),2),'r':.62,'y':round(float(S[i,2]+.7),2),'h':.7})
    # Comprobar contra TODA la línea central: excluir el tramo local ocultaba
    # pilares colocados dentro de la propia calzada elevada.
    for i in bridge_idx[::5]:
        bridge_normal = Nrm[i] / max(float(np.linalg.norm(Nrm[i])), 1e-8)
        for sd in (-1, 1):
            p = S[i, :2] + bridge_normal*BRIDGE_PIER_OFFSET*sd
            pier_bottom = th(p[0], p[1]) - 1.5
            pier_top = S[i, 2] - 1.5
            pier_overlap = (S[:, 2] + 1.5 >= pier_bottom) & (S[:, 2] <= pier_top)
            pier_distance = np.hypot(track_xy[pier_overlap, 0] - p[0], track_xy[pier_overlap, 1] - p[1]).min() if np.any(pier_overlap) else float('inf')
            if pier_distance < BRIDGE_PIER_CLEARANCE:
                print('pilar omitido: invade volumen de pista', i, sd, round(float(pier_distance), 2))
                continue
            hh = S[i, 2] - 1.5 - (th(p[0], p[1]) - 1.5); v, f = g_frustum(1.5, 2.0, max(hh, .5), 16); br.add(v, f, 0, LRS((p[0], p[1], th(p[0], p[1]) - 1.5)))
            br.add(*SPH_M, 0, LRS((p[0], p[1], S[i, 2] - 1.4), (0, 0, 0), (2.5, 2.5, 1.0))); br.add(*SPH_M, 0, LRS((p[0], p[1], th(p[0], p[1]) - 1.2), (0, 0, 0), (2.6, 2.6, .9)))
            COLLIDERS.append({'t':'c','x':round(float(p[0]),2),'z':round(float(p[1]),2),'r':2.0,'y':round(float(th(p[0],p[1])-1.5+max(hh,.5)*.5),2),'h':round(float(max(hh,.5)*.5),2)})
    br_obj = br.build('puente', [MAT['muro_piedra']], uvf=tri_uv([5]))
print('puente', bridge_idx[:1], bridge_idx[-1:], len(bridge_idx))

# --- tunel de roca con cupula de pasto
tn = Acc(); K = 14; i0, i1 = TUN, TUN + 36
def prof(a, wx, wz): return wx*math.cos(a), wz*math.sin(a)
rings_o = []; rings_i = []
for i in range(i0, i1 + 1):
    ii = i % N; row_o = []; row_i = []
    for k in range(K + 1):
        a = -.38 + (math.pi + .76)*k/K
        bump = 1 + .07*math.sin(i*.43 + k*1.7) + .05*math.sin(i*.97 - k*.9) + .03*math.sin(i*2.1 + k*3.3)
        for (wx, wz, arr) in ((25*bump, 18.5*bump, row_o), (10.8, 8.6, row_i)):
            px, pz = prof(a, wx, wz); p = S[ii, :2] + Nrm[ii]*px; arr.append((p[0], p[1], S[ii, 2] - .3 + pz))
    rings_o.append(row_o); rings_i.append(row_i)
nrg = len(rings_o)
Vo = np.array(rings_o).reshape(-1, 3); Vi = np.array(rings_i).reshape(-1, 3); bo = tn.n; tn.add(Vo, [], 0); bi = tn.n; tn.add(Vi, [], 1)
for r in range(nrg - 1):
    for k in range(K):
        a = bo + r*(K + 1) + k; tn.F.append((a, a + K + 1, a + K + 2, a + 1)); tn.M.append(0)
        a = bi + r*(K + 1) + k; tn.F.append((a, a + 1, a + K + 2, a + K + 1)); tn.M.append(1)
for r in (0, nrg - 1):          # portales
    for k in range(K):
        ao = bo + r*(K + 1) + k; ai = bi + r*(K + 1) + k
        q = (ao, ao + 1, ai + 1, ai) if r == 0 else (ao, ai, ai + 1, ao + 1); tn.F.append(q); tn.M.append(3)
    ii = (i0 if r == 0 else i1) % N
    for k in range(K + 1):                    # arco de piedras redondeadas alrededor de cada boca
        a = math.pi*k/K; px, pz = prof(a, 13.2, 10.6); p = S[ii, :2] + Nrm[ii]*px
        tn.add(*SPH_M, 3, LRS((p[0], p[1], S[ii, 2] - .3 + pz), (0, 0, 0), (2.5, 2.5, 2.2)))
lamps = Acc()
for i in range(i0 + 2, i1, 4):
    ii = i % N
    for sd in (-1, 1):
        p = S[ii, :2] + Nrm[ii]*8.6*sd; tn.add(*SPH_M, 2, LRS((p[0], p[1], S[ii, 2] + 4.2), (0, 0, 0), (.4, .4, .4)))
tun_obj = tn.build('tunel', [MAT['monte_b'], MAT['tunel_in'], MAT['lampara'], MAT['monte_a']], uvf=tri_uv([14, 5, 4, 5]))

# --- costillas gigantes sobre la pista
rb = Acc(); r0 = RIB
for i in range(r0, r0 + 24, 3):
    ii = i % N; prev = None
    for k in range(17):
        a = math.pi*k/16; px = 12.5*math.cos(a); pz = 12.5*math.sin(a)*.95; p = np.r_[S[ii, :2] + Nrm[ii]*px, S[ii, 2] + pz]
        if prev is not None: between(rb, prev, p, .62 - .2*abs(math.cos(a)), .62 - .2*abs(math.cos(a)), 0, 7)
        prev = p
    for sd in (-1, 1): rb.add(*SPH, 0, LRS((*(S[ii, :2] + Nrm[ii]*12.5*sd), S[ii, 2] + .2), (0, 0, 0), (1.1, 1.1, 1.3)))
    rb.add(*SPH, 0, LRS((S[ii, 0], S[ii, 1], S[ii, 2] + 11.9), (0, 0, 0), (1.5, 1.5, 1.2)))
    if i + 3 < r0 + 24:
        jj = (i + 3) % N
        between(rb, np.r_[S[ii, 0], S[ii, 1], S[ii, 2] + 11.9], np.r_[S[jj, 0], S[jj, 1], S[jj, 2] + 11.9], .55, .55, 0, 8)      # columna vertebral
        for f_ in (.3, .55, .8):
            for sd in (-1, 1):
                a_ = math.pi*(.5 + sd*f_*.5)
                pa = np.r_[S[ii, :2] + Nrm[ii]*12.5*math.cos(a_), S[ii, 2] + 12.5*math.sin(a_)*.95]
                pb = np.r_[S[jj, :2] + Nrm[jj]*12.5*math.cos(a_), S[jj, 2] + 12.5*math.sin(a_)*.95]
                between(rb, pa, pb, .26, .26, 0, 6)
rib_obj = rb.build('costillas', [MAT['hueso']], uvf=tri_uv([3.5]))

# --- cercas de troncos junto a la pista (postes redondeados y travesaños)
# La variación es determinista: no altera la distribución aleatoria del resto del paisaje.
fn = Acc(); skip = set(bridge_idx) | set(range(TUN - 4, TUN + 41)) | set(range(RIB - 3, RIB + 27)) | set(range(EXT_INSERT_AFTER - 4, EXT_INSERT_AFTER + 6)) | set(range(N - 14, N)) | set(range(0, 14))
for i in range(0, N - 1, 2):
    j = (i + 2) % N
    if i in skip or j in skip: continue
    for sd in (-1, 1):
        p = np.r_[S[i, :2] + Nrm[i]*11.6*sd, 0]; q = np.r_[S[j, :2] + Nrm[j]*11.6*sd, 0]
        # La cerca se apoya en el terreno muestreado, nunca en la cota de la pista:
        # en el puente/cruce esa cota puede estar muchos metros sobre el suelo.
        ground_p = th(p[0], p[1]); ground_q = th(q[0], q[1])
        p[2] = ground_p - .18; q[2] = ground_q - .18
        # Postes de tronco con alturas ligeramente distintas y remate esférico.
        hp = 2.12 + .16*math.sin(i*.17 + sd*.65) + .09*math.sin(i*.053)
        hq = 2.12 + .16*math.sin(j*.17 + sd*.65) + .09*math.sin(j*.053)
        COLLIDERS.append({'t':'s','ax':round(float(p[0]),2),'az':round(float(p[1]),2),'bx':round(float(q[0]),2),'bz':round(float(q[1]),2),'r':.44,'y':round(float((ground_p + ground_q)*.5 + 1.0),2),'h':.8})
        fn.add(*g_frustum(.64, .59, hp, 8), 0, LRS((p[0], p[1], p[2] - .18)))
        fn.add(*SPH_M, 0, LRS((p[0], p[1], p[2] + hp - .18), (0, 0, 0), (.62, .62, .58)))
        # Dos travesaños gruesos como troncos, siguiendo la pendiente entre postes.
        lo_p = .72 + .035*math.sin(i*.21 + sd); lo_q = .72 + .035*math.sin(j*.21 + sd)
        hi_p = 1.48 + .075*math.sin(i*.13 + sd*.7); hi_q = 1.48 + .075*math.sin(j*.13 + sd*.7)
        between(fn, p + [0, 0, lo_p], q + [0, 0, lo_q], .40, .40, 0, 6)
        between(fn, p + [0, 0, hi_p], q + [0, 0, hi_q], .40, .40, 0, 6)
fn_obj = fn.build('cercas', [MAT['tronco_c']], uvf=tri_uv([2.2]))

# --- muro bajo de piedras redondeadas al pie de las lomas
muro = Acc()
muro_skip = set(bridge_idx) | set(range(TUN - 8, TUN + 45)) | set(range(RIB - 8, RIB + 32)) | set(range(EXT_INSERT_AFTER - 5, EXT_INSERT_AFTER + 7)) | set(range(N - 18, N)) | set(range(0, 18))
for i in range(0, N, 2):
    if i in muro_skip: continue
    yaw = math.atan2(T[i, 1], T[i, 0])
    for sd in (-1, 1):
        found = None
        for off in (20.0, 22.5, 25.0, 27.5):
            p = S[i, :2] + Nrm[i]*off*sd
            if abs(p[0]) > 340 or abs(p[1]) > 228: continue
            ground = th(p[0], p[1]); rise = ground - S[i, 2]
            if .35 <= rise <= 10.5:
                found = (p, ground); break
        if found is None: continue
        p, ground = found
        sx = rs.uniform(2.45, 2.9); sy = rs.uniform(1.15, 1.5); sz = rs.uniform(1.05, 1.45)
        muro.add(*SPH_M, 0, LRS((p[0], p[1], ground + sz*.52), (0, 0, yaw), (sx, sy, sz)))

# --- vegetacion, rocas, huevos gigantes, fosiles, flores, carteles
trunk = Acc(); leaf = Acc(); leaf2 = Acc(); rock = Acc(); rockg = Acc(); egg = Acc(); spot = Acc(); bones = Acc(); hole = Acc(); wat = Acc(); lavA = Acc(); humo = Acc()
fl = [Acc() for _ in range(4)]; cart = Acc(); flec = Acc()
def keep_away(x, y, dmin):
    # La expansion se construye sobre una zona que ya tenia vegetacion. Mantener
    # libres sus hombros antes de colocar arboles/rocas para que ningun proxy
    # invada el nuevo volumen de circulacion. La pista original no se modifica.
    d = np.hypot(S[:, 0] - x, S[:, 1] - y).min()
    dext = np.hypot(EXT_XY[:, 0] - x, EXT_XY[:, 1] - y).min()
    tun = np.hypot(S[(TUN + 18) % N, 0] - x, S[(TUN + 18) % N, 1] - y)
    return d >= dmin and dext >= max(dmin, 14.0) and tun > 60 and np.hypot(x - CX[0], y - CX[1]) > 70
def flat_ok(x, y, lim=.92):
    j = int(np.clip((y - y0)/gs, 0, ny - 2)); i = int(np.clip((x - x0)/gs, 0, nx - 2)); return nz_[j, i] > lim
def in_lag(x, y, k=1.25): return any(math.hypot(x - l[0], y - l[1]) < l[2]*k for l in LAG)
XM, YM = 340, 228
def cicada(x, y, h, big=1.0):
    hh = rs.uniform(3, 5.5)*big; trunk.add(*g_frustum(.65*big, .45*big, hh, 7), 0, LRS((x, y, h - .2)))
    COLLIDERS.append({'t':'c','x':round(float(x),2),'z':round(float(y),2),'r':round(.68*big,2),'y':round(float(h+hh*.5),2),'h':round(float(hh*.5+.2),2)})
    for k in range(8):
        a = 2*math.pi*k/8 + rs.rand()*.4; leaf.add(*SPH_T, 0, LRS((x + math.cos(a)*1.9*big, y + math.sin(a)*1.9*big, h + hh + .4), (0, -.5, a), (2.3*big, .32*big, .12)))
    leaf2.add(*SPH_S, 0, LRS((x, y, h + hh + .5), (0, 0, 0), (.8*big, .8*big, .5*big)))
def roundtree(x, y, h):
    hh = rs.uniform(4, 7); trunk.add(*g_frustum(.8, .6, hh, 7), 0, LRS((x, y, h - .2)))
    COLLIDERS.append({'t':'c','x':round(float(x),2),'z':round(float(y),2),'r':.82,'y':round(float(h+hh*.5),2),'h':round(float(hh*.5+.2),2)})
    rr = rs.uniform(3.4, 5.0); leaf2.add(*SPH_L, 0, LRS((x, y, h + hh + rr*.6), (0, 0, 0), (rr, rr, rr*.85)))
    for q in range(rs.randint(3, 5)):
        a = rs.uniform(0, 6.28); r2 = rr*rs.uniform(.55, .8)
        (leaf if q % 2 else leaf2).add(*SPH_L, 0, LRS((x + math.cos(a)*rr*.75, y + math.sin(a)*rr*.75, h + hh + rr*rs.uniform(.5, 1.1)), (0, 0, 0), (r2, r2, r2*.8)))
def conifer(x, y, h):
    hh = rs.uniform(2, 3); sc = rs.uniform(.9, 1.5); trunk.add(*g_frustum(.7, .55, hh + 1, 7), 0, LRS((x, y, h - .2)))
    COLLIDERS.append({'t':'c','x':round(float(x),2),'z':round(float(y),2),'r':.72,'y':round(float(h+hh*.5),2),'h':round(float(hh*.5+.2),2)})
    for q in range(4):
        r0 = (4.6 - q*1.0)*sc; (leaf if q % 2 == 0 else leaf2).add(*g_frustum(r0, max(.25, r0 - 2.0*sc), 3.0*sc, 10, True, True), 0, LRS((x, y, h + hh + q*2.2*sc)))
placed = 0; tries = 0
while placed < 270 and tries < 12000:                   # arboles: la mitad cerca de la pista
    tries += 1
    if placed % 2 == 0:
        i = int(rs.randint(N)); p = S[i, :2] + Nrm[i]*rs.choice([-1, 1])*rs.uniform(15, 58); x, y = p
    else: x = rs.uniform(-XM, XM); y = rs.uniform(-YM, YM)
    if abs(x) > XM or abs(y) > YM or not keep_away(x, y, 24.0) or in_lag(x, y) or not flat_ok(x, y, .93): continue
    h = th(x, y)
    r_ = rs.rand()
    if r_ < .30: cicada(x, y, h, rs.uniform(.9, 1.4))
    elif r_ < .50: conifer(x, y, h)
    else: roundtree(x, y, h)
    placed += 1
for k in range(420):          # helechos
    x = rs.uniform(-XM, XM); y = rs.uniform(-YM, YM)
    if rs.rand() < .6:
        i = int(rs.randint(N)); p = S[i, :2] + Nrm[i]*rs.choice([-1, 1])*rs.uniform(12.5, 40); x, y = p
    if abs(x) > XM or abs(y) > YM or not keep_away(x, y, 12.2) or in_lag(x, y) or not flat_ok(x, y, .9): continue
    h = th(x, y)
    for b in range(7):
        a = 2*math.pi*b/7 + rs.rand()*.3; leaf2.add(*SPH_T, 0, LRS((x + math.cos(a)*1.2, y + math.sin(a)*1.2, h + .75), (0, -.7, a), (1.8, .3, .1)))
for k in range(130):          # rocas
    x = rs.uniform(-XM, XM); y = rs.uniform(-YM, YM)
    if rs.rand() < .5:
        i = int(rs.randint(N)); p = S[i, :2] + Nrm[i]*rs.choice([-1, 1])*rs.uniform(12.6, 45); x, y = p
    if abs(x) > XM or abs(y) > YM or not keep_away(x, y, 20.0) or in_lag(x, y, 1.0) or not flat_ok(x, y, .96): continue
    rr = rs.uniform(.8, 3.0); (rock if rs.rand() < .6 else rockg).add(*SPH_M, 0, LRS((x, y, th(x, y) + rr*.12), (0, 0, rs.rand()*3), (rr*1.2, rr, rr*.7)))
    COLLIDERS.append({'t':'c','x':round(float(x),2),'z':round(float(y),2),'r':round(float(rr*1.2),2),'y':round(float(th(x,y)+rr*.12),2),'h':round(float(rr*.7),2)})
for k in range(900):          # flores de colores
    i = int(rs.randint(N)); p = S[i, :2] + Nrm[i]*rs.choice([-1, 1])*rs.uniform(11.6, 34); x, y = p
    if abs(x) > XM or abs(y) > YM or not keep_away(x, y, 11.4) or in_lag(x, y) or not flat_ok(x, y, .95): continue
    q = int(rs.randint(4))
    for _ in range(int(rs.randint(2, 5))):
        # Cada flor recibe la altura interpolada de su propia coordenada XY;
        # reutilizar la altura del centro del grupo las dejaba flotando en laderas.
        fx = x + rs.uniform(-1.4, 1.4); fy = y + rs.uniform(-1.4, 1.4)
        fl[q].add(*SPH_T, 0, LRS((fx, fy, th(fx, fy) + .35), (0, 0, 0), (.45, .45, .3)))
placed = 0; tries = 0
while placed < 10 and tries < 5000:                     # huevos gigantes sobre los cerros
    tries += 1; i = int(rs.randint(N)); sd = 1 if placed % 2 else -1; p = S[i, :2] + Nrm[i]*sd*rs.uniform(34, 56)
    if not keep_away(p[0], p[1], 30) or in_lag(p[0], p[1]) or th(p[0], p[1]) - S[i, 2] < 10 or not flat_ok(p[0], p[1], .975): continue
    sz = rs.uniform(6, 10); h = th(p[0], p[1]); egg.add(*g_sphere(20, 12), 0, LRS((p[0], p[1], h + sz*.62), (0, 0, 0), (sz*.8, sz*.8, sz*1.05)))
    placed += 1
# femures gigantes tirados junto a la pista
placed = 0; tries = 0
while placed < 9 and tries < 4000:
    tries += 1; i = int(rs.randint(N)); p = S[i, :2] + Nrm[i]*rs.choice([-1, 1])*rs.uniform(16, 30)
    if not keep_away(p[0], p[1], 15) or in_lag(p[0], p[1]) or not flat_ok(p[0], p[1], .95) or abs(p[0]) > XM or abs(p[1]) > YM: continue
    ang = rs.rand()*6.28; hd = np.array([math.cos(ang), math.sin(ang)])*7.5; h = th(p[0], p[1]) + 1.3; c3 = np.r_[p, h]
    a3 = c3 - np.r_[hd, 0]; b3 = c3 + np.r_[hd, 0]
    between(bones, a3, b3, 1.0, 1.0, 0, 8)
    for e, sgn in ((a3, -1), (b3, 1)):
        bones.add(*SPH, 0, LRS(e, (0, 0, 0), (1.9, 1.9, 1.9)))
        side = np.r_[-hd[1], hd[0]]/np.linalg.norm(hd); bones.add(*SPH, 0, LRS(e + np.r_[side[:2], 0]*1.2, (0, 0, 0), (1.5, 1.5, 1.5))); bones.add(*SPH, 0, LRS(e - np.r_[side[:2], 0]*1.2, (0, 0, 0), (1.5, 1.5, 1.5)))
    placed += 1
# calavera gigante sobre un cerro cerca de la salida
def skull(pos, yaw, k):
    Mw = np.array(Matrix.LocRotScale(Vector(pos), Euler((0, 0, yaw), 'XYZ'), Vector((k, k, k)))); T = lambda p: (Mw @ np.r_[p, 1.0])[:3]
    bones.add(*SPH, 0, Mw @ LRS((0, 0, 0), (0, 0, 0), (7, 5.6, 5.4)))
    between(bones, T((5, 0, -1.2)), T((17.5, 0, -1.7)), 4.3*k, 2.9*k, 0, 10)
    between(bones, T((4.5, 0, -4.6)), T((16, 0, -4.4)), 2.3*k, 1.7*k, 0, 8)
    bones.add(*SPH, 0, Mw @ LRS((17.6, 0, -1.7), (0, 0, 0), (3.0, 3.0, 2.3)))
    for q in range(10):
        x = 8 + q*1.05
        for sd in (-1, 1):
            v, f = g_frustum(.62, .05, 2.0, 6); bones.add(v, f, 0, Mw @ LRS((x, sd*2.6, -3.0), (math.pi, 0, 0), (1, 1, 1)))
    for q in range(8):
        x = 7 + q*1.1
        for sd in (-1, 1):
            v, f = g_frustum(.5, .05, 1.6, 6); bones.add(v, f, 0, Mw @ LRS((x, sd*1.7, -3.4), (0, 0, 0), (1, 1, 1)))
    for sd in (-1, 1):
        hole.add(*SPH, 0, Mw @ LRS((3.6, sd*4.4, 2.2), (0, 0, 0), (1.9, .9, 1.9))); hole.add(*SPH, 0, Mw @ LRS((17.3, sd*1.2, -.2), (0, 0, 0), (.6, .5, .5)))
best = None
for i in range(8, 200, 2):
    for sd in (-1, 1):
        for off in (40, 50, 60):
            p = S[i, :2] + Nrm[i]*sd*off
            if abs(p[0]) > XM or abs(p[1]) > YM or in_lag(p[0], p[1]) or not flat_ok(p[0], p[1], .95): continue
            if np.hypot(S[:, 0] - p[0], S[:, 1] - p[1]).min() < 32: continue
            sc_ = th(p[0], p[1]) - S[i, 2]
            if sc_ > 8 and (best is None or sc_ > best[0]): best = (sc_, i, sd, p)
if best:
    _, i, sd, p = best; yaw = math.atan2(-sd*Nrm[i][1], -sd*Nrm[i][0]); skull((p[0], p[1], th(p[0], p[1]) + 6.2), yaw + .25, 1.35)
    print('calavera en muestra', best[1], 'altura relativa', round(best[0], 1))
_ir = (RIB + 27) % N; _pr = S[_ir, :2] + Nrm[_ir]*27; skull((_pr[0], _pr[1], th(_pr[0], _pr[1]) + 5.0), math.atan2(-T[_ir, 1], -T[_ir, 0]) + .35, 1.05)
# carteles de curva
sc2 = np.zeros(N)
for i in range(N):
    j = (i + 12) % N; sc2[i] = T[i, 0]*T[j, 1] - T[i, 1]*T[j, 0]
sg_idx = []; nsg = 0
for i in np.argsort(-np.abs(sc2)):
    i = int(i)
    if abs(sc2[i]) < .28 or nsg >= 14: break
    if dist_cross[i] < 100 or min(abs(i - EXT_INSERT_AFTER), N - abs(i - EXT_INSERT_AFTER)) < 30 or any(min(abs(i - q), N - abs(i - q)) < 36 for q in sg_idx): continue
    if i in range(TUN - 30, TUN + 45) or i in range(RIB - 15, RIB + 40) or i < 20 or i > N - 25: continue
    sg_idx.append(int(i)); nsg += 1; dsg = 1 if sc2[i] > 0 else -1; yaw = math.atan2(T[i, 1], T[i, 0]); Lft = np.array([-T[i, 1], T[i, 0]])
    base = S[i, :2] - Lft*dsg*13.2; z0 = S[i, 2]
    Mw = LRS((base[0], base[1], z0), (0, 0, yaw), (1, 1, 1)); T3 = lambda p, Mw=Mw: (Mw @ np.r_[p, 1.0])[:3]
    cart.add(*BOX, 0, Mw @ LRS((0, 0, 1.7), (0, 0, 0), (.3, .3, 3.4))); cart.add(*BOX, 0, Mw @ LRS((0, 0, 4.2), (0, 0, 0), (.25, 4.0, 2.5)))
    for sg in (-1, 1):
        between(flec, T3((-.22, -dsg*1.0, 4.2 + sg*1.0)), T3((-.22, dsg*.95, 4.2)), .2, .2, 0, 6)
# --- volcan, lagunas, agua
def volcano(cx, cy, base_r, top_r, hgt, z0):
    v, f = g_frustum(base_r, top_r, hgt, 20, True, False); vol.add(v, f, 0, LRS((cx, cy, z0)))
    for k in range(3): v, f = g_frustum(base_r*(1 - .1*k) + 28, base_r*(1 - .1*k) - 4, 40 - 6*k, 20, False, False); vol.add(v, f, 0, LRS((cx, cy, z0 - 4 + k*3)))
    lavA.add(*g_frustum(top_r*.9, top_r*.82, 3, 20), 0, LRS((cx, cy, z0 + hgt - 3.5)))
    for k in range(6): humo.add(*g_sphere(10, 6), 0, LRS((cx + 8*k, cy - 3*k, z0 + hgt + 20 + k*26), (0, 0, 0), (20 + 8*k, 20 + 8*k, 15 + 6*k)))
vol = Acc()
for l in LAG:
    pass
# --- montanas redondeadas y suelo lejano
mt = Acc(); mw = Acc(); sn = Acc(); RX, RY = 700, 560; vk = 4
def peak(x, y, s_, hz, z0):
    mw.add(*g_sphere(30, 16), 0, LRS((x, y, z0 - hz*.05), (0, 0, 0), (s_*1.25, s_*1.25, hz*.5)))
for k in range(16):
    a = 2*math.pi*k/16 + .12; s_ = rs.uniform(120, 170); hz = rs.uniform(230, 340); x, y = math.cos(a)*RX, math.sin(a)*RY
    if k == vk: volcano(x, y, 150, 34, 230, zfloor - 6); continue
    peak(x, y, s_, hz, zfloor - 20)
    if k % 4 == 0: sn.add(*g_sphere(24, 12), 0, LRS((x, y, zfloor - 20 + hz*.30), (0, 0, 0), (.62*s_, .62*s_, .20*hz)))
for k in range(10):    # segunda fila de cerros lejanos
    a = 2*math.pi*k/10 + .5; s_ = rs.uniform(160, 230); hz = rs.uniform(220, 320); x, y = math.cos(a)*RX*1.5, math.sin(a)*RY*1.5
    peak(x, y, s_, hz, zfloor - 30)
fl_ = Acc(); fl_.add([(-2500, -2500, zfloor - 3), (2500, -2500, zfloor - 3), (2500, 2500, zfloor - 3), (-2500, 2500, zfloor - 3)], [(0, 1, 2, 3)], 0)

U = tri_uv
props = []
for nm, acc, mt_, sz in (('muro', muro, 'muro_piedra', 4.0), ('troncos', trunk, 'tronco', 2.0), ('hojas', leaf, 'hoja', 4.0), ('hojas2', leaf2, 'hoja2', 4.0), ('rocas', rock, 'roca', 5.0), ('rocas_g', rockg, 'roca_g', 4.0), ('huevos', egg, 'huevo', 6.0),
                         ('huesos', bones, 'hueso', 3.5), ('huecos', hole, 'hueco', 4), ('agua', wat, 'agua', 20), ('lava', lavA, 'lava', 20), ('humo', humo, 'humo', 20), ('volcan', vol, 'volcan', 90),
                         ('cartel', cart, 'cartel', 4), ('flecha', flec, 'flecha', 4), ('flores1', fl[0], 'flor1', 4), ('flores2', fl[1], 'flor2', 4), ('flores3', fl[2], 'flor3', 4), ('flores4', fl[3], 'flor4', 4), ('manchas', spot, 'mancha', 4)):
    if acc.V: props.append(acc.build(nm, [MAT[mt_]], uvf=U([sz])))
mon = [mw.build('montanas2', [MAT['monte_b']], uvf=U([70])), sn.build('nieve', [MAT['nieve']])]
fl_obj = fl_.build('suelo', [MAT['suelo']])


# ------------------------------------------------------------------ luz y sombras COCINADAS en colores de vertice (el juego no calcula nada)
SUN = np.array([-.35, -.45, 1.0]); SUN /= np.linalg.norm(SUN)
AMBC = np.array([.80, .84, .97]); SUNC = np.array([.62, .54, .34])
def bil(A, x, y):
    fx = np.clip((x - x0)/gs, 0, nx - 1.001); fy = np.clip((y - y0)/gs, 0, ny - 1.001); i = fx.astype(int); j = fy.astype(int); u = fx - i; v = fy - j
    return A[j, i]*(1 - u)*(1 - v) + A[j, i + 1]*u*(1 - v) + A[j + 1, i]*(1 - u)*v + A[j + 1, i + 1]*u*v
hd = SUN[:2]/np.hypot(*SUN[:2]); rise = SUN[2]/np.hypot(*SUN[:2]); SHG = np.ones_like(H)
for t in range(1, 40):
    d = t*4.5; SHG = np.minimum(SHG, np.where(bil(H, GX + hd[0]*d, GY + hd[1]*d) > H + rise*d + .6, 0., 1.))
for _ in range(3): SHG = blur(SHG)
Hb = H.copy()
for _ in range(10): Hb = blur(Hb)
AOG = np.clip(1 + (H - Hb)*.07, .70, 1.06)
NOBAKE = ('agua', 'lava', 'humo', 'suelo', 'nieve', 'manchas')
def bake(o):
    me = o.data; nv = len(me.vertices); P = np.zeros(nv*3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    if o.name in ('tunel', 'faldon'): C = np.ones((nv, 3))*.97
    else:
        nr = np.zeros(nv*3); me.vertex_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)
        sh = .5 + .5*bil(SHG, P[:, 0], P[:, 1]); ao = bil(AOG, P[:, 0], P[:, 1])
        if o.name in ('pista', 'pista_extension', 'pista_inferior', 'pista_extension_inferior', 'arcen', 'arcen_extension', 'faldon', 'faldon_extension', 'puente'): ao = np.ones(nv); sh = .85 + .15*sh
        if o.name not in ('terreno', 'pista', 'pista_extension', 'pista_inferior', 'pista_extension_inferior', 'arcen', 'arcen_extension', 'faldon', 'faldon_extension', 'montanas', 'montanas2', 'volcan'):
            ao = ao*(.72 + .28*np.clip((P[:, 2] - bil(H, P[:, 0], P[:, 1]))/4.0, 0, 1))
        if o.name in ('montanas', 'montanas2', 'volcan'): sh = np.ones(nv); ao = np.ones(nv)
        lam = np.clip(nr @ SUN, 0, 1); hem = .84 + .16*(nr[:, 2]*.5 + .5)
        if o.name in ('pista', 'pista_extension'):
            # La calzada usa únicamente el albedo de su textura. No hornear
            # iluminación por vértice: produciría bandas/variaciones de tono
            # adicionales que cambian al mezclarse con la luz dinámica del juego.
            C = np.ones((nv, 3), dtype=np.float32)
        else:
            C = AMBC[None]*(hem*ao)[:, None] + SUNC[None]*(lam*sh)[:, None]
            if o.name.split('.')[0] not in ('terreno', 'arcen', 'montanas', 'montanas2', 'volcan', 'pista', 'faldon', 'tunel'):
                Hh = SUN + np.array([0., -.35, 1.]); Hh /= np.linalg.norm(Hh)
                spec = np.clip(nr @ Hh, 0, 1)**20*sh
                rim = np.clip(1 - nr[:, 2], 0, 1)**2*.10
                C = C*1.06 + (.34*spec + rim)[:, None]*np.array([1., .98, .92])[None]
            _lum = C.mean(1, keepdims=True); C = _lum + (C - _lum)*1.28
    rgba = np.ones((nv, 4), np.float32); rgba[:, :3] = np.clip(C, 0, 1)
    at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', rgba.ravel()); me.color_attributes.active_color = at
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.split('.')[0] not in NOBAKE: bake(o)

# ------------------------------------------------------------------ trocear objetos grandes en celdas (el celular solo dibuja lo que ve)
import bmesh
def chunk(o, cell=90.0):
    me = o.data; n = len(me.polygons)
    if n < 2000: return
    C = np.zeros(n*3); me.polygons.foreach_get('center', C); C = C.reshape(-1, 3)
    key = (np.floor(C[:, 0]/cell)*1000 + np.floor(C[:, 1]/cell)).astype(np.int64); ks = np.unique(key)
    if len(ks) < 2: return
    def keep_only(ob, k):
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table(); bm.faces.index_update()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if key[f.index] != k], context='FACES')
        # Eliminar vértices huérfanos: si se conservan, cada fragmento hereda los límites
        # de la malla completa y el frustum culling muestra/oculta sectores de golpe.
        loose = [v for v in bm.verts if not v.link_faces]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob.data.calc_loop_triangles()
        _c = ob.data.color_attributes.get('Col')
        if _c is not None: ob.data.color_attributes.active_color = _c; ob.data.color_attributes.render_color_index = list(ob.data.color_attributes).index(_c)
    base = o.name
    for i, k in enumerate(ks[1:]):
        nw = o.copy(); nw.data = o.data.copy(); nw.name = '%s.c%d' % (base, i + 1); o.users_collection[0].objects.link(nw); keep_only(nw, k)
    keep_only(o, ks[0]); print('chunk', base, len(ks), 'celdas')
for _o in list(bpy.data.objects):
    if _o.type == 'MESH' and _o.name.split('.')[0] in ('terreno', 'pista', 'pista_extension', 'pista_inferior', 'pista_extension_inferior', 'arcen', 'arcen_extension', 'faldon', 'faldon_extension', 'puente', 'tunel', 'costillas', 'hojas', 'hojas2', 'cercas', 'cercas_extension', 'soportes_extension', 'muro', 'troncos', 'rocas', 'rocas_g', 'montanas', 'montanas2', 'volcan'): chunk(_o)

# ------------------------------------------------------------------ exportar (antes de agregar luces y camaras)
os.makedirs(outdir('assets', 'tracks'), exist_ok=True)
export_glb('mundo_' + ID)
def bab(p): return [round(float(p[0]), 2), round(float(p[2]), 2), round(float(p[1]), 2)]   # Blender (x,y,z) -> Babylon (x,z,y)
def base_points_checksum(points):
    payload = ';'.join(','.join('%.2f' % float(v) for v in bab(p)) for p in points)
    h = 2166136261
    for b in payload.encode('utf-8'): h = ((h ^ b) * 16777619) & 0xffffffff
    return '%08x' % h

def route_index(i): return int(i if i <= EXT_INSERT_AFTER else i + EXT_COUNT - 1)
data = {'id': ID, 'halfWidth': HALF, 'spacing': DS, 'pts': [bab(p) for p in EXT_ROUTE_POINTS], 'originalPoints': N,
        'expectedPoints': len(EXT_ROUTE_POINTS), 'basePointsChecksum': base_points_checksum(S), 'extension': EXT_META,
        'colliders': COLLIDERS, 'tunnel': [route_index(TUN), route_index(TUN + 36)], 'ribs': [route_index(RIB), route_index(RIB + 24)],
        'bridge': [route_index(int(bridge_idx[0])), route_index(int(bridge_idx[-1]))] if bridge_idx else None, 'cross': [round(float(CX[0]), 1), round(float(CX[1]), 1)], 'crossingClearance': round(CROSSING_CLEARANCE, 2)}
with open(os.path.join(outdir('assets', 'tracks'), ID + '.json'), 'w') as f: json.dump(data, f, separators=(',', ':'))

# ------------------------------------------------------------------ vistas previas
sc = bpy.context.scene
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (1, .78, .86, 1); bg.inputs['Strength'].default_value = .9
L = bpy.data.lights.new('sol', 'SUN'); L.energy = 2.4; L.angle = .15; lo = bpy.data.objects.new('sol', L); lo.rotation_euler = (math.radians(48), math.radians(8), math.radians(-35)); sc.collection.objects.link(lo)
def cam(name, loc, tgt, lens=28):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = 6000; o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); o.location = loc
    t = bpy.data.objects.new(name + 't', None); t.location = tgt; sc.collection.objects.link(t)
    k = o.constraints.new('TRACK_TO'); k.target = t; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'; return o
PREV = outdir('assets', 'models', 'preview')
def shot(name, c, w=800, h=450):
    sc.camera = c; render(sc, os.path.join(PREV, name + '.png'), w, h, 32, False)
def ahead(i, back, up, fwd):
    p = S[(i - back) % N]; q = S[(i + fwd) % N]; return (p[0], p[1], p[2] + up), (q[0], q[1], q[2] + 2)
loc, tg = ahead(0, 10, 4.2, 40); shot('mundo_toqui_salida', cam('c1', loc, tg))
if bridge_idx:
    # La toma debe apuntar al tramo realmente elevado, no al nivel inferior más cercano al cruce.
    j = (int(bridge_idx[0]) + int(bridge_idx[-1])) // 2
    loc, tg = ahead(j, 28, 8.0, 24); shot('mundo_toqui_puente', cam('c2', loc, tg, 26))
loc, tg = ahead(TUN, 24, 4.0, 30); shot('mundo_toqui_tunel', cam('c3', loc, tg))
loc, tg = ahead(RIB, 24, 4.0, 30); shot('mundo_toqui_costillas', cam('c4', loc, tg))
shot('mundo_toqui_aerea', cam('c5', (0, -900, 800), (0, 20, 15), 30), 960, 540)
# Vistas laterales para comprobar las dos rampas de salto y el desnivel.
for _n, _local, _cam in (('mundo_toqui_expansion_salto', EXT_JUMP_LOCALS[0], 'c9'), ('mundo_toqui_expansion_salto2', EXT_JUMP_LOCALS[1], 'c11')):
    _jp = EXT_POINTS[_local]; _jt = EXT_TANGENT[_local]; _jn = EXT_NORMAL[_local]
    shot(_n, cam(_cam, (_jp[0]+_jn[0]*48, _jp[1]+_jn[1]*48, _jp[2]+9), (_jp[0]+_jt[0]*12, _jp[1]+_jt[1]*12, _jp[2]+1), 38))
_mp = EXT_POINTS[EXT_COUNT//2]; _mt = EXT_TANGENT[EXT_COUNT//2]
shot('mundo_toqui_expansion_loma', cam('c10', (_mp[0]-_mt[0]*52, _mp[1]-_mt[1]*52-36, _mp[2]+32), (_mp[0], _mp[1], _mp[2]+1), 25))

if best:
    pp = best[3]; ys = math.atan2(-best[2]*Nrm[best[1]][1], -best[2]*Nrm[best[1]][0]) + .25
    shot('mundo_toqui_calavera', cam('c6', (pp[0] + math.cos(ys)*62 - math.sin(ys)*20, pp[1] + math.sin(ys)*62 + math.cos(ys)*20, th(pp[0], pp[1]) + 22), (pp[0], pp[1], th(pp[0], pp[1]) + 8), 30))
vx, vy = math.cos(2*math.pi*vk/16 + .12)*RX, math.sin(2*math.pi*vk/16 + .12)*RY
shot('mundo_toqui_volcan', cam('c7', (vx*.25, vy*.25 - 80, zfloor + 60), (vx, vy, zfloor + 150), 24))
if LAG: shot('mundo_toqui_laguna', cam('c8', (LAG[0][0] + 70, LAG[0][1] - 90, LAG[0][3] + 30), (LAG[0][0], LAG[0][1], LAG[0][3]), 30))
