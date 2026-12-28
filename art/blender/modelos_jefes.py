"""Escenarios propios de los duelos con jefes (assets/models/jefe_<n>.glb + previsualizacion).

Cada GLB trae: arco (cruza toda la pista), poste (adorno repetido a las orillas) y pedestal (para la
estatua del jefe). n: 0 Rayas, 1 El Gigante, 2 Chispa, 3 Marea, 4 Mazo, 5 Trueno.
La luz y los colores se hornean en una textura por escenario, igual que los elementos de cada mundo.
La calzada mide 19,2 de ancho: los arcos apoyan en x = +-14.
"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import bpy
from mathutils import Vector
from modelos_elementos import pintura, roca_, bloque, cono, tubo, hoja, unir, aligerar, hornear, plano, _obj

PI = math.pi
ANCHO, ALTO = 14.0, 11.0

def elipse(t, dx=0.0, dz=0.0, y=0.0):   # t de 0 (izquierda) a 1 (derecha)
    return Vector((-math.cos(t*PI)*(ANCHO + dx), y, math.sin(t*PI)*(ALTO + dz)))

def arco_tubo(m, r, dz=0.0, y=0.0, n=20, punta=1.0):
    return tubo([elipse(i/n, 0, dz, y) for i in range(n + 1)], r, m, punta, 8)

def bola(c, r, m, s=10):
    return sphere(tuple(c), (r, r, r), m, s, max(6, s*2//3))

def puntas(c, m, n, alto, r, semilla, apertura=.5):
    """racimo de cristales / puas"""
    R = random.Random(semilla); out = []; c = Vector(c)
    for k in range(n):
        a = R.uniform(0, 2*PI); inc = R.uniform(.05, apertura) if k else 0.0
        h = alto*(1 if not k else R.uniform(.4, .75))
        d = Vector((math.cos(a)*math.sin(inc), math.sin(a)*math.sin(inc), math.cos(inc)))
        base = c + Vector((d.x, d.y, 0))*r*1.6
        out += [cono(base, base + d*h*.78, r*(1 if not k else .7), m, r*(1 if not k else .7)*.8, 6),
                cono(base + d*h*.78, base + d*h, r*(1 if not k else .7)*.8, m, 0.0, 6)]
    return out

def rayo(c, alto, grueso, m):
    """rayo en zigzag plano, mirando al que viene por la pista"""
    pts = [(.15, 1.0), (-.28, .46), (.02, .46), (-.2, 0.0), (.34, .62), (.04, .62), (.34, 1.0)]
    V = []; n = len(pts); c = Vector(c)
    for y in (-grueso, grueso):
        V += [c + Vector((x*alto*.8, y, z*alto)) for x, z in pts]
    F = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return _obj('rayo', V, F, m, False)

def fuegos(c, r, h, m, m2):
    out = []
    for k in range(6):
        a = k*PI/3; d = Vector((math.cos(a), math.sin(a), 0))
        base = Vector(c) + d*r*.55
        out.append(cono(base, base + d*r*.35 + Vector((0, 0, h*(.55 + .25*(k % 3)))), r*.42, m, 0.0, 6))
    out.append(cono(c, Vector(c) + Vector((0, 0, h*1.25)), r*.55, m2, 0.0, 8))
    return out

def base_redonda(m, m2):
    return [cyl((0, 0, .45), 3.6, .9, m, verts=20), cyl((0, 0, 1.3), 2.9, .8, m2, verts=20), cyl((0, 0, 1.95), 2.3, .5, m, verts=20)]

def concha(c, r, m, m2):
    """concha en abanico, mirando a la pista"""
    c = Vector(c); out = []
    for k in range(9):
        a = math.radians(10 + 20*k)
        fin = c + Vector((math.cos(a)*r, 0, math.sin(a)*r))
        out.append(tubo([c, c.lerp(fin, .6) + Vector((0, -.18, 0)), fin], r*.11, m if k % 2 else m2, 1.9, 6))
    out.append(bola(c, r*.22, m2))
    return out

def coral(c, h, m, semilla):
    R = random.Random(semilla); out = []; c = Vector(c)
    for k in range(5):
        a = R.uniform(0, 2*PI); d = Vector((math.cos(a), math.sin(a), 0))
        p = [c, c + d*h*.2 + Vector((0, 0, h*.45)), c + d*h*.34 + Vector((0, 0, h*R.uniform(.75, 1.0)))]
        out += [tubo(p, h*.075, m, .7, 6), bola(p[-1], h*.085, m, 8)]
    return out

# ---------------------------------------------------------------- los seis escenarios
def salar():      # Rayas: cristales de sal turquesa y rosa
    sal = pintura('sal', (1, .95, .92), (.90, .80, .86), esc=1.2)
    tur = pintura('turquesa', (.05, .80, .80), (.03, .52, .72), esc=1.5, brillo=.45)
    ros = pintura('rosa', (1, .34, .62), (.82, .18, .52), esc=1.5, brillo=.45)
    arco = [arco_tubo(sal, .85)]
    for i in range(1, 12):
        t = i/12; p = elipse(t, 0, .5)
        nrm = Vector((-math.cos(t*PI), 0, math.sin(t*PI)))
        h = 2.6 if i == 6 else 1.7
        arco += [cono(p, p + nrm*h, .55, tur if i % 2 else ros, 0.0, 6), bola(p, .55, sal)]
        if i % 3 == 0: arco.append(cono(elipse(t, 0, -.5), elipse(t, 0, -1.9), .34, ros, 0.0, 6))
    for s in (-1, 1):
        arco += puntas((s*ANCHO, 0, 0), tur, 5, 4.6, .8, 3 + s) + puntas((s*(ANCHO + 1.6), -.6, 0), ros, 4, 2.8, .5, 9 + s)
        arco.append(roca_((s*ANCHO, 0, .2), (2.3, 1.9, .9), sal, 4 + s, .18, 2, False, True))
    poste = puntas((0, 0, .3), tur, 5, 5.4, .62, 21) + puntas((1.1, -.3, .2), ros, 4, 2.6, .42, 22)
    poste.append(roca_((0, 0, .15), (1.7, 1.5, .65), sal, 23, .2, 2, False, True))
    return arco, poste, base_redonda(sal, tur)

def garganta():   # El Gigante: costillas y calaveras sobre arenisca
    hueso = pintura('hueso', (1, .93, .74), (.90, .76, .52), esc=1.6)
    piedra = pintura('arenisca', (.82, .30, .10), (.60, .18, .06), esc=1.4, bandas=((1, .62, .26), 7))
    hueco = pintura('hueco', (.20, .06, .03))
    def calavera(c, e):
        c = Vector(c)
        out = [sphere(tuple(c), (1.25*e, 1.05*e, 1.0*e), hueso, 14, 10), sphere(tuple(c + Vector((0, -.85*e, -.5*e))), (.75*e, .8*e, .55*e), hueso, 12, 8)]
        for s in (-1, 1):
            out.append(sphere(tuple(c + Vector((s*.5*e, -.88*e, .12*e))), (.34*e, .22*e, .34*e), hueco, 10, 8))
            out.append(cono(c + Vector((s*.85*e, 0, .5*e)), c + Vector((s*2.1*e, -.5*e, 1.5*e)), .36*e, hueso, 0.0, 7))
        for k in range(5):
            p = c + Vector(((k - 2)*.3*e, -1.42*e, -.82*e)); out.append(cono(p, p - Vector((0, 0, .45*e)), .13*e, hueso, 0.0, 5))
        return out
    arco = [arco_tubo(hueso, .55)]
    for i in range(1, 16):
        t = i/16; p = elipse(t)
        arco.append(bola(p, .82, hueso, 8))
        if i not in (7, 8, 9):
            for y in (-1, 1):
                q = elipse(t, -.6, -2.4, y*1.5)
                arco.append(tubo([p, (p + q)*.5 + Vector((0, y*1.6, .5)), q], .34, hueso, .2, 6))
    arco += calavera((0, -.3, ALTO + .2), 1.5)
    for s in (-1, 1):
        arco += [roca_((s*ANCHO, 0, .9), (2.2, 2.0, 1.5), piedra, 31 + s, .12, 3, False, True, .3),
                 roca_((s*ANCHO, 0, 2.6), (1.5, 1.4, .9), piedra, 33 + s, .14, 2, False, False, .3)]
    poste = [roca_((0, 0, .8), (1.3, 1.2, 1.4), piedra, 41, .14, 3, False, True, .3)] + calavera((0, 0, 3.0), 1.05)
    return arco, poste, base_redonda(piedra, hueso)

def nido():       # Chispa: nido de ramas con rayos y huevos
    rama = pintura('rama', (.62, .34, .12), (.40, .20, .07), esc=3)
    luz = pintura('rayo', (1, .90, .08), (1, .66, .02), esc=1, brillo=.9)
    huevo = pintura('huevo', (.55, .35, 1), (.36, .20, .82), esc=2, motas=((.90, .95, 1), 3, .25), brillo=.3)
    R = random.Random(5); arco = []
    for k in range(3):
        arco.append(tubo([elipse(i/24, R.uniform(-.4, .4), R.uniform(-.5, .5), .55*math.sin(i*.9 + k*2.1)) for i in range(25)], .42, rama, 1, 6))
    for i in range(1, 8):
        p = elipse(i/8, 0, .2); h = 3.4 if i == 4 else 2.2
        arco.append(rayo(p, h, .22, luz))
    for s in (-1, 1):
        for k in range(9):
            a = k*2*PI/9; arco.append(tubo([(s*ANCHO + math.cos(a)*2.3, math.sin(a)*2.3, .5), (s*ANCHO + math.cos(a + 1.5)*2.3, math.sin(a + 1.5)*2.3, 1.0)], .34, rama, .8, 6))
        for k in range(3):
            a = k*2.1; arco.append(sphere((s*ANCHO + math.cos(a)*.9, math.sin(a)*.9, 1.5), (.7, .7, .92), huevo, 12, 9))
    poste = [tubo([(0, 0, 0), (.3, 0, 2.2), (-.1, 0, 4.0)], .36, rama, .7, 6), rayo((0, 0, 3.8), 2.8, .24, luz),
             sphere((.9, -.5, .7), (.55, .55, .72), huevo, 12, 9)]
    for k in range(6):
        a = k*PI/3; poste.append(tubo([(math.cos(a)*1.4, math.sin(a)*1.4, .2), (math.cos(a + 1.8)*1.4, math.sin(a + 1.8)*1.4, .6)], .24, rama, .8, 6))
    return arco, poste, base_redonda(rama, luz)

def bahia():      # Marea: conchas, corales y burbujas
    roca = pintura('roca_mar', (.10, .46, .58), (.05, .30, .46), esc=1.4)
    perla = pintura('perla', (.95, .98, 1), (.78, .90, 1), esc=2, brillo=.4)
    cor = pintura('coral', (1, .34, .30), (.90, .18, .30), esc=2, brillo=.3)
    nac = pintura('nacar', (1, .72, .46), (1, .52, .40), esc=2, brillo=.3)
    agua = pintura('agua', (.20, .85, .92), (.05, .62, .86), esc=1.3, bandas=((.85, 1, 1), 5), brillo=.35)
    arco = [arco_tubo(agua, .75), arco_tubo(perla, .24, -1.1)]
    for i in range(1, 12):
        t = i/12
        if i == 6: continue
        arco.append(bola(elipse(t, 0, .95 if i % 2 else -.1), .62 if i % 2 else .42, perla))
        if i % 2 == 0: arco += coral(elipse(t, 0, .3), 2.0, cor, 50 + i)
    arco += concha((0, -.2, ALTO - .3), 3.0, nac, cor)
    for s in (-1, 1):
        arco.append(roca_((s*ANCHO, 0, .6), (2.3, 2.0, 1.4), roca, 51 + s, .2, 3, False, True))
        arco += coral((s*(ANCHO + 1.2), -.8, 1.2), 3.2, cor, 55 + s) + coral((s*(ANCHO - .6), .9, 1.4), 2.4, nac, 57 + s)
        arco += concha((s*ANCHO, -1.9, .5), 1.6, nac, perla)
    poste = [roca_((0, 0, .35), (1.4, 1.3, .8), roca, 61, .2, 2, False, True)] + coral((.3, .2, .6), 3.6, cor, 62)
    poste += concha((-.4, -1.0, .8), 1.7, nac, perla) + [bola((-.6, .3, 4.0), .35, perla), bola((.9, -.2, 4.8), .24, perla)]
    return arco, poste, base_redonda(roca, nac)

def cumbre():     # Mazo: pilares de maza de piedra y braseros
    piedra = pintura('granito', (.62, .50, .46), (.42, .32, .34), esc=1.5)
    oscura = pintura('granito_osc', (.34, .24, .28), (.22, .15, .20), esc=1.5)
    hueso = pintura('hueso', (1, .93, .74), (.90, .76, .52), esc=1.6)
    nar = pintura('fuego', (1, .42, .02), (1, .22, .0), esc=1, brillo=.9)
    ama = pintura('fuego_claro', (1, .86, .12), brillo=1.0)
    def maza(c, r):
        c = Vector(c); out = [roca_(tuple(c), (r, r, r*.95), oscura, 71, .12, 2, False)]
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (.7, 0, .7), (-.7, 0, .7), (.7, 0, -.7), (-.7, 0, -.7), (0, -1, 0), (0, 1, 0)):
            d = Vector(d).normalized(); out.append(cono(c + d*r*.8, c + d*r*1.75, r*.28, hueso, 0.0, 6))
        return out
    arco = []
    for s in (-1, 1):
        for k, (z, a) in enumerate(((1.1, 3.4), (3.2, 2.9), (5.2, 2.6), (7.1, 2.3))):
            arco.append(bloque((s*ANCHO, 0, z), (a, a*.85, 2.0), piedra if k % 2 else oscura, .28, (0, 0, .12*s*(1 if k % 2 else -1))))
        arco += maza((s*ANCHO, 0, 9.4), 1.45)
    n = 11
    for i in range(n):
        x = -ANCHO + 1.6 + i*(2*ANCHO - 3.2)/(n - 1)
        arco.append(bloque((x, 0, 9.0 + 1.3*math.sin(PI*i/(n - 1))), (2.75, 1.7, 1.5), piedra if i % 2 else oscura, .22, (0, -.13*math.cos(PI*i/(n - 1)), 0)))
    arco += maza((0, 0, 12.2), 1.2)
    poste = [cyl((0, 0, 1.6), .55, 3.2, oscura, verts=10), cyl((0, 0, .25), 1.2, .5, piedra, verts=12),
             cono((0, 0, 3.0), (0, 0, 4.2), .6, piedra, 1.45, 12)] + fuegos((0, 0, 4.1), 1.25, 2.2, nar, ama)
    return arco, poste, base_redonda(oscura, piedra) + [o for s in (-1, 1) for o in fuegos((s*3.0, 0, .9), .7, 1.5, nar, ama)]

def crater():     # Trueno: roca volcanica con lava y rayos
    lava = pintura('volcan', (.20, .09, .16), (.10, .04, .10), esc=1.5, grietas=((1, .34, .0), 1.1))
    nar = pintura('lava', (1, .42, .02), (1, .16, .0), esc=1, brillo=.9)
    ama = pintura('rayo', (1, .92, .20), brillo=1.0)
    R = random.Random(8); arco = []
    for i in range(0, 17):
        p = elipse(i/16); r = 1.35 if i % 2 else 1.7
        if i in (0, 16): r = 2.4
        arco.append(roca_(tuple(p), (r, r, r), lava, 80 + i, .22, 2, False))
        if 0 < i < 16 and i % 2 == 0:
            nrm = Vector((-math.cos(i/16*PI), 0, math.sin(i/16*PI)))
            arco.append(cono(p + nrm, p + nrm*R.uniform(2.8, 3.8), .6, lava, 0.0, 6))
        if 0 < i < 16 and i % 4 == 2: arco.append(rayo(p + Vector((0, -.3, -3.8)), 2.6, .2, ama))
    for s in (-1, 1):
        for k, z in enumerate((1.0, 3.0)):
            arco.append(roca_((s*ANCHO, 0, z - .6), (2.5 - k*.5, 2.2 - k*.4, 1.5), lava, 91 + k + s, .2, 2, False, k == 0))
        arco += fuegos((s*(ANCHO + 1.8), -1.2, 0), 1.0, 2.4, nar, ama)
    poste = puntas((0, 0, 0), lava, 4, 6.2, .9, 95, .35) + fuegos((1.3, -.9, 0), .75, 1.7, nar, ama)
    return arco, poste, base_redonda(lava, nar)

ESCENARIOS = [salar, garganta, nido, bahia, cumbre, crater]

def preview(n, objs):
    sc = bpy.context.scene; vistos = set()
    for o in objs:
        for m in o.data.materials:
            if m.name in vistos: continue
            vistos.add(m.name); nd = m.node_tree.nodes
            plano(m, None, next((x for x in nd if x.type == 'TEX_IMAGE'), None))
    por = {o.name: o for o in objs}
    por['arco'].location = (0, 4, 0); por['poste'].location = (-7, -2, 0); por['pedestal'].location = (6, -2, 0)
    w = sc.world.node_tree.nodes['Background']
    w.inputs['Color'].default_value = (.33, .58, .95, 1); w.inputs['Strength'].default_value = 1
    cam_look(sc, (6, -46, 13), (0, 0, 5.5), 50)
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'jefe_%d.png' % n), 640, 420, 32, False)

for n, f in enumerate(ESCENARIOS):
    reset(); random.seed(5)
    grupos = f()
    objs = [unir(g, nombre) for g, nombre in zip(grupos, ('arco', 'poste', 'pedestal'))]
    for o, maximo in zip(objs, (3600, 1100, 700)):
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if tris > maximo*1.25: aligerar(o, maximo/tris)
    hornear(objs, paso=45)   # separados: el arco mide 30 de ancho y taparia a los demas
    export_glb('jefe_%d' % n)
    for o in objs: print(n, o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), 'triangulos')
    preview(n, objs)
