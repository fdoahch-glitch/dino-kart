"""Kart del juego (GK_KART en assets/data/modelos.js): piezas lisas y redondeadas, modeladas una a una.

Cada vertice lleva una clase de pintura (0 carroceria, 1 detalle, 2 blanco, 3 goma, 4 metal) para que el garaje
pueda pintar el kart. Coordenadas del juego: x a la derecha, y arriba, z adelante. El suelo esta en y = -0.56.
La geometria es numpy; Blender dibuja ademas la vista previa assets/models/preview/kart_juego.png."""
import os, json, base64, math
import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PINTA, DETALLE, BLANCO, GOMA, METAL = range(5)
# el volante coincide con donde los dinos ponen las manos (VOLANTE en modelos_pilotos.py)
VOL_C, VOL_R = np.array((0, .52, .46)), .29


class Malla:
    def __init__(self):
        self.V, self.N, self.C, self.F = [], [], [], []

    def add(self, V, F, clase):
        """una pieza con normales suaves propias; clase = numero o arreglo por vertice"""
        V = np.asarray(V, float); F = np.asarray(F, int)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        N = np.zeros_like(V)
        for i in range(3): np.add.at(N, F[:, i], n)
        N /= np.linalg.norm(N, axis=1, keepdims=True).clip(1e-12)
        # que apunten hacia afuera (volumen con signo positivo)
        if np.einsum('ij,ij->i', V[F[:, 0]] - V.mean(0), n).sum() < 0: N = -N
        base = len(self.V)
        self.V += list(V); self.N += list(N); self.F += list(F + base)
        self.C += list(np.broadcast_to(clase, len(V)))


def anillos(R, cerrar=True, tapas=True):
    """une una lista de anillos (todos con los mismos puntos) en una piel; con tapas en las puntas"""
    R = [np.asarray(r, float) for r in R]; k = len(R[0]); V = np.vstack(R); F = []
    for a in range(len(R) - 1):
        for i in range(k):
            j = (i + 1) % k; p, q = a*k + i, a*k + j
            F += [(p, q, q + k), (p, q + k, p + k)]
    if tapas:
        for a, sentido in ((0, -1), (len(R) - 1, 1)):
            c = len(V); V = np.vstack([V, R[a].mean(0)])
            for i in range(k):
                j = (i + 1) % k
                F.append((c, a*k + j, a*k + i) if sentido < 0 else (c, a*k + i, a*k + j))
    return V, F


def suave(est, n):
    """interpola estaciones (filas de numeros) con Catmull-Rom para que el perfil no tenga quiebres"""
    P = np.asarray(est, float); out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for s in range(n):
            t = s/n
            out.append(.5*(2*p1 + (p2 - p0)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (3*p1 - p0 - 3*p2 + p3)*t**3))
    out.append(P[-1])
    return out


def casco(m, est, clase, x=0, e=3.2, k=28, franja=None):
    """carroceria a lo largo de z. est: (z, medio ancho, y abajo, y arriba); e = que tan cuadrada es la seccion"""
    R = []
    for z, w, y0, y1 in suave(est, 5):
        t = np.linspace(0, 2*math.pi, k, endpoint=False); c, s = np.cos(t), np.sin(t)
        px = x + w*np.sign(c)*np.abs(c)**(2/e); py = (y0 + y1)/2 + (y1 - y0)/2*np.sign(s)*np.abs(s)**(2/e)
        R.append(np.c_[px, py, np.full(k, z)])
    V, F = anillos(R)
    cl = np.full(len(V), clase)
    if franja is not None:   # franja de otro color a lo largo del lomo
        ancho, otra = franja
        top = np.array([(r[:, 1].max() + r[:, 1].min())/2 for r in R]).repeat(k)
        cuerpo = np.arange(len(R)*k)
        cl[cuerpo[(np.abs(V[cuerpo, 0] - x) < ancho) & (V[cuerpo, 1] > top)]] = otra
    m.add(V, F, cl)


def tubo(m, pts, r, clase, k=16, n=6):
    """cano redondeado que pasa por pts, con puntas en media esfera"""
    pts = suave(pts, n) if len(pts) > 2 else [np.asarray(p, float) for p in pts]
    P = [np.asarray(p, float) for p in pts]
    d = [P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)] for i in range(len(P))]
    d = [v/np.linalg.norm(v) for v in d]
    ref = np.array((0, 1., 0)) if abs(d[0][1]) < .9 else np.array((1., 0, 0))
    R = []
    def anillo(c, dd, rad):
        u = np.cross(ref, dd); u /= np.linalg.norm(u); w = np.cross(dd, u)
        t = np.linspace(0, 2*math.pi, k, endpoint=False)
        return c + rad*(np.cos(t)[:, None]*u + np.sin(t)[:, None]*w)
    for a in (.45, .8):
        R.append(anillo(P[0] - d[0]*r*math.cos(a*math.pi/2), d[0], r*math.sin(a*math.pi/2)))
    R += [anillo(p, dd, r) for p, dd in zip(P, d)]
    for a in (.8, .45):
        R.append(anillo(P[-1] + d[-1]*r*math.cos(a*math.pi/2), d[-1], r*math.sin(a*math.pi/2)))
    m.add(*anillos(R), clase)


