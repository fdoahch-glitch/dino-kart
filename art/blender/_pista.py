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
    saltos = [idx(f) for f in cfg.get('saltos', [])]
    # esqueleto gigante: en el tramo de 22 puntos mas recto, lejos del tunel, los vuelos y los saltos
    fosil = None
    if 'fosil' in cfg:
        ang = np.arctan2(T[:, 1], T[:, 0]); curva = np.abs(np.angle(np.exp(1j*(np.roll(ang, -3) - np.roll(ang, 3)))))
        ocup = hueco.copy()
        marcas = saltos + ([idx(cfg['tunel']) + k for k in range(int(48/DS))] if 'tunel' in cfg else []) + [0]
        for a, b, _ in vuelos:
            marcas += [a, b]
        for m in marcas:
            for k in range(-12, 13):
                ocup[(m + k) % N] = True
        libres = [i for i in range(N) if not any(ocup[(i + k) % N] for k in range(28))]
        if libres:
            fosil = min(libres, key=lambda i: sum(curva[(i + k) % N] for k in range(24)))
            saltos = saltos + [(fosil + 24) % N]   # al salir por la cola, rampa
    return dict(S=S, T=T, R=R, N=N, largo=largo, hueco=hueco, vuelos=vuelos, saltos=saltos, fosil=fosil, idx=idx)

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

MUROS = ((.05, .14, 1), (.19, .27, -1), (.57, .66, 1), (.87, .95, -1))

def muros(cfg, r):
    """{-1: alto 0..1 por punto, 1: ...}: tramos con muro de piedra y lomaje detras (lejos del vuelo y del tunel)"""
    N = r['N']; libre = ~r['hueco']
    for a, b, _ in r['vuelos']:
        for k in range(-18, 16):
            libre[(a + k) % N] = False; libre[(b + k) % N] = False
    if 'tunel' in cfg:
        for k in range(-8, int(48/DS) + 8): libre[(r['idx'](cfg['tunel']) + k) % N] = False
    M = {-1: np.zeros(N), 1: np.zeros(N)}
    for f0, f1, lado in cfg.get('muros', MUROS):
        for i in range(int(f0*N), int(f1*N)):
            if libre[i % N]: M[lado][i % N] = 1
    for lado in M:   # entrada y salida graduales
        M[lado] = np.minimum(M[lado], sum(np.roll(M[lado], k) for k in range(-5, 6))/11*1.4)
    return M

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
    M = muros(cfg, r); libres = np.flatnonzero(~hueco); Rn = r['R']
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
            jj = libres[j]
            lat = dx[np.arange(len(j)), j]*Rn[jj, 0] + dy[np.arange(len(j)), j]*Rn[jj, 1]
            alto = np.where(lat > 0, M[1][jj], M[-1][jj])
            val = val + 5.5*alto*np.clip((dm - 16.5)/3, 0, 1)*np.clip((46 - dm)/18, 0, 1)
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
    M = muros(cfg, r)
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
            if M[lado][i] > 0 and abs(off) < 20:
                off = lado*rs.uniform(20, max(26, dmax))
            pon(nom, S[i, 0] + R[i, 0]*off, S[i, 1] + R[i, 1]*off, rs.rand()*6.28, rs.uniform(emin, emax), sep=sep)
    lo = S[:, :2].min(0); hi = S[:, :2].max(0); c = (lo + hi)/2; rad = np.linalg.norm(hi - lo)/2
    for nom, n, fuera, emin, emax in cfg.get('lejos', []):
        for k in range(n):
            a = k*6.283/n + rs.uniform(-.2, .2)
            x = c[0] + math.cos(a)*(rad + fuera); y = c[1] + math.sin(a)*(rad + fuera)
            out.setdefault(nom, []).append([round(float(x), 1), -4.0, round(float(y), 1), round(float(rs.rand()*6.28), 2), round(float(rs.uniform(emin, emax)), 2)])
    return out

