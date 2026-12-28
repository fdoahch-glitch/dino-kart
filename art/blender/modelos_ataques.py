"""Ataques propios de cada mundo (assets/models/atq_<mundo>.glb + previsualizacion).

Cada GLB trae: hueso (se lanza), trampa (se deja atras), podrido (huevo que se lanza) y meteoro.
La forma base es la misma en los cinco, para reconocer el ataque; cambian color y adornos.
Ejes: Z arriba, el hueso va a lo largo de Y. Luz y color horneados en una textura por mundo.
"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import bpy
from mathutils import Vector
from modelos_elementos import (pintura, roca_, cono, tubo, unir, aligerar, hornear, plano, reed, cactus,
                               helecho, amonite, cristales, nieve)

PI = math.pi

def bola(c, r, m, s=12): return sphere(tuple(c), (r, r, r), m, s, max(6, s*2//3))

def hueso_base(m):
    out = [tubo([(0, -.55, 0), (0, 0, 0), (0, .55, 0)], .13, m, 1, 10)]
    for y in (-.6, .6):
        for x in (-.14, .14): out.append(bola((x, y, 0), .2, m))
    return out

def charco(m, borde, semilla, r=.85):
    """trampa: mancha baja e irregular con un borde de gotas"""
    out = [roca_((0, 0, -.25), (r, r, .24), m, semilla, .14, 3, True)]
    R = random.Random(semilla)
    for k in range(9):
        a = k*2*PI/9
        out.append(bola((math.cos(a)*r*.98, math.sin(a)*r*.98, -.3), R.uniform(.12, .2), borde, 8))
    return out

def huevo_base(m):
    o = sphere((0, 0, 0), (.38, .38, .5), m, 20, 14)
    for v in o.data.vertices:
        k = 1 - .16*v.co.z; v.co.x *= k; v.co.y *= k
    return o

def alrededor(n, r, z, largo, grueso, m, alza=.4):
    out = []
    for k in range(n):
        a = k*2*PI/n; d = Vector((math.cos(a), math.sin(a), alza)).normalized(); p = Vector((math.cos(a)*r, math.sin(a)*r, z))
        out.append(cono(p, p + d*largo, grueso, m, 0.0, 6))
    return out

def puas_bola(r, m, largo, grueso):
    out = []
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (.7, .7, .2), (-.7, -.7, .2), (.6, -.6, -.5), (-.6, .6, -.5), (0, 0, -1)):
        d = Vector(d).normalized(); out.append(cono(d*r*.85, d*(r + largo), grueso, m, 0.0, 6))
    return out

def cola_fuego(c1, c2, r=1.0):
    """llamas hacia arriba: el meteoro cae del cielo"""
    a = pintura('llama_a', c1, brillo=.9); b = pintura('llama_b', c2, brillo=1.0); out = []
    for k in range(7):
        g = k*2*PI/7; base = Vector((math.cos(g)*r*.75, math.sin(g)*r*.75, .45))
        out.append(cono(base, base + Vector((math.cos(g)*.35, math.sin(g)*.35, 1.3 + .5*(k % 3))), .42, a if k % 2 else b, 0.0, 7))
    out.append(cono((0, 0, .7), (0, 0, 3.3), .75, a, 0.0, 9))
    return out

def hornitos():
    h = pintura('hueso', (1, .96, .86), (.92, .84, .70), esc=3)
    sal = pintura('sal', (.96, .90, .88), (.82, .74, .80), esc=2)
    agua = pintura('salmuera', (.05, .78, .76), (.03, .52, .68), esc=2, brillo=.35)
    ver = pintura('huevo_p', (.42, .70, .30), (.24, .50, .26), esc=3, motas=((.78, .88, .18), 6, .3), brillo=.15)
    rosa = pintura('met', (1, .62, .72), (.88, .42, .58), esc=2)
    hueso = hueso_base(h) + cristales(0, -.62, .1, 3, .55) + cristales(0, .62, .1, 3, .55, ((1, .34, .62), (1, .7, .85)))
    trampa = charco(agua, sal, 3) + cristales(0, 0, -.12, 5, .8)
    pod = [huevo_base(ver)] + reed(0, 0, -.5, 7, .45, punta=False)
    met = [roca_((0, 0, 0), (1.25, 1.25, 1.15), rosa, 5, .16, 3, False)] + cristales(0, 0, .7, 6, 1.4) + puas_bola(1.15, pintura('pua', (.2, .9, .9), brillo=.3), .6, .26) + cola_fuego((1, .42, .62), (1, .86, .5))
    return hueso, trampa, pod, met

def tolar():
    h = pintura('hueso', (1, .90, .66), (.92, .72, .44), esc=3)
    rojo = pintura('rojo', (.86, .18, .05), (.64, .08, .03), esc=3)
    miel = pintura('resina', (1, .40, .02), (.80, .22, .01), esc=2, brillo=.35)
    are = pintura('arenisca', (.84, .34, .10), (.62, .20, .07), esc=2, bandas=((1, .66, .30), 9))
    esp = pintura('espina', (1, .94, .70))
    hueso = hueso_base(h) + [cyl((0, y, 0), .175, .12, rojo, (PI/2, 0, 0), 12) for y in (-.3, 0, .3)] + [cono((0, y, .1), (0, y, .42), .07, esp, 0.0, 6) for y in (-.16, .16)]
    trampa = charco(miel, are, 8) + cactus(0, 0, -.2, .75)
    pod = [huevo_base(pintura('huevo_p', (.78, .42, .10), (.54, .24, .05), esc=3, motas=((.30, .42, .08), 6, .3), brillo=.15))] + alrededor(8, .36, .05, .24, .06, esp) + alrededor(5, .26, .3, .2, .05, esp, 1.1)
    lava = pintura('met', (.52, .16, .07), (.34, .09, .05), esc=2, grietas=((1, .42, .0), 1.6))
    met = [roca_((0, 0, 0), (1.4, 1.4, 1.3), lava, 9, .18, 3, False, escalon=.42)] + puas_bola(1.25, are, .5, .32) + cola_fuego((1, .22, .01), (1, .76, .06))
    return hueso, trampa, pod, met

def toqui():
    h = pintura('hueso', (.98, .93, .72), (.82, .74, .48), esc=3, musgo=((.28, .66, .08), .45))
    hoj = pintura('liana', (.12, .48, .10), (.30, .66, .10), esc=4)
    barro = pintura('barro', (.30, .66, .06), (.16, .42, .04), esc=2, brillo=.25)
    bas = pintura('basalto', (.20, .22, .26), (.09, .10, .13), esc=2.4, musgo=((.28, .66, .08), .55))
    liana = [(math.cos(i*.9)*.17, -.45 + i*.075, math.sin(i*.9)*.17) for i in range(13)]
    hueso = hueso_base(h) + [tubo(liana, .045, hoj)] + helecho(0, .62, .1, 5, .38)
    trampa = charco(barro, bas, 14) + helecho(0, 0, -.12, 9, .85)
    pod = [huevo_base(pintura('huevo_p', (.46, .60, .12), (.24, .40, .06), esc=3, motas=((.90, .95, .30), 5, .3), musgo=((.12, .44, .08), .45), brillo=.12))] + helecho(0, 0, -.46, 7, .42)
    lava = pintura('met', (.16, .14, .16), (.07, .06, .09), esc=2, grietas=((1, .24, .0), 1.7))
    met = [roca_((0, 0, 0), (1.4, 1.4, 1.3), lava, 15, .2, 3, False)] + puas_bola(1.25, bas, .55, .34) + cola_fuego((1, .12, .0), (1, .56, .02))
    return hueso, trampa, pod, met

def loma():
    h = pintura('hueso', (.94, .97, 1), (.74, .84, .94), esc=3)
    goma = pintura('mar', (.10, .46, .96), (.05, .28, .76), esc=2, bandas=((.62, .88, 1), 8), brillo=.3)
    bol = pintura('bolon', (.44, .54, .62), (.28, .36, .46), esc=2.2, motas=((1, .56, .06), 3.2, .3))
    hueso = hueso_base(h) + amonite((0, -.62, .22), .28) + amonite((0, .62, .22), .28, giro=PI)
    trampa = charco(goma, bol, 19) + amonite((0, 0, .18), .52, (1, .80, .48))
    pod = [huevo_base(pintura('huevo_p', (.30, .40, .80), (.20, .22, .58), esc=3, motas=((.96, .56, .80), 6, .3), brillo=.15))] + amonite((0, -.42, 0), .2)
    met = [roca_((0, 0, 0), (1.4, 1.4, 1.3), bol, 23, .12, 4, True)] + amonite((0, -1.4, 0), .75) + amonite((1.35, .3, .2), .55, giro=PI/2) + amonite((-1.35, .3, -.1), .55, giro=PI/2) + cola_fuego((.08, .50, 1), (.55, .95, 1))
    return hueso, trampa, pod, met

def guido():
    h = pintura('hueso', (.90, .96, 1), (.66, .80, 1), esc=3, brillo=.12)
    hielo = pintura('hielo', (.56, .82, 1), (.34, .58, .96), esc=2, brillo=.35)
    piz = pintura('pizarra', (.36, .34, .50), (.20, .19, .32), esc=2.6, musgo=((.95, .98, 1), .6))
    hueso = hueso_base(h) + [cono((x, y, .1), (x*2.6, y*1.18, z), .09, hielo, 0.0, 6) for y in (-.62, .62) for x, z in ((0, .62), (.14, .42), (-.14, .42))]
    trampa = charco(hielo, piz, 27) + [cono((x, y, -.2), (x*1.3, y*1.3, h_), .16, hielo, 0.0, 6) for x, y, h_ in ((0, 0, .75), (.35, .15, .4), (-.3, .22, .45), (-.1, -.38, .35), (.3, -.3, .3))]
    pod = [huevo_base(pintura('huevo_p', (.62, .24, .72), (.40, .12, .56), esc=3, motas=((1, .52, .12), 6, .26), brillo=.15)), nieve((0, 0, .38), (.28, .28, .17), 66)]
    met = [roca_((0, 0, 0), (1.4, 1.4, 1.3), hielo, 29, .2, 2, False)] + puas_bola(1.25, pintura('pua', (.90, .97, 1), brillo=.25), .7, .32) + [nieve((0, 0, 1.0), (.95, .95, .45), 67)] + cola_fuego((.62, .20, 1), (.60, .90, 1))
    return hueso, trampa, pod, met

MUNDOS = dict(hornitos=hornitos, tolar=tolar, toqui=toqui, loma=loma, guido=guido)
NOMBRES = ('hueso', 'trampa', 'podrido', 'meteoro')

def preview(ident, objs):
    sc = bpy.context.scene; vistos = set()
    for o in objs:
        for m in o.data.materials:
            if m.name in vistos: continue
            vistos.add(m.name); plano(m, None, next((x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE'), None))
    por = {o.name: o for o in objs}
    por['hueso'].location = (-4.4, 0, .9); por['hueso'].rotation_mode = 'XYZ'; por['hueso'].rotation_euler = (0, 0, math.radians(70)); por['hueso'].scale = (1.5,)*3
    por['trampa'].location = (-1.7, 0, .7); por['trampa'].scale = (1.4,)*3
    por['podrido'].location = (.9, 0, .9); por['podrido'].scale = (1.8,)*3
    por['meteoro'].location = (4.2, 0, 1.3)
    w = sc.world.node_tree.nodes['Background']
    w.inputs['Color'].default_value = (.33, .58, .95, 1); w.inputs['Strength'].default_value = 1
    cam_look(sc, (0, -19, 7), (0, 0, 1.7), 60)
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'atq_%s.png' % ident), 640, 340, 32, False)

for ident, f in MUNDOS.items():
    reset(); random.seed(5)
    objs = [unir(g, n) for g, n in zip(f(), NOMBRES)]
    for o, maximo in zip(objs, (900, 1100, 700, 1400)):
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if tris > maximo*1.2: aligerar(o, maximo/tris)
    hornear(objs, 1024, 8)   # a 512 los bordes entre islas se manchan; el optimizador la reduce
    export_glb('atq_' + ident)
    for o in objs: print(ident, o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), 'triangulos')
    preview(ident, objs)