def bola(m, c, r, clase, k=18):
    r = np.broadcast_to(r, 3); R = []
    for f in np.linspace(-math.pi/2, math.pi/2, k//2 + 2)[1:-1]:
        t = np.linspace(0, 2*math.pi, k, endpoint=False)
        R.append(np.c_[c[0] + r[0]*math.cos(f)*np.cos(t), np.full(k, c[1] + r[1]*math.sin(f)), c[2] + r[2]*math.cos(f)*np.sin(t)])
    m.add(*anillos(R), clase)


def carroceria():
    m = Malla()
    # piso y faldones
    casco(m, [(-1.55, .42, -.40, -.22), (-1.2, .60, -.42, -.18), (.2, .62, -.42, -.18), (1.0, .50, -.40, -.20), (1.45, .34, -.38, -.22)], GOMA, e=4)
    # trompa con franja
    casco(m, [(.56, .30, -.22, .30), (.68, .50, -.30, .48), (.9, .55, -.31, .45), (1.1, .57, -.31, .345),
              (1.38, .55, -.31, .18), (1.62, .44, -.30, .04), (1.74, .22, -.24, -.08)], PINTA, franja=(.17, BLANCO))
    # cubierta del motor
    casco(m, [(-1.72, .20, -.14, .20), (-1.6, .46, -.24, .36), (-1.3, .56, -.27, .47), (-.95, .54, -.27, .46), (-.74, .40, -.25, .34)], PINTA, franja=(.14, BLANCO))
    # respaldo del asiento
    casco(m, [(-.82, .28, -.2, .30), (-.72, .40, -.22, .52), (-.62, .38, -.22, .50), (-.54, .26, -.2, .30)], DETALLE, e=2.6)
    casco(m, [(-.6, .30, -.24, -.10), (-.3, .34, -.24, -.08), (.05, .28, -.24, -.12)], GOMA, e=2.6)   # asiento
    for s in (-1, 1):
        # pontones laterales (ahi va la letra) con su linea de color
        casco(m, [(-.66, .08, -.12, .22), (-.54, .23, -.34, .40), (-.2, .25, -.36, .45), (.18, .23, -.35, .40), (.40, .08, -.18, .20)], PINTA, x=s*.77)
        tubo(m, [(s*.76, .43, -.46), (s*.77, .465, -.2), (s*.76, .42, .2)], .045, BLANCO)
        # tapabarros traseros
        arco = [(s*.80, -.17 + .50*math.sin(a), -.99 + .50*math.cos(a)) for a in np.linspace(.35, 2.75, 7)]
        tubo(m, arco, .085, PINTA)
        tubo(m, [(s*.94, p[1] + .005, p[2]) for p in arco], .075, DETALLE)
        # ejes
        for z in (.70, -.99):
            tubo(m, [(s*.30, -.17, z), (s*.80, -.17, z)], .07, METAL)
        # escapes cortos y bajos (por aqui sale la llama del turbo)
        a, b = np.array((s*.45, .08, -1.45)), np.array((s*.49, .12, -1.90))
        tubo(m, [a, b], .10, METAL)
        tubo(m, [b - (b - a)*.04, b + (b - a)*.03], .075, GOMA)
        bola(m, (s*.42, .27, -1.62), (.14, .07, .07), DETALLE)   # focos traseros
        bola(m, (s*.36, -.02, 1.69), (.11, .09, .07), BLANCO)    # focos delanteros
    # parachoques
    tubo(m, [(-.92, -.26, 1.34), (-.66, -.27, 1.66), (0, -.27, 1.82), (.66, -.27, 1.66), (.92, -.26, 1.34)], .11, DETALLE)
    tubo(m, [(-.86, -.22, -1.55), (-.5, -.22, -1.76), (.5, -.22, -1.76), (.86, -.22, -1.55)], .10, METAL)
    # volante: aro inclinado, cruceta, centro y columna
    u = np.array((1., 0, 0)); v = np.array((0, .87, .49))
    aro = [VOL_C + VOL_R*(math.cos(a)*u + math.sin(a)*v) for a in np.linspace(0, 2*math.pi, 41)]
    tubo(m, aro, .058, GOMA, n=2)
    for a in (0, math.pi, -math.pi/2):
        tubo(m, [VOL_C, VOL_C + VOL_R*(math.cos(a)*u + math.sin(a)*v)], .035, METAL)
    bola(m, VOL_C, .085, DETALLE)
    tubo(m, [VOL_C, (0, .30, .74)], .05, METAL)
    return m


def rueda(s):
    """rueda centrada en su eje (x); s = lado. Goma redonda, llanta de color hundida y tapa"""
    m = Malla(); k = 32
    def torno(perfil, clase):   # perfil: (a lo largo del eje hacia afuera, radio)
        R = []
        for i in range(k):
            t = 2*math.pi*i/k
            R.append([(s*x, r*math.cos(t), r*math.sin(t)) for x, r in perfil])
        V = np.array(R).reshape(-1, 3); n = len(perfil); F = []
        for i in range(k):
            j = (i + 1) % k
            for q in range(n - 1):
                F += [(i*n + q, j*n + q, j*n + q + 1), (i*n + q, j*n + q + 1, i*n + q + 1)]
        m.add(V, F, clase)
    torno([(-.17, .22), (-.20, .29), (-.19, .35), (-.14, .39), (-.05, .40), (.05, .40), (.14, .39), (.19, .35), (.20, .29), (.17, .23)], GOMA)
    torno([(.17, .235), (.19, .215), (.185, .19), (.12, .175)], BLANCO)
    torno([(.12, .175), (.11, .10), (.15, .085), (.19, .06), (.205, .001)], DETALLE)
    torno([(-.17, .23), (-.12, .15), (-.12, .001)], METAL)
    for i in range(5):
        a = 2*math.pi*i/5
        tubo(m, [(s*.135, .07*math.cos(a), .07*math.sin(a)), (s*.155, .175*math.cos(a), .175*math.sin(a))], .032, DETALLE, k=10)
    return m


RUEDAS = [('wRL', 1, .92, -.99), ('wRR', -1, -.92, -.99), ('wFL', 1, .86, .70), ('wFR', -1, -.86, .70)]


def empacar(m, pivote=None):
    """al formato de GK_KART: el juego escala por 3.4 y baja .55"""
    V = np.array(m.V)
    Pn = (V + (0, .55, 0))/3.4 if pivote is None else V/3.4
    lo = Pn.min(0); sc = (Pn.max(0) - lo)/65535; sc[sc == 0] = 1
    enc = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
    F = np.array(m.F); i32 = len(Pn) > 65535
    return dict(lo=lo.tolist(), sc=sc.tolist(), pos=enc(((Pn - lo)/sc).round().astype('<u2')), nor=enc((np.array(m.N)*127).round().astype('i1')),
                cls=enc(np.array(m.C).astype('u1')), idx=enc(F.astype('<u4' if i32 else '<u2')), i32=int(i32), nv=len(Pn), nt=len(F))


def construir():
    piezas = [('body', None, carroceria())] + [(n, (x, -.17, z), rueda(s)) for n, s, x, z in RUEDAS]
    partes = []
    for nombre, piv, m in piezas:
        d = dict(n=nombre, **empacar(m, piv))
        if piv is not None: d['c'] = ((np.array(piv) + (0, .55, 0))/3.4).round(5).tolist()
        print(nombre, d['nt'], 'triangulos')
        partes.append(d)
    ruta = os.path.join(ROOT, 'assets', 'data', 'modelos.js')
    js = open(ruta, encoding='utf-8').read()
    j = js.index('const GK_KART='); k = js.index('\n', j)
    js = js[:j] + 'const GK_KART=' + json.dumps({'parts': partes}, separators=(',', ':')) + ';' + js[k:]
    open(ruta, 'w', encoding='utf-8').write(js)
    return piezas


def vista(piezas):
    import bpy, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from _lib import reset, mat, lights, cam_look, render, outdir
    sc = reset()
    cols = [mat('pinta', (.9, .2, .01), .3), mat('detalle', (1, .65, .02), .3), mat('blanco', (.8, .8, .8), .35),
            mat('goma', (.02, .02, .025), .6), mat('metal', (.35, .4, .5), .25, metal=.6)]
    for giro, dx in ((0.6, -2.3), (3.75, 2.3)):
        cg, sg = math.cos(giro), math.sin(giro)
        for nombre, piv, m in piezas:
            V = np.array(m.V) + (0 if piv is None else np.array(piv))
            W = [(dx - (cg*x + sg*z), -(-sg*x + cg*z), y + .56) for x, y, z in V]
            me = bpy.data.meshes.new(nombre); me.from_pydata(W, [], [tuple(map(int, f)) for f in m.F]); me.update()
            for c in cols: me.materials.append(c)
            C = np.array(m.C)
            me.polygons.foreach_set('material_index', [int(C[f[0]]) for f in m.F])
            me.polygons.foreach_set('use_smooth', [True]*len(m.F))
            sc.collection.objects.link(bpy.data.objects.new(nombre, me))
    lights(sc); cam_look(sc, (0, -13, 6.5), (0, 0, .5), 55)
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'kart_juego.png'), 960, 480, 32, False)


if __name__ == '__main__':
    p = construir()
    try:
        import bpy
    except ImportError:
        bpy = None
    if bpy: vista(p)