def fosil_gigante(especie, r, malla, m):
    """esqueleto que la pista atraviesa: craneo con sus huecos, vertebras, costillas, cinturas, patas y cola"""
    S, T, R, N, a = r['S'], r['T'], r['R'], r['N'], r['fosil']
    hueso = np.array((.70, .53, .30)); sombra = np.array((.10, .06, .035)); oscuro = np.array((.07, .04, .025)); diente = np.array((.98, .95, .82))
    V = []; F = []; C = []; up = np.array([0, 0, 1.])
    def nz(v): return v/(np.linalg.norm(v) or 1)
    def marco(k):
        i = (a + int(math.floor(k))) % N; j = (i + 1) % N; f = k - math.floor(k)
        c = S[i]*(1 - f) + S[j]*f
        return c, np.array([R[i, 0], R[i, 1], 0.]), np.array([T[i, 0], T[i, 1], 0.])
    def P(k, lat, z):
        c, rr, _ = marco(k); return c + rr*lat + up*z
    luz = nz(np.array((.45, -.35, .82)))   # sombreado pintado: el juego no ilumina el mundo
    def tinte(p, n, base=None):
        t = max(0., min(1., .50 + .55*float(np.dot(n, luz))))**1.25
        c = sombra*(1 - t) + (hueso if base is None else base)*t
        veta = .6*math.sin(p[0]*2.3 + math.sin(p[1]*1.7)*2)*math.sin(p[2]*3.1 + p[1]*.9) + .4*math.sin(p[0]*7.1 + p[2]*5.3)*math.sin(p[1]*6.7)
        return np.clip(c*(1 + .22*veta), 0, 1)
    def tubo(pts, radios, lados=7, plano=1.0, eje=None, color=None):
        """tubo de seccion eliptica: 'plano' achata en la direccion 'eje'"""
        base = len(V); n_p = len(pts)
        for q, p in enumerate(pts):
            d = nz(pts[min(q + 1, n_p - 1)] - pts[max(q - 1, 0)])
            ref = eje if eje is not None else (up if abs(d[2]) < .9 else np.array([1., 0, 0]))
            u = nz(np.cross(d, ref)); w = np.cross(d, u)
            for k in range(lados):
                t = 2*math.pi*k/lados; off = u*math.cos(t) + w*math.sin(t)*plano
                v = p + off*radios[q]; V.append(v); C.append(color if color is not None else tinte(v, nz(off)))
        for q in range(n_p - 1):
            for k in range(lados):
                x = base + q*lados + k; y = base + q*lados + (k + 1) % lados
                F.append((x, y, y + lados, x + lados))
        F.append(tuple(base + k for k in range(lados))[::-1]); F.append(tuple(base + (n_p - 1)*lados + k for k in range(lados)))
    def camino(ctrl, n):
        """curva suave que pasa por los puntos de control"""
        Q = [ctrl[0]] + list(ctrl) + [ctrl[-1]]; out = []
        for q in range(n + 1):
            s = q/n*(len(ctrl) - 1); i = min(int(s), len(ctrl) - 2); t = s - i
            p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
            out.append(.5*(2*p1 + (p2 - p0)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (3*p1 - p0 - 3*p2 + p3)*t**3))
        return out
    def vertebra(p, d, s, espina):
        """cuerpo en carrete, apofisis espinosa y dos transversas"""
        d = nz(d); lat = nz(np.cross(d, up)); arr = np.cross(lat, d)
        tubo([p - d*s*.62, p - d*s*.45, p, p + d*s*.45, p + d*s*.62], [s*.55, s*.78, s*.48, s*.78, s*.55], 8)
        if espina > 0:
            tubo([p + arr*s*.45, p + arr*(s*.6 + espina*.55) - d*s*.15, p + arr*(s*.6 + espina) - d*s*.45],
                 [s*.42, s*.30, s*.38], 6, .34, d)
        for l in (-1, 1):
            tubo([p + lat*l*s*.4, p + lat*l*s*1.15 + arr*s*.18, p + lat*l*s*1.55 - d*s*.2], [s*.30, s*.17, s*.20], 5, .6)
    def hueso_largo(p0, p1, g):
        d = p1 - p0
        us = (0, .06, .16, .35, .55, .78, .9, .96, 1)
        rad = (1.05, 1.5, 1.05, .68, .66, .80, 1.25, 1.45, .9)
        tubo([p0 + d*u for u in us], [g*x for x in rad], 10, .8)
    largo_cuello = {'titan': 1.0, 'stego': .35, 'gonk': .55, 'chile': .65}[especie]
    alto = lambda k: 10.5 + 1.8*math.sin(math.pi*max(0, min(1, (k - 3)/14)))
    # columna dorsal
    k = 3.0
    while k <= 17.01:
        c, rr, tt = marco(k)
        punta = (2.3 if especie == 'stego' else 1.6) + .5*math.sin(math.pi*(k - 3)/14)
        vertebra(P(k, 0, alto(k)), tt, .80, punta)
        k += .58
    if especie == 'stego':   # placas en rombo, alternadas
        for q, k in enumerate(np.arange(4.0, 17, 1.6)):
            c, rr, tt = marco(k); s = 1.0 + .5*math.sin(math.pi*(k - 3)/14); base = P(k, .55 if q % 2 else -.55, alto(k) + 1.6)
            tubo([base, base + up*s*.9, base + up*s*1.8, base + up*s*2.7], [s*.5, s*1.15, s*.75, .06], 8, .18, rr, np.array((.78, .50, .26)))
    # costillas planas y curvas, mas cortas en los extremos (la pista pasa por debajo)
    ks = np.arange(5.0, 15.9, 1.22)
    for q, k in enumerate(ks):
        corte = [.80, .90, 1, 1, 1, 1, 1, .92, .80][q % 9]
        for lado in (-1, 1):
            pts = []; rad = []
            for j in range(13):
                u = j/12*corte; th = u*math.pi/2
                pts.append(P(k + .75*(1 - u) - .2*u*u, lado*(.7 + 12.3*math.sin(th)**.8), -.6 + (alto(k) + .4)*max(0, math.cos(th))**.6))
                rad.append((.62 - .34*u) if j else .36)
            c, rr, tt = marco(k)
            tubo(pts, rad, 7, .48, np.cross(tt, up)*0 + tt)
    # omoplatos y cadera que unen la columna con las patas
    for k, cadera in ((6, False), (14, True)):
        for lado in (-1, 1):
            tope = P(k, lado*12.0, 7.6)
            hoja = camino([P(k - (.9 if not cadera else -.2), lado*4.0, alto(k) + .3), P(k - .3, lado*9.0, alto(k) - .9), tope], 10)
            tubo(hoja, [.55, 1.1, 1.45, 1.55, 1.35, 1.05, .8, .68, .72, .9, .8], 10, .24, marco(k)[2])
            if cadera:
                tubo(camino([tope, P(k + 1.6, lado*10.0, 8.6), P(k + 2.6, lado*7.0, 8.9)], 7), [.7, .55, .45, .4, .42, .5, .55, .4], 7, .5)
            rodilla = P(k + .65, lado*14.1, 4.2); pie = P(k + .15, lado*13.7, .5)
            hueso_largo(tope, rodilla, .78)
            hueso_largo(rodilla + P(k, lado*.4, 0) - P(k, 0, 0), pie + P(k, lado*.4, 0) - P(k, 0, 0), .46)
            hueso_largo(rodilla - (P(k, lado*.5, 0) - P(k, 0, 0)), pie - (P(k, lado*.5, 0) - P(k, 0, 0)), .36)
            c, rr, tt = marco(k)
            for dx in (-.9, 0, .9):   # dedos
                tubo([pie + up*.1, pie - tt*1.2 + rr*dx*.7 - up*.5, pie - tt*2.3 + rr*dx*1.2 - up*1.0], [.45, .34, .10], 6)
    # cuello: vertebras largas que bajan hasta el craneo
    H = 10.5 + 5*largo_cuello
    ctrl = [P(3, 0, alto(3)), P(1.2, 3, H), P(-.6, 9, H - 1.5), P(-1.8, 14.5, 7.5), P(-2.2, 17, 3.9)]
    cu = camino(ctrl, 60)
    for i in range(3, 58, 4):
        s = .98 - .36*i/60
        vertebra(cu[i], cu[i + 2] - cu[i - 2], s, s*.8)
        d = nz(cu[i + 2] - cu[i - 2]); l = nz(np.cross(d, up))
        for lado in (-1, 1):   # costillas cervicales
            tubo([cu[i] + l*lado*s*.8 - up*s*.3, cu[i] + l*lado*s*1.0 - up*s*1.3 + d*s*1.0, cu[i] + l*lado*s*.7 - up*s*1.5 + d*s*2.3], [s*.22, s*.14, .04], 5)
    tubo(cu[::3], [.34]*len(cu[::3]), 6)
    # cola: vertebras cada vez mas chicas, con chevrones por debajo
    co = camino([P(17, 0, alto(17)), P(19, -4, 11), P(20.5, -10, 8.5), P(21.5, -14.5, 4.5), P(23, -16.5, 2.2), P(25, -18, 1.4)], 90)
    i = 3
    while i < 89:
        s = .80 - .52*i/90
        vertebra(co[i], co[i + 1] - co[i - 1], s, s*1.2 if i < 60 else 0)
        if i < 66:
            tubo([co[i] - up*s*.5, co[i] - up*s*1.9 + nz(co[i + 1] - co[i - 1])*s*.7], [s*.24, .05], 5)
        i += max(2, int(round(s*5.2)))
    tubo(co[::3], [.26]*len(co[::3]), 6)
    if especie == 'stego':   # macana en la punta
        c, rr, tt = marco(25)
        for q in range(4):
            p = P(24 + q*.75, -18 - q*.1, 1.4)
            for l in (-1, 1):
                tubo([p, p + tt*l*(1.4 - q*.15), p + tt*l*(2.8 - q*.35) - rr*.8], [.5, .42, .05], 6, .3, up)
    # ---- craneo: superficie con los huecos de ojos, nariz y sienes, mandibula abierta y dientes
    c, rr, tt = marco(-2.2)
    fr = -tt; o = P(-2.2, 17, 3.3)
    largo, alto_c, ancho, pico_w, pico_h = {'titan': (8.4, 2.5, 2.2, 1.25, 1.0), 'stego': (7.0, 2.0, 1.9, .75, .7),
                                            'gonk': (9.6, 2.3, 1.8, 1.75, .55), 'chile': (8.0, 2.0, 1.6, .65, .75)}[especie]
    def perfil(u):   # u: 0 nuca, 1 punta del hocico -> (x, semiancho, techo, base)
        x = -2.8 + largo*u
        w = np.interp(u, [0, .08, .28, .5, .75, .92, 1], [ancho*.55, ancho*.95, ancho, ancho*.68, pico_w*.95, pico_w, pico_w*.35])
        h = np.interp(u, [0, .08, .25, .42, .6, .8, .93, 1], [alto_c*.45, alto_c*.92, alto_c, alto_c*.78, alto_c*.56, pico_h*1.05, pico_h*.85, pico_h*.2])
        b = np.interp(u, [0, .25, .5, 1], [-.9, -.95, -.75, -.5])
        return x, w, h, b
    def sup(u, th, f=1.0):   # th: 0 lado derecho, 90 techo, 180 lado izquierdo, 270 paladar
        x, w, h, b = perfil(u); cs, sn = math.cos(th), math.sin(th)
        y = math.copysign(abs(cs)**.8, cs)*w*f; z = math.copysign(abs(sn)**.8, sn)*(h if sn >= 0 else -b)*f
        return o + fr*x + rr*y + up*z
    huecos = []
    for lado_th in (math.radians(28), math.radians(152)):
        huecos += [(.27, lado_th, .085, .40), (.49, lado_th - .05 if lado_th < 1.6 else lado_th + .05, .075, .30), (.075, lado_th + (.25 if lado_th < 1.6 else -.25), .05, .36)]
    huecos += [(.80, math.radians(62), .07, .30), (.80, math.radians(118), .07, .30)]
    def en_hueco(u, th):
        return any(((u - hu)/du)**2 + (math.atan2(math.sin(th - ht), math.cos(th - ht))/dt)**2 < 1 for hu, ht, du, dt in huecos)
    nu, nt = 44, 40
    base = len(V)
    for i in range(nu + 1):
        u = i/nu
        for j in range(nt):
            th = 2*math.pi*j/nt; p = sup(u, th); V.append(p)
            n = nz(rr*math.cos(th) + up*math.sin(th)); C.append(tinte(p, n))
    for i in range(nu):
        for j in range(nt):
            th = 2*math.pi*(j + .5)/nt
            if not en_hueco((i + .5)/nu, th):
                x = base + i*nt + j; y = base + i*nt + (j + 1) % nt
                F.append((x, y, y + nt, x + nt))
    for f, col in ((.80, oscuro),):   # interior oscuro que se ve por los huecos
        base = len(V)
        for i in range(nu//2 + 1):
            u = i/(nu//2)*.96 + .02
            for j in range(20):
                V.append(sup(u, 2*math.pi*j/20, f)); C.append(col)
        for i in range(nu//2):
            for j in range(20):
                x = base + i*20 + j; y = base + i*20 + (j + 1) % 20
                F.append((x, y, y + 20, x + 20))
        F.append(tuple(base + j for j in range(20))[::-1]); F.append(tuple(base + (nu//2)*20 + j for j in range(20)))
    for hu, ht, du, dt in huecos:   # reborde de cada hueco
        aro = [sup(max(.01, hu + du*math.cos(q)), ht + dt*math.sin(q), 1.01) for q in np.linspace(0, 2*math.pi, 21)]
        tubo(aro, [.17]*21, 6)
    for lado in (-1, 1):
        def borde(u): 
            x, w, h, b = perfil(u); return o + fr*x + rr*lado*w*.9 + up*b*.85
        arriba = [borde(u) for u in np.linspace(.12, .98, 14)]
        tubo(arriba, [.26]*14, 6)
        for d, u in enumerate(np.linspace(.50, .96, 9)):
            p = borde(u); lg = (.62 if d % 2 else .85)*(.6 if especie == 'stego' else 1)
            tubo([p, p - up*lg*.55 - fr*.04, p - up*lg - fr*.18], [.17, .11, .015], 6, color=diente)
        # mandibula abierta
        def mand(u):
            x, w, h, b = perfil(u)
            z = np.interp(u, [.05, .2, .45, 1], [-.7, -2.1, -2.35, -2.9])
            return o + fr*x*.97 + rr*lado*w*np.interp(u, [.05, 1], [.95, .72]) + up*z
        md = camino([mand(u) for u in (.05, .2, .4, .65, .88, 1.0)], 20)
        tubo(md, list(np.interp(np.linspace(0, 1, 21), [0, .2, .5, 1], [.35, .72, .48, .26])), 8, .5, rr)
        for d, u in enumerate(np.linspace(.55, .95, 7)):
            p = mand(u) + up*.25; lg = .55 if d % 2 else .42
            tubo([p, p + up*lg], [.15, .015], 5, color=diente)
    tubo([o + fr*(perfil(1)[0]*.97) + rr*s*pico_w*.72 - up*2.9 for s in (-1, 0, 1)], [.26, .3, .26], 6)
    malla('fosil', V, F, C, m)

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
    if r.get('fosil') is not None:   # ambar bajo las costillas
        for k in range(4, 20, 3):
            i = (r['fosil'] + k) % N; lat = 3.5*math.sin(k*.5)
            amb.append([round(float(S[i, 0] + R[i, 0]*lat), 2), round(float(S[i, 2] + .9), 2), round(float(S[i, 1] + R[i, 1]*lat), 2)])
        for nom in list(props):   # nada de utileria encima del craneo
            c0 = S[r['fosil']]
            props[nom] = [q for q in props[nom] if math.hypot(q[0] - c0[0], q[2] - c0[1]) > 24]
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
CALIDA = False   # cfg['detalle']: sol mas calido y sombras mas marcadas
def luz(n):
    """luz horneada: sol calido + cielo azulado"""
    n = np.asarray(n, float)
    d = np.clip(n @ SOL, 0, 1); up = np.clip(n[..., 2]*.5 + .5, 0, 1)
    if CALIDA:
        return np.clip(.44 + .18*up[..., None] + .52*d[..., None]*np.array([1.12, 1.0, .80]) + (1 - d[..., None])*np.array([-.04, 0, .09]), 0, 1.12)
    return np.clip(.50 + .16*up[..., None] + .42*d[..., None]*np.array([1.06, 1.0, .9]) + (1 - d[..., None])*np.array([-.02, 0, .05]), 0, 1.1)

def construir(cfg):
    import bpy
    from mathutils import Vector
    from _lib import reset, export_glb, outdir, cam_look, render
    global CALIDA
    det = bool(cfg.get('detalle')); CALIDA = det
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
    mpista = material('pista', (TX.relieve(TX.camino(512, **cfg.get('camino', dict(piedras=110, grano=.55))), 1.3) if det else TX.dirt_road(512, 2))*np.asarray(col['pista'])/np.array([.98, .88, .66]))
    msuelo = material('suelo', cfg['tex_suelo']())
    mroca = material('roca', TX.relieve(TX.strata(512, 4, col['estratos'], 5, False), 2.0))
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
            if det: k = .93 if o > 7.6 else 1.0   # las huellas van en la textura
            return np.clip(k*(.97 + .03*math.sin(s*.11))*np.ones(3), 0, 1)
        cinta('pista%d' % n, a, b, [(-8.4, .02), (-6, .03), (-3.6, .04), (-2.0, .04), (-1.0, .05), (1.0, .05), (2.0, .04), (3.6, .04), (6, .03), (8.4, .02)], mpista, 16.8 if det else 10, 16.8 if det else 10, cpista)
        for lado in (-1, 1):
            def cbord(s, off, dz):
                return (rojo if int(s//4.0) % 2 else blanco)*(1.0 if dz > .2 else .88)
            perfil = [(8.4, .03), (8.9, .30), (9.5, .28), (10.0, .02)]
            if det:   # cada tramo de 3 m con sus propios vertices: el rojo no se mezcla con el blanco
                pf = [(o*lado, z) for o, z in (perfil if lado > 0 else perfil[::-1])]
                V = []; F = []; C = []
                for i in range(a, b):
                    if hueco[i % N] or hueco[(i + 1) % N]: continue
                    base = len(V); tono = rojo if i % 2 else blanco
                    for ii in (i, i + 1):
                        j = ii % N
                        for off, dz in pf:
                            V.append((S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2] + dz))
                            C.append(tono*(1.0 if dz > .2 else .80))
                    F += [(base + q, base + q + 1, base + q + 5, base + q + 4) for q in range(3)]
                if F: malla('borde%d_%d' % (n, lado > 0), V, F, C, mliso)
            else: cinta('borde%d_%d' % (n, lado > 0), a, b, [(o*lado, z) for o, z in (perfil if lado > 0 else perfil[::-1])], mliso, color=cbord)
            def carcen(s, off, dz):
                return np.array(col['arcen'])*(.96 + .08*math.sin(s*.23 + off) + .05*math.sin(s*.71 + off*2.1))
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
    def grano(x, y):   # ruido horneado: el suelo no se ve de un solo color
        return .6*np.sin(x*.131 + 1.9*np.sin(y*.083))*np.sin(y*.117 + 1.3*np.sin(x*.097)) + .4*np.sin(x*.29 + y*.17)*np.sin(y*.33 - x*.11)
    Ct = Ct*(1 + .11*grano(X, Y))[..., None]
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
    M = muros(cfg, r)
    ang = np.arctan2(T[:, 1], T[:, 0])
    curva = np.angle(np.exp(1j*(np.roll(ang, -5) - np.roll(ang, 5))))
    entunel = set()
    if 'tunel' in cfg:
        entunel = {(r['idx'](cfg['tunel']) + k) % N for k in range(int(48/DS))}
    mundo = cfg['id']; redonda = mundo == 'loma'
    mpiedra = material('piedra', TX.roca(mundo))
    hexa = [np.array((math.cos(q*math.pi/3), math.sin(q*math.pi/3), z_)) for z_ in (-1, 1) for q in range(6)]
    hexf = [(q, (q + 1) % 6, 6 + (q + 1) % 6, 6 + q) for q in range(6)] + [tuple(range(6, 12)), tuple(range(5, -1, -1))]
    def roca_mundo(c, e, tono, k, V, F, C, UR):
        """una roca con la forma y el color propios del mundo"""
        def una(centro, verts, caras, pintar):
            base = len(V)
            for p, q in verts:
                V.append(centro + q); C.append(np.clip(pintar(p, q), 0, 1)); UR.append(((q[0] + q[1])/6.0 + k*.37, q[2]/4.0))
            F.extend([tuple(base + x for x in f) for f in caras])
        if mundo == 'toqui':   # columnas de basalto con musgo arriba
            for n_, (dx, dy, alto, ancho) in enumerate(((0, 0, 1.55, .62), (.72, .3, 1.05, .52), (-.6, -.4, .8, .5))):
                cen = c + np.array([dx*e[0], dy*e[1], (alto - 1)*e[2]*.8])
                cs_ = np.array([ancho*e[0], ancho*e[1], alto*e[2]])
                base = len(V)
                una(cen, [(p, p*cs_) for p in hexa], hexf[:6], lambda p, q: tono*np.array([.62, .66, .74])*(1.0 if p[2] > 0 else .72)*(.8 + .3*abs(p[0])))
                tapa = [(p, p*cs_*np.array([1.06, 1.06, 1])) for p in hexa[6:]]
                una(cen + np.array([0, 0, .03]), tapa, [tuple(range(6))], lambda p, q: np.array([.34, .72, .12])*(.9 + .1*p[0]))
            return
        def forma(p):
            q = p*e*(1 + .12*math.sin(p[0]*5 + k) + .08*math.sin(p[1]*7))
            if mundo in ('tolar', 'hornitos'):   # estratos escalonados
                paso = e[2]*.5; nivel = math.floor(q[2]/paso + .5)
                q = np.array([q[0]*(1.12 if nivel % 2 else .9), q[1]*(1.12 if nivel % 2 else .9), nivel*paso*.75 + q[2]*.25])
                if mundo == 'hornitos': q = q*np.array([1.18, 1.18, .72])
            elif mundo == 'guido':   # agujas de pizarra
                f = 1 - .55*max(0.0, p[2])
                q = np.array([q[0]*f*.82, q[1]*f*.82, q[2]*(1.9 if p[2] > 0 else .8)])
            return q
        def pintar(p, q):
            base = tono*luz(p)*(.60 + .40*min(1, max(0, p[2] + .7)))   # oclusion: la base de la roca mas oscura
            if mundo in ('tolar', 'hornitos'):
                banda = int(math.floor(q[2]/(e[2]*.5) + .5)) % 2
                claro = np.array([1.0, .86, .62]) if mundo == 'tolar' else np.array([1.0, .97, .90])
                if banda: base = base*.45 + claro*luz(p)*.58
            elif mundo == 'guido':
                base = base*np.array([.86, .85, 1.06])
                if p[2] > .62: base = np.array([.95, .97, 1.0])*(.9 + .1*p[2])
            elif mundo == 'loma':
                base = base*np.array([.92, 1.0, 1.08])
                if math.sin(p[0]*6 + k)*math.sin(p[1]*5.5 + 2*k)*math.sin(p[2]*5) > .2: base = np.array([1.0, .62, .10])*luz(p)
            return base
        una(c, [(p, forma(p)) for p in iv], iff, pintar)
        if mundo == 'hornitos' and k % 7 == 0:   # cristales de sal turquesa
            for n_, (dx, alto) in enumerate(((0, 1.5), (.5, 1.0), (-.45, .8))):
                cen = c + np.array([dx, dx*.4, e[2]*.55 + alto*.45])
                pts = [(p, p*np.array([.26, .26, alto*.55])*(1 if p[2] < 0 else np.array([.25, .25, 1.3]))) for p in hexa]
                una(cen, pts, hexf, lambda p, q: np.array([.25, .92, .95])*(.75 + .25*max(p[2], p[0])))
    def cerca_mundo(i, p0, p1, d, lat, up, L2, cv, cf, cc):
        """cada mundo cerca su pista con lo suyo"""
        madera = np.array(col['madera']); med = (p0 + p1)/2; largo = L2/2 + .12
        if mundo == 'hornitos':   # estacas blancas de sal con cuerda turquesa
            if i % 2 == 0:
                caja(p0 + up*.7, d*.16, lat*.16, up*.8, (.97, .95, .88), cv, cf, cc)
                caja(p0 + up*1.62, d*.22, lat*.22, up*.14, (.10, .72, .74), cv, cf, cc)
            for alt in (.75, 1.22):
                caja(med + up*alt, d*largo, lat*.06, up*.07, (.12, .66, .70), cv, cf, cc)
        elif mundo == 'tolar':    # tapia de adobe con remate claro
            caja(med + up*.45, d*largo, lat*.26, up*.5, (.86, .50, .26), cv, cf, cc)
            caja(med + up*1.02, d*largo, lat*.34, up*.1, (.99, .80, .52), cv, cf, cc)
            if i % 4 == 0:
                caja(p0 + up*.75, d*.34, lat*.34, up*.85, (.74, .38, .20), cv, cf, cc)
        elif mundo == 'toqui':    # cañas verdes amarradas
            for k in (-.55, 0, .55):
                alto = .72 + .14*((i*3 + int(k*4)) % 3)
                caja(med + d*k*L2/2 + up*alto, d*.11, lat*.11, up*alto, (.52, .70, .18), cv, cf, cc)
            for alt in (.5, 1.1):
                caja(med + up*alt, d*largo, lat*.14, up*.07, (.62, .44, .16), cv, cf, cc)
        elif mundo == 'loma':     # troncos de mar con boyas naranjas
            if i % 2 == 0:
                caja(p0 + up*.6, d*.24, lat*.24, up*.72, (.70, .68, .66), cv, cf, cc)
                if i % 6 == 0:
                    caja(p0 + up*1.52, d*.3, lat*.3, up*.24, (1.0, .46, .06), cv, cf, cc)
            for alt in (.55, 1.05):
                caja(med + up*(alt + .08*math.sin(i*1.7)), d*largo, lat*.14, up*.15, (.62, .60, .58), cv, cf, cc)
        else:                     # pirca de piedra laja con nieve
            caja(med + up*.36, d*largo, lat*.34, up*.4, (.46, .44, .56) if i % 2 else (.56, .53, .64), cv, cf, cc)
            caja(med + up*.82, d*(L2/2 - .08), lat*.28, up*.1, (.95, .97, 1.0), cv, cf, cc)
            if i % 3 == 0:
                caja(p0 + up*.95, d*.14, lat*.14, up*.5, madera*.85, cv, cf, cc)
            caja(med + up*1.28, d*largo, lat*.08, up*.09, madera, cv, cf, cc)
    for n, (a, b) in enumerate(tramos):
        V = []; F = []; C = []; cv = []; cf = []; cc = []; UR = []
        for i in range(a, b):
            if hueco[i % N] or hueco[(i + 1) % N]:
                continue
            j = i % N
            if abs(curva[j]) > .34:
                lado = 1 if curva[j] > 0 else -1   # exterior de la curva
                if M[lado][j] > 0: lado = 0
                for alto, esc in (((.5, 1.35), (1.7, .95)) if lado else ()):
                    if alto > 1 and i % 2: continue
                    c = np.array([S[j, 0] + R[j, 0]*lado*(13.6 + alto*.4), S[j, 1] + R[j, 1]*lado*(13.6 + alto*.4), S[j, 2] + alto])
                    e = np.array([esc*rs.uniform(1.0, 1.35), esc*rs.uniform(1.0, 1.35), esc*rs.uniform(.75, 1.0)])
                    roca_mundo(c, e, np.array(col['piedra'])*rs.uniform(.9, 1.08), i, V, F, C, UR)
            if j not in entunel:
                for lado in (-1, 1):
                    off = lado*11.6
                    p0 = np.array([S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2]])
                    j1 = (j + 1) % N
                    p1 = np.array([S[j1, 0] + R[j1, 0]*off, S[j1, 1] + R[j1, 1]*off, S[j1, 2]])
                    d = p1 - p0; L2 = np.linalg.norm(d); d /= L2; lat = np.array([R[j, 0], R[j, 1], 0.]); up = np.array([0, 0, 1.])
                    cerca_mundo(i, p0, p1, d, lat, up, L2, cv, cf, cc)
        if F: malla('piedras%d' % n, V, F, C, mpiedra, UR, redonda)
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

    if r.get('fosil') is not None:
        fosil_gigante(cfg['fosil'], r, malla, mliso)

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
        V = []; F = []; C = []   # marco de vigas de madera en las dos bocas
        mad = np.array(col['madera'])
        for x, sale in ((0, -1), (n, 1)):
            j = (a + x) % N; fr = np.array([T[j, 0]*sale, T[j, 1]*sale, 0.]); lat = np.array([R[j, 0], R[j, 1], 0.])
            cen_ = np.array([S[j, 0], S[j, 1], S[j, 2] - .4])
            NB = 13
            for q in range(NB):
                t0, t1 = math.pi*q/NB, math.pi*(q + .96)/NB
                def punto(t, rx, rz, d): return cen_ + lat*(-math.cos(t)*rx) + np.array([0, 0, math.sin(t)*rz]) + fr*d
                base = len(V)
                for d in (-.4, 1.3):
                    for t, rx, rz in ((t0, 11.6, 8.4), (t1, 11.6, 8.4), (t1, 13.6, 10.3), (t0, 13.6, 10.3)):
                        V.append(punto(t, rx, rz, d))
                        C.append(np.clip(mad*(1.22 if q % 2 else 1.0)*(1.0 if rz > 9 else .8)*(1.0 if d > 0 else .6), 0, 1))
                F += [tuple(base + i for i in f) for f in ((4, 5, 6, 7), (0, 3, 2, 1), (3, 7, 6, 2), (0, 1, 5, 4), (0, 4, 7, 3), (1, 2, 6, 5))]
            for lado_ in (-1, 1):   # pilares
                caja(cen_ + lat*lado_*12.6 + fr*.45 + np.array([0, 0, .9]), lat*1.05, fr*.95, np.array([0, 0, 1.3]), mad*.8, V, F, C)
        malla('tunel_marco', V, F, C, mliso, liso=False)

    # muro de piedras grandes detras de la cerca
    M_ = muros(cfg, r)
    for n, (a, b) in enumerate(tramos):
        V = []; F = []; C = []; UR = []
        for i in range(a, b):
            j = i % N
            for lado in (-1, 1):
                if M_[lado][j] <= 0: continue
                for fila, off, alto, e0 in ((0, 14.6, 1.2, 1.9), (1, 16.4, 3.5, 1.7)):
                    if (i + fila) % 2 and fila: continue
                    k_ = M_[lado][j]
                    c = np.array([S[j, 0] + R[j, 0]*lado*off, S[j, 1] + R[j, 1]*lado*off, S[j, 2] + alto*k_])
                    e = np.array([e0*rs.uniform(1.0, 1.25), e0*rs.uniform(1.0, 1.25), e0*rs.uniform(.8, 1.05)])*(.5 + .5*k_)
                    roca_mundo(c, e, np.array(col['piedra'])*rs.uniform(.86, 1.14), i + fila*3, V, F, C, UR)
        if F: malla('muro_piedra%d' % n, V, F, C, mpiedra, UR, redonda)

    def zg(x, y):   # altura de la malla del terreno
        fx = min(max((x - lo[0])/paso, 0), Z.shape[1] - 1.001); fy = min(max((y - lo[1])/paso, 0), Z.shape[0] - 1.001)
        i, j = int(fx), int(fy); u, v = fx - i, fy - j
        return (Z[j, i]*(1 - u) + Z[j, i + 1]*u)*(1 - v) + (Z[j + 1, i]*(1 - u) + Z[j + 1, i + 1]*u)*v

    def verde(x, y):
        m_ = mancha(x, y)
        return np.clip((np.array(col['suelo1'])*(1 - m_) + np.array(col['suelo2'])*m_)*luz((0, 0, 1))*(1 + .11*grano(x, y))*.97, 0, 1)

    # bosque de cada mundo, algo mas atras de la cerca
    pinos = []
    estilo = cfg.get('arbol', 'pino')
    cp = np.array(col.get('pino', (.16, .52, .22)))
    PINO = ((.75, -.25, .6), (1.0, .0, .85), (.62, .42, 1.0), (.0, 1.0, 1.25))
    COPA = ((.45, -.05, .6), (1.0, .34, .85), (.78, .74, 1.08), (.0, 1.0, 1.3))
    PLATO = ((.55, -.12, .65), (1.0, .05, .9), (.55, .45, 1.1), (.0, .62, 1.25))
    for n, (a, b) in enumerate(tramos):
        V = []; F = []; C = []
        def piso(x, y, z, zz0, ancho, alto, perfil, tono, e, NS=10):
            base = len(V)
            for rr, zz, luzz in perfil:
                for m in range(NS):
                    t = m*6.283/NS
                    V.append((x + math.cos(t)*ancho*e*rr, y + math.sin(t)*ancho*e*rr, z + (zz0 + alto*zz)*e))
                    C.append(np.clip(tono*luzz*luz((math.cos(t)*.8, math.sin(t)*.8, .6)), 0, 1))
            for k in range(len(perfil) - 1):
                for m in range(NS):
                    m2 = (m + 1) % NS
                    F.append((base + k*NS + m, base + k*NS + m2, base + (k + 1)*NS + m2, base + (k + 1)*NS + m))
        def tronco(x, y, z, alto, grueso, tono):
            caja(np.array([x, y, z + alto/2]), np.array([grueso, 0, 0]), np.array([0, grueso, 0]), np.array([0, 0, alto/2]), tono, V, F, C)
        for i in range(a, b, 7):
            j = i % N
            if hueco[j] or estilo == 'ninguno': continue
            lado = 1 if rs.rand() < .5 else -1
            off = lado*rs.uniform(23, 44)
            for q in range(rs.randint(1, 4)):
                if rs.rand() > cfg.get('pinos', 1.0): continue
                x = S[j, 0] + R[j, 0]*off + rs.uniform(-6, 6); y = S[j, 1] + R[j, 1]*off + rs.uniform(-6, 6)
                if h(x, y)[1][0] < 19: continue
                z = zg(x, y); e = rs.uniform(.8, 1.35); mad = np.array(col['madera'])*.8
                pinos.append((x, y, 3.0*e))
                if estilo == 'sal':          # montones de sal blancos y rosados
                    tono = np.array([(1.0, .97, .92), (1.0, .72, .76), (.86, .97, .96)][(i + q) % 3])*.86
                    piso(x, y, z, 0, 2.8, 2.6, ((1.0, 0, .8), (.62, .45, 1.0), (.25, .82, 1.15), (.0, 1.0, 1.2)), tono, e, 8)
                    piso(x + 2.1*e, y, z, 0, 1.4, 1.5, PINO, tono, e, 8)
                elif estilo == 'araucaria':  # tronco alto y copas en plato
                    tronco(x, y, z, 7.6*e, .34*e, mad)
                    for zz0, ancho, alto in ((4.6, 3.4, 1.5), (6.0, 2.7, 1.4), (7.3, 1.8, 1.8)):
                        piso(x, y, z, zz0, ancho, alto, PLATO, np.array((.06, .44, .24))*rs.uniform(.9, 1.15), e)
                elif estilo == 'viento':     # arboles peinados por el viento de la costa
                    tronco(x, y, z, 2.0*e, .4*e, mad)
                    for k, (zz0, ancho, alto) in enumerate(((1.6, 2.6, 1.5), (2.6, 2.1, 1.4), (3.5, 1.4, 1.3))):
                        piso(x + k*1.25*e, y + k*.5*e, z, zz0, ancho, alto, PLATO, np.array((.10, .48, .42))*rs.uniform(.9, 1.15), e)
                elif estilo == 'lenga':      # lengas de otoño
                    tono = np.array([(.92, .20, .05), (1.0, .50, .04), (.98, .76, .08), (.70, .08, .10)][(i//7 + q) % 4])*.9
                    tronco(x, y, z, 2.6*e, .36*e, mad)
                    piso(x, y, z, 1.9, 2.9, 3.4, COPA, tono, e)
                    piso(x + 1.3*e, y - .6*e, z, 3.6, 1.8, 2.2, COPA, tono*1.08, e)
                else:
                    tono = cp*rs.uniform(.9, 1.1)
                    for zz0, ancho, alto in ((1.0, 3.1, 4.0), (3.1, 2.45, 3.6), (5.0, 1.75, 3.4)):
                        piso(x, y, z, zz0, ancho, alto, PINO, tono, e)
                    tronco(x, y, z, 1.4*e, .45*e, mad)
        if F: malla('pinos%d' % n, V, F, C, mliso)

    # sombras de contacto horneadas bajo arboles, arbustos y rocas
    lejanos = {n for n, *_ in cfg.get('lejos', [])}
    bloques = {}
    sombras = [(x, y, rad) for x, y, rad in pinos]
    for nom, lista in data['props'].items():
        if nom in lejanos: continue
        sep = next((o[6] for o in cfg['orillas'] if o[0] == nom), 3)
        sombras += [(x, y, esc*(.9 + min(sep, 8)*.45)) for x, alt, y, giro, esc in lista]
    if True:
        for x, y, rad in sombras:
            V, F, C, UV = bloques.setdefault((int(x//180), int(y//180)), ([], [], [], []))
            base = len(V)
            def pon(px, py, tono):
                V.append((px, py, zg(px, py) + .14)); C.append(verde(px, py)*tono); UV.append((px/14, py/14))
            pon(x + .5, y + .4, .55)
            for k in range(12):
                a = k*6.283/12; pon(x + .5 + math.cos(a)*rad*.6, y + .4 + math.sin(a)*rad*.6, .68)
            for k in range(12):
                a = k*6.283/12; pon(x + .5 + math.cos(a)*rad, y + .4 + math.sin(a)*rad, 1.0)
            for k in range(12):
                q = (k + 1) % 12
                F.append((base, base + 1 + k, base + 1 + q))
                F.append((base + 1 + k, base + 13 + k, base + 13 + q, base + 1 + q))
    for n, (V, F, C, UV) in enumerate(bloques.values()):
        malla('sombras%d' % n, V, F, C, msuelo, UV)

    # flores en la orilla
    tonos = [(1, .45, .65), (1, .98, .92), (1, .84, .15), (.45, .66, 1), (1, .5, .25)]
    for n, (a, b) in enumerate(tramos):
        V = []; F = []; C = []
        for i in range(a, b):
            j = i % N
            if hueco[j]: continue
            for lado in (-1, 1):
                if M_[lado][j] > 0 or rs.rand() > .55*cfg.get('flores', 1.0): continue
                off = lado*rs.uniform(12.6, 21); x0 = S[j, 0] + R[j, 0]*off; y0 = S[j, 1] + R[j, 1]*off
                tono = np.array(tonos[rs.randint(len(tonos))])
                for q in range(rs.randint(2, 5)):
                    x = x0 + rs.uniform(-1.6, 1.6); y = y0 + rs.uniform(-1.6, 1.6); z = zg(x, y) + .38; e = rs.uniform(.55, .85); base = len(V)
                    V.append((x, y, z + .14)); C.append(np.array([1.0, .8, .1]))
                    for k in range(10):
                        a_ = k*6.283/10; rr = e if k % 2 == 0 else e*.45
                        V.append((x + math.cos(a_)*rr, y + math.sin(a_)*rr, z)); C.append(tono)
                    F += [(base, base + 1 + k, base + 1 + (k + 1) % 10) for k in range(10)]
        if det:
            pasto = np.array(col['suelo1']); piedra = np.array(col['piedra'])
            for i in range(a, b):
                j = i % N
                if hueco[j]: continue
                for lado in (-1, 1):
                    for omin, omax in ((10.4, 11.3), (12.6, 24.0)):   # matas de pasto a ambos lados de la cerca
                        if M_[lado][j] > 0 and omin > 12: continue
                        off = lado*rs.uniform(omin, omax); du = rs.uniform(-1.4, 1.4)
                        x = S[j, 0] + R[j, 0]*off + T[j, 0]*du; y = S[j, 1] + R[j, 1]*off + T[j, 1]*du
                        z = S[j, 2] - .1 if omin < 12 else zg(x, y)
                        for hoja in range(2):
                            a_ = hoja*2.1 + i; cx = x + math.cos(a_)*.28; cy = y + math.sin(a_)*.28
                            alto = rs.uniform(.55, 1.0); base = len(V)
                            for k in range(3):
                                t = k*6.283/3
                                V.append((cx + math.cos(t)*.17, cy + math.sin(t)*.17, z)); C.append(np.clip(pasto*.82, 0, 1))
                            V.append((cx + math.cos(a_)*.3, cy + math.sin(a_)*.3, z + alto)); C.append(np.clip(pasto*1.45, 0, 1))
                            F += [(base + k, base + (k + 1) % 3, base + 3) for k in range(3)]
                    if rs.rand() < .45:   # piedrita en el arcen
                        off = lado*rs.uniform(10.2, 11.4); e = rs.uniform(.14, .34)
                        c_ = np.array([S[j, 0] + R[j, 0]*off, S[j, 1] + R[j, 1]*off, S[j, 2] + .02]); base = len(V)
                        for px, py, pz in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, .8), (0, 0, -.4)):
                            V.append(c_ + np.array([px, py, pz])*e); C.append(np.clip(piedra*(1.2 if pz > 0 else .9), 0, 1))
                        F += [(base + k, base + (k + 1) % 4, base + 4) for k in range(4)]
        if F: malla('flores%d' % n, V, F, C, mliso, None, False)

    # cordillera de fondo: cerros conicos redondeados
    cen = (S[:, :2].min(0) + S[:, :2].max(0))/2; radio = np.linalg.norm(S[:, :2].max(0) - S[:, :2].min(0))/2
    cm = col.get('monte', (.30, .66, .30)); forma = cfg.get('monte_forma', 'cono')
    V = []; F = []; C = []
    # (perfil radio/altura, cantidad, alto, ancho/alto)
    perfil_, cuantos, altos, grueso = dict(
        cono=(((1.0, 0), (.74, .24), (.5, .52), (.29, .76), (.13, .93), (0, 1.0)), 18, (110, 230), (.7, 1.0)),
        volcan=(((1.0, 0), (.70, .26), (.46, .54), (.27, .80), (.17, .94), (.12, .86), (0, .84)), 11, (130, 230), (.9, 1.2)),
        mesa=(((1.0, 0), (.86, .16), (.70, .22), (.66, .48), (.57, .52), (.54, .98), (.48, 1.0), (0, 1.0)), 16, (80, 190), (.7, 1.3)),
        karst=(((1.0, 0), (.92, .30), (.86, .60), (.70, .84), (.42, .97), (0, 1.0)), 30, (90, 210), (.24, .36)),
        costa=(((1.0, 0), (.66, .30), (.42, .56), (.20, .82), (.09, .95), (0, 1.0)), 9, (120, 200), (.8, 1.1)),
        torres=(((1.0, 0), (.66, .18), (.36, .34), (.30, .72), (.22, .90), (0, 1.0)), 9, (200, 330), (.42, .55)))[forma]
    def radio_en(zz):
        for (r0, z0), (r1, z1) in zip(perfil_, perfil_[1:]):
            if z0 <= zz <= z1: return r0 + (r1 - r0)*(zz - z0)/max(z1 - z0, 1e-6)
        return .5
    for k in range(cuantos):
        a = k*6.283/cuantos + rs.uniform(-.12, .12); d = radio + rs.uniform(300, 560)
        mx, my = cen[0] + math.cos(a)*d, cen[1] + math.sin(a)*d
        alto0 = rs.uniform(*altos); ancho0 = alto0*rs.uniform(*grueso)
        tinte = rs.uniform(.0, .45) if forma != 'mesa' else rs.uniform(.0, .22)
        # las torres van de a tres, como las del Paine
        grupo = ((0, 0, 1.0), (1.05, .25, .78), (-.95, -.2, .62)) if forma == 'torres' else ((0, 0, 1.0),)
        for gx_, gy_, esc_ in grupo:
            cx, cy = mx - math.sin(a)*gx_*ancho0 + math.cos(a)*gy_*ancho0, my + math.cos(a)*gx_*ancho0 + math.sin(a)*gy_*ancho0
            alto, ancho = alto0*esc_, ancho0*esc_; base = len(V); NS = 20
            for q, (rr, zz) in enumerate(perfil_):
                for m in range(NS):
                    t = m*6.283/NS; ond = 1 + .09*math.sin(5*t + k) + .05*math.sin(11*t)
                    nrm = np.array([math.cos(t), math.sin(t), .75]); nrm /= np.linalg.norm(nrm)
                    V.append((cx + math.cos(t)*ancho*rr*ond, cy + math.sin(t)*ancho*rr*ond, -12 + alto*zz))
                    c_ = np.array(cm)*(.8 + .35*zz)
                    if forma == 'mesa' and q % 2: c_ = np.array([.99, .76, .46])
                    if forma == 'volcan' and zz > .7: c_ = np.array([.98, .97, 1.0]) if zz < .9 else np.array([1.0, .50, .20])
                    if forma == 'costa' and zz > .55: c_ = np.array([.96, .98, 1.0])
                    if forma == 'torres':
                        c_ = np.array([.96, .97, 1.0]) if zz < .34 and zz > .1 else np.array([.92, .70, .60]) if zz > .5 else np.array(cm)
                    C.append(np.clip((c_*(1 - tinte) + np.array([.50, .72, .95])*tinte)*luz(nrm), 0, 1))
            for q in range(len(perfil_) - 1):
                for m in range(NS):
                    n2 = (m + 1) % NS
                    F.append((base + q*NS + m, base + q*NS + n2, base + (q + 1)*NS + n2, base + (q + 1)*NS + m))
            if det and forma in ('cono', 'karst'):   # bosque en las faldas
                for _ in range(70 if forma == 'cono' else 34):
                    t = rs.rand()*6.283; zz = rs.uniform(.03, .42) if forma == 'cono' else rs.uniform(.3, .99)
                    rr = radio_en(zz)
                    ond = 1 + .09*math.sin(5*t + k) + .05*math.sin(11*t)
                    bx_, by_ = cx + math.cos(t)*ancho*rr*ond, cy + math.sin(t)*ancho*rr*ond
                    bz = -12 + alto*zz; e = rs.uniform(5, 9); b0 = len(V)
                    tono = np.clip(np.array(cm)*rs.uniform(.62, .85)*(1 - tinte) + np.array([.50, .72, .95])*tinte, 0, 1)
                    for q in range(6):
                        u = q*6.283/6
                        V.append((bx_ + math.cos(u)*e, by_ + math.sin(u)*e, bz - 1)); C.append(np.clip(tono*luz((math.cos(u), math.sin(u), .5)), 0, 1))
                    V.append((bx_, by_, bz + e*2.4)); C.append(np.clip(tono*1.25, 0, 1))
                    F += [(b0 + q, b0 + (q + 1) % 6, b0 + 6) for q in range(6)]
    if 'horizonte' in col:   # mar, salar o desierto hasta donde alcanza la vista
        b0 = len(V); hz = np.array(col['horizonte'])
        V.append((cen[0], cen[1], -13.0)); C.append(hz)
        for k in range(48):
            a = k*6.283/48; V.append((cen[0] + math.cos(a)*(radio + 620), cen[1] + math.sin(a)*(radio + 620), -13.0)); C.append(np.clip(hz*1.12, 0, 1))
        F += [(b0, b0 + 1 + k, b0 + 1 + (k + 1) % 48) for k in range(48)]
    if det:   # viaducto de madera a lo lejos
        mad = np.array(col['madera']); ux = np.array([math.cos(2.0), math.sin(2.0), 0.]); uy = np.array([-ux[1], ux[0], 0.])
        med = np.array([cen[0], cen[1], 0.]) + ux*(radio + 190); up = np.array([0, 0, 1.])
        for k in range(-9, 10):
            q = med + uy*k*22.0
            for s2 in (-1, 1):
                caja(q + uy*s2*4 + up*16, uy*1.1, ux*1.6, up*30, mad*.9, V, F, C)
            for z_ in (12, 30):
                caja(q + up*z_, uy*5.5, ux*1.2, up*.9, mad*.75, V, F, C)
        caja(med + up*47, uy*210, ux*4.5, up*1.8, mad, V, F, C)
        caja(med + up*51, uy*210, ux*4.8, up*.6, mad*1.3, V, F, C)
    malla('montanas', V, F, C, mliso)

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
    if det:   # nidos con huevos a la vista, cerca de la cerca
        for k in range(10):
            i = int((k + .45)*N/10) % N; lado = 1 if k % 2 else -1
            if hueco[i] or M_[lado][i] > 0: continue
            x = S[i, 0] + R[i, 0]*lado*18; y = S[i, 1] + R[i, 1]*lado*18
            if h(x, y)[1][0] < 15: continue
            z = zg(x, y); base = len(V); NS = 14
            for rr, zz, tono in ((2.9, .0, .7), (3.2, .7, 1.0), (2.3, 1.0, .9), (1.4, .5, .6)):   # nido de paja
                for q in range(NS):
                    u = q*6.283/NS; j_ = 1 + .12*math.sin(q*4.1 + rr*3)
                    V.append((x + math.cos(u)*rr*j_, y + math.sin(u)*rr*j_, z + zz)); C.append(np.clip(np.array([.86, .62, .25])*tono, 0, 1))
            for a_ in range(3):
                F += [(base + a_*NS + q, base + a_*NS + (q + 1) % NS, base + (a_ + 1)*NS + (q + 1) % NS, base + (a_ + 1)*NS + q) for q in range(NS)]
            for q, e in enumerate((1.15, .9, .8)):
                u = q*2.2 + k
                mota, fondo = dict(hornitos=((.96, 1.0, .94), (.10, .74, .76)), tolar=((.70, .12, .04), (1.0, .60, .10)),
                                   toqui=((.86, .96, .24), (.24, .70, .12)), loma=((.70, .90, 1.0), (.12, .42, .94)),
                                   guido=((1.0, .55, .12), (.66, .14, .70)))[cfg['id']]
                c_ = np.array([x + math.cos(u)*1.15, y + math.sin(u)*1.15, z + e*1.25]); base = len(V)
                for p_ in iv:
                    V.append(c_ + p_*np.array([e, e, e*1.35])*(1 - .09*p_[2]))
                    es = math.sin(p_[0]*5.3 + q)*math.sin(p_[1]*4.7)*math.sin(p_[2]*5.9 + 2*k) > .2
                    C.append(np.clip(np.array(mota if es else fondo)*luz(p_), 0, 1))
                F += [tuple(base + q_ for q_ in f) for f in iff]
    if F: malla('huevos', V, F, C, mliso)

    if det:   # banderines de colores cruzando la pista (una sola malla)
        V = []; F = []; C = []
        tonos_b = [(1, .25, .2), (1, .82, .1), (.2, .62, 1), (.35, .85, .3), (1, .5, .75)]
        evitar = list(r['saltos']) + [v[0] for v in r['vuelos']] + [v[1] for v in r['vuelos']]
        if r.get('fosil') is not None: evitar += [r['fosil'] + k for k in range(-4, 26, 4)]
        if 'tunel' in cfg: evitar += [r['idx'](cfg['tunel']) + k for k in range(0, int(48/DS) + 1, 4)]
        mad = np.array(col['madera']); up = np.array([0, 0, 1.])
        for f_ in (.004, .09, .36, .48, .71, .945):
            i = r['idx'](f_)
            if any(min((i - e) % N, (e - i) % N) < 8 for e in evitar): continue
            d = np.array([T[i, 0], T[i, 1], 0.]); lat = np.array([R[i, 0], R[i, 1], 0.]); c_ = np.array(S[i], float)
            for lado in (-1, 1):
                caja(c_ + lat*lado*12.4 + up*4.4, d*.28, lat*.28, up*4.6, mad, V, F, C)
                caja(c_ + lat*lado*12.4 + up*9.4, d*.55, lat*.55, up*.45, (1, .82, .1), V, F, C)
            def cuerda(u): return c_ + lat*(u*24.8 - 12.4) + up*(8.8 - 1.3*math.sin(math.pi*u))
            for q in range(20):
                p0, p1 = cuerda(q/20), cuerda((q + 1)/20); base = len(V); tono = np.array(tonos_b[q % 5])
                pm = (p0 + p1)/2
                V += [p0, p1, pm - up*1.5]; C += [tono, tono, tono*.8]
                F.append((base, base + 1, base + 2))
                base = len(V); V += [p0, p1, pm - up*1.5]; C += [tono*.85, tono*.85, tono*.7]
                F.append((base, base + 2, base + 1))
        if F: malla('banderines', V, F, C, mliso, liso=False)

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
    if r.get('fosil') is not None: tras('fosil', r['fosil'], 12, 7)
    for a, b, arco in data['glides']: tras('vuelo', a, 8, 9)
    tras('curva', idx(.2)); tras('curva2', idx(.55))
    lo = S[:, :2].min(0); hi = S[:, :2].max(0); c = (lo + hi)/2; d = max(hi - lo)
    toma('aerea', (c[0], c[1] - d*.75, d*.85), (c[0], c[1], 0), 32, 960, 640)
