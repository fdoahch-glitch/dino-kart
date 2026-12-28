"""Modelos de las mejoras (assets/models/mejoras.glb + previsualizacion): peligros, items nuevos y atajo.

geiser (boca), chorro (agua que sube), remolino, raiz, hoja, liana (largo 1 a lo largo de Y),
cascaron, bomba (huevo explosivo), atajo (letrero con flechas hacia arriba). Ejes: Z arriba.
Luz y color horneados en una sola textura, como los ataques.
"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import bpy
from mathutils import Vector
from modelos_elementos import pintura, roca_, cono, tubo, unir, aligerar, hornear, plano, hoja, bloque

PI = math.pi
def bola(c, r, m, s=10): return sphere(tuple(c), (r, r, r), m, s, max(6, s*2//3))

def geiser():
    p = pintura('g_roca', (.72, .50, .34), (.48, .30, .22), esc=2)
    a = pintura('g_agua', (.20, .80, .86), (.08, .56, .78), esc=2, brillo=.35)
    out = [sphere((0, 0, .08), (1.0, 1.0, .12), a, 18, 8)]
    for k in range(9):
        g = k*2*PI/9; out.append(roca_((math.cos(g)*1.15, math.sin(g)*1.15, .18), (.48, .48, .36), p, 30 + k, .18, 2, True))
    return out

def chorro():
    a = pintura('c_agua', (.55, .95, 1), (.20, .72, .95), esc=2.5, brillo=.6)
    e = pintura('c_espuma', (1, 1, 1), (.80, .95, 1), esc=3, brillo=.7)
    out = [cono((0, 0, 0), (0, 0, 3.4), .75, a, .45, 12, True), bola((0, 0, 3.5), .75, e, 14)]
    for k in range(8):
        g = k*2*PI/8; out.append(bola((math.cos(g)*.8, math.sin(g)*.8, 3.1 + .35*(k % 2)), .3, e))
    return out

def remolino():
    a = pintura('r_arena', (1, .84, .50), (.92, .62, .28), esc=2.5, brillo=.3)
    b = pintura('r_claro', (1, .95, .76), (.98, .82, .52), esc=3, brillo=.4)
    out = []
    for h in range(3):
        pts = []
        for i in range(34):
            t = i/33; g = t*PI*5 + h*2*PI/3; r = .3 + 1.25*t
            pts.append((math.cos(g)*r, math.sin(g)*r, t*3.4))
        out.append(tubo(pts, .12, a if h else b, 1.9, 6))
    return out

def raiz():
    m = pintura('z_madera', (.52, .30, .12), (.32, .17, .07), esc=3, musgo=((.28, .66, .08), .5))
    out = []
    for k, (dx, h) in enumerate(((-.7, 1.0), (.15, 1.55), (.85, .8))):
        pts = [(dx - .55 + 1.1*i/12, math.sin(i*.8 + k)*.18, -.2 + math.sin(PI*i/12)*h) for i in range(13)]
        out.append(tubo(pts, .3, m, .55, 8))
    return out

def hoja_item():
    m = pintura('h_verde', (.25, .72, .12), (.10, .46, .08), esc=3, brillo=.2)
    out = [hoja((0, 0, 0), k*2*PI/7, 1.3, .3, m, .7, 1.0) for k in range(7)]
    return out + [bola((0, 0, .08), .2, pintura('h_centro', (1, .80, .20), brillo=.3))]

def liana():
    m = pintura('l_verde', (.20, .58, .10), (.40, .74, .14), esc=4)
    f = pintura('l_flor', (1, .40, .62), brillo=.3)
    pts = [(math.cos(i*1.4)*.07, i/20, math.sin(i*1.4)*.07) for i in range(21)]
    return [tubo(pts, .11, m, 1, 7), bola((0, 1, 0), .24, f)]

def cascaron():
    m = pintura('e_cascara', (1, .95, .80), (.95, .84, .60), esc=3, motas=((.60, .80, .30), 5, .28), brillo=.15)
    out = [sphere((0, 0, .1), (.85, .85, .34), m, 20, 12)]
    for k in range(9):
        g = k*2*PI/9
        out.append(cono((math.cos(g)*.7, math.sin(g)*.7, .2), (math.cos(g)*.78, math.sin(g)*.78, .75 + .2*(k % 2)), .26, m, 0.0, 4))
    return out

def bomba():
    m = pintura('b_huevo', (1, .34, .10), (.86, .14, .06), esc=3, motas=((1, .86, .20), 5, .3), brillo=.2)
    o = sphere((0, 0, 0), (.45, .45, .58), m, 20, 14)
    ll = pintura('b_mecha', (1, .80, .10), brillo=.9)
    return [o, cono((0, 0, .5), (0, 0, 1.0), .16, ll, 0.0, 7), bola((0, 0, .55), .14, ll)]

def atajo():
    tab = pintura('s_piedra', (.20, .44, .90), (.10, .28, .70), esc=2)
    fl = pintura('s_flecha', (1, .86, .12), (1, .62, .04), esc=2, brillo=.8)
    hu = pintura('s_hueso', (1, .95, .84), (.90, .80, .64), esc=3)
    out = [bloque((0, 0, 2.6), (2.4, .3, 2.8), tab, .18)]
    for x in (-1.25, 1.25):
        out += [tubo([(x, 0, 0), (x, 0, 4.1)], .16, hu, 1, 8), bola((x, 0, 4.15), .26, hu)]
    for y in (-.2, .2):
        for z in (1.6, 2.4, 3.2):
            out.append(tubo([(-.7, y, z), (0, y, z + .6), (.7, y, z)], .15, fl, 1, 6))
    return out

PIEZAS = (('geiser', geiser, 900), ('chorro', chorro, 700), ('remolino', remolino, 900), ('raiz', raiz, 800),
          ('hoja', hoja_item, 400), ('liana', liana, 400), ('cascaron', cascaron, 500), ('bomba', bomba, 400), ('atajo', atajo, 900))

reset(); random.seed(7)
objs = [unir(f(), n) for n, f, _ in PIEZAS]
for o, (_, _, maximo) in zip(objs, PIEZAS):
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > maximo*1.2: aligerar(o, maximo/tris)
hornear(objs, 1024, 10)
export_glb('mejoras')
for o in objs: print(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), 'triangulos')

sc = bpy.context.scene; vistos = set()
for o in objs:
    for m in o.data.materials:
        if m.name not in vistos:
            vistos.add(m.name); plano(m, None, next((x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE'), None))
for i, o in enumerate(objs):
    o.location = (-7 + 3.5*(i % 5), 0, 4.6 if i < 5 else 0)
objs[5].rotation_euler = (0, 0, math.radians(90)); objs[5].scale = (2.6,)*3; objs[5].location.x += 1.3
w = sc.world.node_tree.nodes['Background']
w.inputs['Color'].default_value = (.33, .58, .95, 1); w.inputs['Strength'].default_value = 1
cam_look(sc, (0, -28, 8), (0, 0, 3.6), 55)
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'mejoras.png'), 640, 360, 32, False)
