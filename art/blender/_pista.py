"""Molde de pista: trazado, saltos, vuelo, terreno y utileria de cada mundo.
ruta() es solo numpy (se puede probar sin Blender); construir() modela y exporta con Blender.
Coordenadas: x, y en planta y h = altura. En el juego: (x, h, y)."""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _tex as TX

DS = 3.0          # metros entre puntos de la linea central
HALF = 9.6        # semiancho de la calzada
RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

def _catmull(P, n=60):
    out = []
    m = len(P)
    for i in range(m):
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for k in range(n):
            t = k/n; t2 = t*t; t3 = t2*t
            out.append(.5*((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t2 + (-p0 + 3*p1 - 3*p2 + p3)*t3))
    return np.array(out)

def _remuestrear(Q, ds):
    C = np.vstack([Q, Q[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(C[:, :2], axis=0).T))]
    m = int(round(d[-1]/ds)); s = np.linspace(0, d[-1], m, endpoint=False)
    return np.stack([np.interp(s, d, C[:, k]) for k in range(3)], 1), d[-1]

def ruta(cfg):
    P = np.array(cfg['puntos'], float)
    Q = _catmull(P)
    C = np.vstack([Q, Q[:1]]); largo = np.hypot(*np.diff(C[:, :2], axis=0).T).sum()
    Q[:, :2] *= cfg['largo']/largo
    S, largo = _remuestrear(Q, DS); N = len(S)
    T = np.roll(S[:, :2], -1, 0) - np.roll(S[:, :2], 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    R = np.c_[T[:, 1], -T[:, 0]]   # normal a la derecha (igual que en el juego)
    def idx(f): return int(round(f*N)) % N
    # vuelo: la pista se corta entre a y b; el juego vuela por encima
    vuelos = []
    hueco = np.zeros(N, bool)
    for a_f, metros, arco in cfg.get('vuelos', []):
        a = idx(a_f); b = a + int(round(metros/DS))
        for i in range(a + 1, b):
            hueco[i % N] = True
        h0, h1 = S[a, 2], S[b % N, 2]
        for i in range(a + 1, b):   # la ruta cae al fondo del barranco mientras se vuela
            S[i % N, 2] = min(h0, h1) - cfg.get('hondo', 12)
        vuelos.append([a, b % N, arco])
    return dict(S=S, T=T, R=R, N=N, largo=largo, hueco=hueco, vuelos=vuelos,
                saltos=[idx(f) for f in cfg.get('saltos', [])], idx=idx)

def revisar(cfg, r):
    """falla si dos tramos de la pista quedan demasiado juntos"""
    S, N = r['S'], r['N']
    D = np.hypot(S[:, None, 0] - S[None, :, 0], S[:, None, 1] - S[None, :, 1])
    ix = np.abs(np.arange(N)[:, None] - np.arange(N)[None, :]); ix = np.minimum(ix, N - ix)
    D[ix < 40] = 1e9
    m = D.min()
    if m < 34:
        i, j = np.unravel_index(D.argmin(), D.shape)
        raise RuntimeError('tramos demasiado juntos: %.1f m entre %d y %d' % (m, i, j))
    return m

def terreno_fn(cfg, r):
    """altura del terreno: pegado a la pista cerca y lomas suaves lejos"""
    S, hueco = r['S'], r['hueco']
    ok = S[~hueco]
    rs = np.random.RandomState(cfg['semilla'])
    fases = rs.rand(6)*6.28
    def lomas(x, y):
        return (7*np.sin(x*.017 + fases[0])*np.sin(y*.013 + fases[1]) + 4*np.sin(x*.041 + y*.023 + fases[2])
                + 2*np.sin(x*.083 - y*.071 + fases[3]))
    base = cfg.get('suelo', 0.0)
    def h(x, y):
        x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
        out = np.empty(len(x)); dist = np.empty(len(x))
        for a in range(0, len(x), 4000):
            dx = x[a:a+4000, None] - ok[None, :, 0]; dy = y[a:a+4000, None] - ok[None, :, 1]
            d = np.sqrt(dx*dx + dy*dy); j = d.argmin(1); dm = d[np.arange(len(j)), j]
            w = 1/(1 + (d/28.0)**4); hr = (w*ok[None, :, 2]).sum(1)/w.sum(1)   # altura suavizada de la pista
            near = ok[j, 2]
            hroad = np.where(dm < 16, near, near + (hr - near)*np.clip((dm - 16)/30, 0, 1))
            lejos = base + lomas(x[a:a+4000], y[a:a+4000]) + 30*np.clip((dm - 90)/140, 0, 1)
            t = np.clip((dm - 15)/55, 0, 1); t = t*t*(3 - 2*t)
            val = (hroad - .35)*(1 - t) + np.maximum(lejos, base - 6)*t
            for va, vb, _ in r['vuelos']:   # barranco bajo el vuelo
                g = S[[(va + 1 + k) % r['N'] for k in range(1, (vb - va) % r['N'] - 2)]]
                gx = x[a:a+4000, None] - g[None, :, 0]; gy_ = y[a:a+4000, None] - g[None, :, 1]
                gd = np.sqrt(gx*gx + gy_*gy_); k = gd.argmin(1); gm = gd[np.arange(len(k)), k]
                piso = g[k, 2] - 3
                hondo = piso + 60*np.clip((gm - 48)/55, 0, 1)
                val = np.where(gm <= dm + 2, np.minimum(val, hondo), val)
            out[a:a+4000] = val
            dist[a:a+4000] = dm
        return out, dist
    return h

def utileria(cfg, r, h):
    """posiciones de los modelos del kit: {nombre: [[x, altura, y, giro, escala]]}"""
    S, T, R, N, hueco = r['S'], r['T'], r['R'], r['N'], r['hueco']
    rs = np.random.RandomState(cfg['semilla'] + 1)
    out = {}
    puestos = []
    def pon(nom, x, y, giro, esc, hundir=.15, sep=3.0):
        hh, d = h(x, y)
        if d[0] < HALF + 2.5 + sep*.5:
            return False
        for px, py, pr in puestos:
            if (px - x)**2 + (py - y)**2 < (pr + sep*.5)**2:
                return False
        puestos.append((x, y, sep*.5))
        out.setdefault(nom, []).append([round(float(x), 1), round(float(hh[0] - hundir), 2), round(float(y), 1), round(float(giro), 2), round(float(esc), 2)])
        return True
    for nom, cada, dmin, dmax, emin, emax, sep in cfg['orillas']:
        paso = max(1, int(cada/DS))
        for i in range(int(rs.randint(paso)), N, paso):
            if hueco[i]:
                continue
            lado = 1 if rs.rand() < .5 else -1
            off = lado*rs.uniform(dmin, dmax)
            pon(nom, S[i, 0] + R[i, 0]*off, S[i, 1] + R[i, 1]*off, rs.rand()*6.28, rs.uniform(emin, emax), sep=sep)
    lo = S[:, :2].min(0); hi = S[:, :2].max(0); c = (lo + hi)/2; rad = np.linalg.norm(hi - lo)/2
    for nom, n, fuera, emin, emax in cfg.get('lejos', []):
        for k in range(n):
            a = k*6.283/n + rs.uniform(-.2, .2)
            x = c[0] + math.cos(a)*(rad + fuera); y = c[1] + math.sin(a)*(rad + fuera)
            out.setdefault(nom, []).append([round(float(x), 1), -4.0, round(float(y), 1), round(float(rs.rand()*6.28), 2), round(float(rs.uniform(emin, emax)), 2)])
    return out

def datos(cfg, r, props):
    S, T, R, N, hueco, idx = r['S'], r['T'], r['R'], r['N'], r['hueco'], r['idx']
    def bab(p): return [round(float(p[0]), 2), round(float(p[2]), 2), round(float(p[1]), 2)]
    prohibido = hueco.copy()
    for a, b, _ in r['vuelos']:
        for k in range(-8, 6):
            prohibido[(a + k) % N] = True; prohibido[(b + k) % N] = True
    def libre(i):
        while prohibido[i % N]:
            i += 1
        return i % N
    pads = [libre(idx((k + .5)/10)) for k in range(10)]
    cajas = [libre(idx((k + .3)/8)) for k in range(8)]
    amb = []
    for q in range(20):
        i0 = idx((q + .7)/20); lat = [-4.5, 0, 4.5][q % 3]
        for j in range(5):
            i = (i0 + j*2) % N
            if not prohibido[i]:
                p = S[i]; amb.append([round(float(p[0] + R[i, 0]*lat), 2), round(float(p[2] + .9), 2), round(float(p[1] + R[i, 1]*lat), 2)])
    for a, b, arco in r['vuelos']:   # ambar en el aire, sobre la trayectoria del vuelo
        n = (b - a) % N
        for k in range(1, 8):
            u = k/8; i = (a + int(u*n)) % N; lat = 3.5*math.sin(u*6.283)
            alt = S[a, 2]*(1 - u) + S[b, 2]*u + arco*math.sin(math.pi*u)
            amb.append([round(float(S[i, 0] + R[i, 0]*lat), 2), round(float(alt + .9), 2), round(float(S[i, 1] + R[i, 1]*lat), 2)])
    tunel = [idx(cfg['tunel']), idx(cfg['tunel']) + int(48/DS)] if 'tunel' in cfg else None
    return dict(tunnel=tunel, id=cfg['id'], pista=1, unlit=1, halfWidth=HALF, spacing=DS, largo=round(float(r['largo'])),
                pts=[bab(p) for p in S], colliders=[], jumps=r['saltos'], glides=r['vuelos'],
                pads=pads, boxes=cajas, ambers=amb, kit=cfg['kit'], props=props)

def preparar(cfg):
    r = ruta(cfg); revisar(cfg, r)
    h = terreno_fn(cfg, r)
    return r, h, datos(cfg, r, utileria(cfg, r, h))

def suelo():
    """pasto suave: manchas pequenas y briznas, sin franjas que se repitan (el color lo pone el vertice)"""
    rs = np.random.RandomState(3)
    t = .80 + .28*TX.fbm(512, rs, 9, 3)
    img = np.repeat(t[..., None], 3, 2)
    for _ in range(2600):
        cx, cy = rs.randint(512), rs.randint(512)
        TX.ellipse(img, cx, cy, 2, 5, (1.05, 1.08, .9) if rs.rand() < .55 else (.68, .76, .62), .55)
    return np.clip(img*.92, 0, 1)

# ------------------------------------------------------------------ Blender
SOL = np.array([-.45, -.35, .82]); SOL /= np.linalg.norm(SOL)
def luz(n):
    """luz horneada: sol calido + cielo azulado"""
    n = np.asarray(n, float)
    d = np.clip(n @ SOL, 0, 1); up = np.clip(n[..., 2]*.5 + .5, 0, 1)
    return np.clip(.50 + .16*up[..., None] + .42*d[..., None]*np.array([1.06, 1.0, .9]) + (1 - d[..., None])*np.array([-.02, 0, .05]), 0, 1.1)

def construir(cfg):
    import bpy
    from mathutils import Vector
    from _lib import reset, export_glb, outdir, cam_look, render
    r, h, data = preparar(cfg)
    S, T, R, N, hueco = r['S'], r['T'], r['R'], r['N'], r['hueco']
    sc = reset()
    print('largo', r['largo'], 'puntos', N)

    def material(nombre, tex=None):
        m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        if tex is None:
            nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
        else:
            a = np.clip(tex, 0, 1); hh, ww, _ = a.shape
            im = bpy.data.images.new(nombre, ww, hh, alpha=False); px = np.ones((hh, ww, 4), np.float32); px[..., :3] = a
            im.pixels.foreach_set(px[::-1].ravel()); im.pack()
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
            mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1
            nt.links.new(t.outputs['Color'], mix.inputs['Color1']); nt.links.new(vc.outputs['Color'], mix.inputs['Color2'])
            nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 1
        return m

    def malla(nombre, V, F, C, m, UV=None, liso=True):
        """V vertices, F caras, C color por vertice (ya con luz), UV por vertice"""
        me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update()
        me.materials.append(m); me.polygons.foreach_set('use_smooth', [liso]*len(F))
        at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        rgba = np.ones((len(V), 4), np.float32); rgba[:, :3] = C
        at.data.foreach_set('color', rgba.ravel()); me.color_attributes.active_color = at
        if UV is not None:
            u = me.uv_layers.new(name='uv')
            lp = np.array([l.vertex_index for l in me.loops]); u.data.foreach_set('uv', np.asarray(UV, np.float32)[lp].ravel())
        o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o

    col = cfg['colores']
    rs = np.random.RandomState(cfg['semilla'] + 2)
    mpista = material('pista', TX.dirt_road(512, 2)*np.asarray(col['pista'])/np.array([.98, .88, .66]))
    msuelo = material('suelo', cfg['tex_suelo']())
    mroca = material('roca', TX.strata(512, 4, col['estratos'], 5, False))
    mliso = material('liso')

    s_acum = np.r_[0, np.cumsum(np.hypot(*np.diff(S[:, :2], axis=0).T))]
    tramos = [(i, min(i + 30, N)) for i in range(0, N, 30)]   # sectores de 90 m: solo se dibuja lo visible

    def cinta(nombre, a, b, perfil, m, tile_u=None, tile_v=None, color=None):
        """perfil: lista de (desplazamiento lateral, altura relativa)"""
        V = []; F = []; C = []; UV = []; k = len(perfil); filas = []
        for i in range(a, b + 1):
            j = i % N
            s = s_acum[i] if i < N else r['largo']
            fila = []
            for off, dz in perfil:
                p = (S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2] + dz)
                fila.append(len(V)); V.append(p)
                C.append(color(s, off, dz))
                UV.append((off/(tile_v or 12.0), s/(tile_u or 12.0)))
            filas.append(fila)
        for x in range(len(filas) - 1):
            if hueco[(a + x) % N] or hueco[(a + x + 1) % N]:
                continue
            for q in range(k - 1):
                F.append((filas[x][q], filas[x][q + 1], filas[x + 1][q + 1], filas[x + 1][q]))
        if F:
            malla(nombre, V, F, C, m, UV)

    rojo = np.array(col['bordillo']); blanco = np.array([.97, .95, .9])
    for n, (a, b) in enumerate(tramos):
        # calzada con huellas pintadas en los colores
        def cpista(s, off, dz):
            o = abs(off); k = 1.0
            if 2.0 < o < 3.6: k = .90          # huellas de ruedas
            elif o < 1.0: k = 1.04
            elif o > 7.6: k = .93
            return np.clip(k*(.97 + .03*math.sin(s*.11))*np.ones(3), 0, 1)
        cinta('pista%d' % n, a, b, [(-8.4, .02), (-6, .03), (-3.6, .04), (-2.0, .04), (-1.0, .05), (1.0, .05), (2.0, .04), (3.6, .04), (6, .03), (8.4, .02)], mpista, 10, 10, cpista)
        for lado in (-1, 1):
            def cbord(s, off, dz):
                return (rojo if int(s//4.0) % 2 else blanco)*(1.0 if dz > .2 else .88)
            perfil = [(8.4, .03), (8.9, .30), (9.5, .28), (10.0, .02)]
            cinta('borde%d_%d' % (n, lado > 0), a, b, [(o*lado, z) for o, z in (perfil if lado > 0 else perfil[::-1])], mliso, color=cbord)
            def carcen(s, off, dz):
                return np.array(col['arcen'])*(.96 + .08*math.sin(s*.23 + off))
            perfil = [(10.0, .02), (12.5, -.1), (14.5, -.45)]
            cinta('arcen%d_%d' % (n, lado > 0), a, b, [(o*lado, z) for o, z in (perfil if lado > 0 else perfil[::-1])], msuelo, 9, 9, carcen)
    # bajo la pista, en los bordes del barranco: paredes de roca
    for n, (a, b) in enumerate(r['vuelos'] and [(v[0], v[1]) for v in r['vuelos']]):
        for i in (a, b):
            V = []; C = []; UV = []; F = []
            prof = S[i, 2] - (min(S[a, 2], S[b, 2]) - cfg.get('hondo', 12)) + 2
            for k, off in enumerate(np.linspace(-14.5, 14.5, 9)):
                x = S[i, 0] + R[i, 0]*off; y = S[i, 1] + R[i, 1]*off
                for dz in (0.0, -prof):
                    V.append((x, y, S[i, 2] + dz - (.4 if dz == 0 else 0))); C.append(np.ones(3)*(.95 if dz == 0 else .7)); UV.append((off/14, dz/14))
            for k in range(8):
                F.append((2*k, 2*k + 1, 2*k + 3, 2*k + 2))
            malla('corte%d_%d' % (n, i), V, F, C, mroca, UV, False)

    # terreno
    lo = S[:, :2].min(0) - 190; hi = S[:, :2].max(0) + 190
    paso = 7.0
    xs = np.arange(lo[0], hi[0] + paso, paso); ys = np.arange(lo[1], hi[1] + paso, paso)
    X, Y = np.meshgrid(xs, ys)
    Z, D = h(X.ravel(), Y.ravel()); Z = Z.reshape(X.shape); D = D.reshape(X.shape)
    # nunca tapar la calzada: bajar las celdas que rozan la pista
    Z = np.where(D < 13, Z - .5, Z)
    gy, gx = np.gradient(Z, paso)
    Nn = np.dstack([-gx, -gy, np.ones_like(Z)]); Nn /= np.linalg.norm(Nn, axis=2)[..., None]
    L = luz(Nn)
    var = TX.pn(64, 7, 7, rs)
    def mancha(x, y): return .5 + .5*np.sin(x*.047 + 2.3*np.sin(y*.031))*np.sin(y*.039 + 1.7*np.sin(x*.023))
    M = mancha(X, Y)[..., None]
    Ct = (np.array(col['suelo1'])*(1 - M) + np.array(col['suelo2'])*M)*L
    Ct = np.where((D < 30)[..., None], Ct*.97, Ct)
    pend = 1 - Nn[..., 2]
    BL = 14   # celdas por sector
    ny, nx = Z.shape
    for by in range(0, ny - 1, BL):
        for bx in range(0, nx - 1, BL):
            for roca in (False, True):
                V = []; F = []; C = []; UV = []; ids = {}
                def v(j, i):
                    if (j, i) not in ids:
                        ids[(j, i)] = len(V); V.append((X[j, i], Y[j, i], Z[j, i]))
                        C.append(np.clip(L[j, i]*(.82 + .18*np.clip(Z[j, i]/25, 0, 1)), 0, 1) if roca else np.clip(Ct[j, i], 0, 1))
                        UV.append(((X[j, i] + Y[j, i])/22, Z[j, i]/14) if roca else (X[j, i]/14, Y[j, i]/14))
                    return ids[(j, i)]
                for j in range(by, min(by + BL, ny - 1)):
                    for i in range(bx, min(bx + BL, nx - 1)):
                        es = pend[j:j+2, i:i+2].max() > .22
                        if es == roca:
                            F.append((v(j, i), v(j, i + 1), v(j + 1, i + 1), v(j + 1, i)))
                if F:
                    malla('terreno%d_%d_%d' % (by, bx, roca), V, F, C, mroca if roca else msuelo, UV)

    # piedras redondas en la orilla exterior de las curvas y cercas en las rectas
    def icos():
        t = (1 + 5**.5)/2
        v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        v = [np.array(p, float)/np.linalg.norm(p) for p in v]
        cache = {}; f2 = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                p = v[a] + v[b]; cache[k] = len(v); v.append(p/np.linalg.norm(p))
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            f2 += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        return np.array(v), f2
    iv, iff = icos()
    def caja(c, ex, ey, ez, color, V, F, C):
        base = len(V)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    p = np.array(c) + ex*sx + ey*sy + ez*sz; V.append(p)
                    C.append(np.array(color)*(1.0 if sz > 0 else .68)*(1.0 if sx < 0 else .86))
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            F.append(tuple(base + i for i in q))
    ang = np.arctan2(T[:, 1], T[:, 0])
    curva = np.angle(np.exp(1j*(np.roll(ang, -5) - np.roll(ang, 5))))
    entunel = set()
    if 'tunel' in cfg:
        entunel = {(r['idx'](cfg['tunel']) + k) % N for k in range(int(48/DS))}
    for n, (a, b) in enumerate(tramos):
        V = []; F = []; C = []; cv = []; cf = []; cc = []
        for i in range(a, b):
            if hueco[i % N] or hueco[(i + 1) % N]:
                continue
            j = i % N
            if abs(curva[j]) > .34:
                lado = 1 if curva[j] > 0 else -1   # exterior de la curva
                for alto, esc in ((.5, 1.35), (1.7, .95)):
                    if alto > 1 and i % 2: continue
                    c = np.array([S[j, 0] + R[j, 0]*lado*(13.6 + alto*.4), S[j, 1] + R[j, 1]*lado*(13.6 + alto*.4), S[j, 2] + alto])
                    e = np.array([esc*rs.uniform(1.0, 1.35), esc*rs.uniform(1.0, 1.35), esc*rs.uniform(.75, 1.0)])
                    base = len(V); tono = np.array(col['piedra'])*rs.uniform(.9, 1.08)
                    for p in iv:
                        V.append(c + p*e*(1 + .12*math.sin(p[0]*5 + i) + .08*math.sin(p[1]*7)))
                        C.append(np.clip(tono*luz(p), 0, 1))
                    F += [tuple(base + k for k in f) for f in iff]
            if j not in entunel:
                for lado in (-1, 1):
                    off = lado*11.6
                    p0 = np.array([S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2]])
                    j1 = (j + 1) % N
                    p1 = np.array([S[j1, 0] + R[j1, 0]*off, S[j1, 1] + R[j1, 1]*off, S[j1, 2]])
                    d = p1 - p0; L2 = np.linalg.norm(d); d /= L2; lat = np.array([R[j, 0], R[j, 1], 0.]); up = np.array([0, 0, 1.])
                    madera = np.array(col['madera'])
                    if i % 2 == 0:
                        caja(p0 + up*.65, d*.2, lat*.2, up*.75, madera*.9, cv, cf, cc)
                    for alt in (.62, 1.15):
                        caja((p0 + p1)/2 + up*alt, d*(L2/2 + .12), lat*.11, up*.13, madera, cv, cf, cc)
        if F: malla('piedras%d' % n, V, F, C, mliso)
        if cf: malla('cercas%d' % n, cv, cf, cc, mliso, liso=False)

    # carteles de curva (flechas rojas y blancas, pintadas con geometria)
    V = []; F = []; C = []
    for i in range(0, N, 7):
        if abs(curva[i]) < .5 or hueco[i]: continue
        lado = 1 if curva[i] > 0 else -1
        c = np.array([S[i, 0] + R[i, 0]*lado*14.5, S[i, 1] + R[i, 1]*lado*14.5, S[i, 2] + 3.6])
        d = np.array([T[i, 0], T[i, 1], 0.]); lat = np.array([R[i, 0], R[i, 1], 0.]); up = np.array([0, 0, 1.])
        caja(c, d*1.9, lat*.12, up*1.05, rojo, V, F, C)
        for k in (-1, 0, 1):   # flechas
            for s2 in (-1, 1):
                p = c - lat*lado*.2 + d*k*1.15 + up*s2*.33
                e1 = (d*.7 - up*s2*.7)/np.linalg.norm(d*.7 - up*s2*.7)
                e2 = np.cross(lat, e1)
                caja(p, e1*.45, lat*.05, e2*.13, blanco, V, F, C)
        for k in (-1.4, 1.4):
            caja(c + d*k - up*2.4, d*.14, lat*.14, up*1.4, np.array(col['madera'])*.8, V, F, C)
    if F: malla('carteles', V, F, C, mliso, liso=False)

    # cerro-tunel verde (como en la imagen de referencia)
    if 'tunel' in cfg:
        a = r['idx'](cfg['tunel']); n = int(48/DS)
        V = []; F = []; C = []; UV = []
        K = 18
        for x in range(n + 1):
            j = (a + x) % N
            borde = x in (0, n)
            for q in range(K + 1):
                t = math.pi*q/K
                for capa, (rx, rz) in enumerate(((11.8, 8.6), (24.0, 15.0))):
                    off = -math.cos(t)*rx; z = math.sin(t)*rz
                    V.append((S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2] + z - .4))
                    nrm = np.array([-math.cos(t)*R[j, 0], -math.cos(t)*R[j, 1], math.sin(t)])
                    C.append(np.clip(np.array(col['suelo1'])*luz(nrm), 0, 1) if capa else np.array(col['madera'])*((.55 if x % 2 else .7) + .25*math.sin(t)))
                    UV.append((q/2.2, x*DS/12))
        def vid(x, q, capa): return (x*(K + 1) + q)*2 + capa
        Fd = []; Ff = []
        for x in range(n):
            for q in range(K):
                Fd.append((vid(x, q, 0), vid(x + 1, q, 0), vid(x + 1, q + 1, 0), vid(x, q + 1, 0)))
                Ff.append((vid(x, q, 1), vid(x, q + 1, 1), vid(x + 1, q + 1, 1), vid(x + 1, q, 1)))
        for x in (0, n):
            for q in range(K):
                Fd.append((vid(x, q, 0), vid(x, q + 1, 0), vid(x, q + 1, 1), vid(x, q, 1)))
        malla('tunel_cerro', V, Ff, C, msuelo, UV)
        malla('tunel_dentro', V, Fd, C, mliso, None, False)
        V = []; F = []; C = []   # marco de troncos en las dos bocas
        for x in (0, n):
            j = (a + x) % N
            for q in range(K + 1):
                t = math.pi*q/K; off = -math.cos(t)*12.1; z = math.sin(t)*8.9
                c = np.array([S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2] + z - .4])
                base = len(V)
                for p in iv:
                    V.append(c + p*.95); C.append(np.clip(np.array(col['madera'])*luz(p)*.95, 0, 1))
                F += [tuple(base + k for k in f) for f in iff]
        malla('tunel_marco', V, F, C, mliso)

    # huevos gigantes en los cerros
    V = []; F = []; C = []
    for k in range(cfg.get('huevos', 16)):
        i = rs.randint(N); lado = 1 if rs.rand() < .5 else -1; off = lado*rs.uniform(30, 75)
        x = S[i, 0] + R[i, 0]*off; y = S[i, 1] + R[i, 1]*off
        zz, dd = h(x, y)
        if dd[0] < 28: continue
        e = rs.uniform(2.6, 5.5); base = len(V); mota = [(.95, .55, .15), (.35, .75, .3), (.25, .55, .95)][k % 3]
        for p in iv:
            V.append(np.array([x, y, zz[0] + e*1.05]) + p*np.array([e, e, e*1.35])*(1 - .09*p[2]))
            es = math.sin(p[0]*5.3 + k)*math.sin(p[1]*4.7)*math.sin(p[2]*5.9 + 2*k) > .22
            C.append(np.clip(np.array(mota if es else (.97, .93, .80))*luz(p), 0, 1))
        F += [tuple(base + q for q in f) for f in iff]
    if F: malla('huevos', V, F, C, mliso)

    # laguna
    for nl, (fr, off, rx, ry) in enumerate(cfg.get('lagunas', [])):
        i = r['idx'](fr); x = S[i, 0] + R[i, 0]*off; y = S[i, 1] + R[i, 1]*off
        z = float(h(x, y)[0][0]) + .9
        V = [(x, y, z)]; C = [np.array([.45, .85, .92])]; F = []
        for k in range(40):
            a = k*6.283/40; V.append((x + math.cos(a)*rx*(1 + .12*math.sin(3*a)), y + math.sin(a)*ry*(1 + .1*math.sin(5*a)), z)); C.append(np.array([.2, .62, .8]))
        for k in range(40): F.append((0, 1 + k, 1 + (k + 1) % 40))
        malla('laguna%d' % nl, V, F, C, mliso)

    for nv, (a, b, _) in enumerate(r['vuelos']):   # rio al fondo del barranco
        m_ = (a + ((b - a) % N)//2) % N
        V = []; F = []; C = []
        for k in range(-8, 9):
            off = k*9.0; onda = 7*math.sin(k*.9)
            for ds, tono in ((-17, (.55, .90, .95)), (0, (.12, .55, .85)), (17, (.55, .90, .95))):
                x = S[m_, 0] + R[m_, 0]*off + T[m_, 0]*(ds + onda); y = S[m_, 1] + R[m_, 1]*off + T[m_, 1]*(ds + onda)
                V.append((x, y, S[m_, 2] - 1.6)); C.append(np.array(tono))
        for k in range(16):
            for q in range(2):
                F.append((3*k + q, 3*k + q + 1, 3*k + q + 4, 3*k + q + 3))
        malla('rio%d' % nv, V, F, C, mliso)

    # alas de pterodactilo para el vuelo (el juego las pone sobre cada kart)
    for lado, nombre in ((-1, 'ala_izq'), (1, 'ala_der')):
        pts = [(0, .5), (1.7, .95), (3.6, .55), (4.6, -.15), (3.4, -.35), (2.9, -1.0), (2.1, -.55), (1.5, -1.25), (.9, -.7), (0, -1.0)]
        V = [(0, -.1, 0)] + [(px*lado, py, .28*abs(px)/4.6 + .25*math.sin(abs(px)*.7)) for px, py in pts]
        C = [np.array([.92, .45, .18])] + [np.array([1.0, .72, .32]) if py < 0 else np.array([.78, .33, .12]) for px, py in pts]
        F = [(0, k, k + 1) if lado < 0 else (0, k + 1, k) for k in range(1, len(pts))]
        o = malla(nombre, V, F, C, mliso, None, False)
    export_glb('mundo_' + cfg['id'])
    os.makedirs(os.path.join(RAIZ, 'assets', 'tracks'), exist_ok=True)
    with open(os.path.join(RAIZ, 'assets', 'tracks', cfg['id'] + '.json'), 'w') as f:
        json.dump(data, f, separators=(',', ':'))
    _vistas(cfg, r, data, sc)

def _vistas(cfg, r, data, sc):
    """capturas de control: se importa el kit y se ve como se vera en el juego (color sin luz)"""
    import bpy, math
    from _lib import cam_look, render, outdir
    for o in list(sc.collection.objects):
        if o.name.startswith('ala_'):
            o.hide_render = True
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ, 'assets', 'models', 'kits', cfg['kit'] + '.glb'))
    kit = {o.name.split('.')[0]: o for o in set(bpy.data.objects) - antes if o.type == 'MESH'}
    for o in set(bpy.data.objects) - antes:
        o.hide_render = True
    for nom, lista in data['props'].items():
        src = kit.get(nom)
        if not src: print('falta en el kit', nom); continue
        for x, alt, y, giro, esc in lista:
            c = src.copy(); c.parent = None; c.matrix_world = src.matrix_world.copy()
            sc.collection.objects.link(c); c.hide_render = False
            c.location = (x, y, alt); c.rotation_mode = 'XYZ'; c.rotation_euler = (src.matrix_world.to_euler().x, 0, -giro); c.scale = (esc, esc, esc)
    for m in bpy.data.materials:   # sin luces: color de vertice x textura
        if not m.use_nodes: continue
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b or not out or not b.inputs['Base Color'].is_linked: continue
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(b.inputs['Base Color'].links[0].from_socket, e.inputs['Color'])
        nt.links.new(e.outputs['Emission'], out.inputs['Surface'])
    w = bpy.data.worlds.new('cielo'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.36, .66, 1, 1); bg.inputs['Strength'].default_value = 1
    S, N, idx = r['S'], r['N'], r['idx']
    PV = outdir('assets', 'models', 'preview')
    def toma(nombre, pos, tg, lente=24, w_=640, h_=360):
        cam_look(sc, pos, tg, lente); sc.camera.data.clip_end = 8000
        render(sc, os.path.join(PV, 'mundo_%s_%s.png' % (cfg['id'], nombre)), w_, h_, 8, False)
    def tras(nombre, i, atras=5, alto=5.5):
        p = S[(i - atras) % N]; q = S[(i + 8) % N]
        toma(nombre, (p[0], p[1], p[2] + alto), (q[0], q[1], q[2] + 1))
    tras('salida', 0)
    if 'tunel' in cfg: tras('tunel', idx(cfg['tunel']), 10)
    for a, b, arco in data['glides']: tras('vuelo', a, 8, 9)
    tras('curva', idx(.2)); tras('curva2', idx(.55))
    lo = S[:, :2].min(0); hi = S[:, :2].max(0); c = (lo + hi)/2; d = max(hi - lo)
    toma('aerea', (c[0], c[1] - d*.75, d*.85), (c[0], c[1], 0), 32, 960, 640)
