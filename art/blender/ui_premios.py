"""Premios: copas, estrella, huevos (cofres) y podio de piedra. Sale assets/ui/*.webp con fondo transparente."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
from mathutils import Vector

OUT = outdir('assets', 'ui')

def escena():
    sc = reset()
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.8, .88, 1, 1); bg.inputs['Strength'].default_value = .7
    for rot, e in (((math.radians(45), 0, math.radians(-35)), 2.6), ((math.radians(65), 0, math.radians(60)), .9)):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = (1, .95, .86); l.angle = .3
        o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = rot
    return sc

def foto(sc, nombre, ancho, alto, escala, centro=(0, 0, 0), elev=8):
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = escala
    o = bpy.data.objects.new('c', cam); sc.collection.objects.link(o)
    e = math.radians(elev)
    o.location = Vector(centro) + Vector((0, -math.cos(e), math.sin(e))) * 20
    o.rotation_euler = (math.radians(90) - e, 0, 0); sc.camera = o
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 90
    render(sc, os.path.join(OUT, nombre + '.webp'), ancho, alto, 40)

def torno(perfil, m, seg=48):
    """Sólido de revolución a partir de puntos (radio, z)."""
    V, F = [], []
    for r, z in perfil:
        for i in range(seg):
            a = i / seg * math.tau; V.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(perfil) - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            F.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new('t'); me.from_pydata(V, [], F); me.update()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); return o

def hueso(a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    cyl((a + b) / 2, r, d.length, m, d.to_track_quat('Z', 'Y').to_euler())
    lado = d.normalized().orthogonal().normalized() * r * .9
    for p in (a, b):
        sphere(p + lado, (r * 1.35,) * 3, m); sphere(p - lado, (r * 1.35,) * 3, m)

def caja(loc, dim, m, borde=.12):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = dim; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = borde; bv.segments = 5
    o.data.materials.append(m); smooth(o); return o

def texto(s, loc, tam, m):
    cu = bpy.data.curves.new(s, 'FONT'); cu.body = s; cu.size = tam; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .06; cu.offset = .02; cu.bevel_depth = .02
    t = bpy.data.objects.new(s, cu); bpy.context.scene.collection.objects.link(t); cu.materials.append(m)
    t.location = loc; t.rotation_euler = (math.radians(90), 0, 0)

# ---- copas
def copa(nombre, color):
    sc = escena()
    oro = mat('metal', color, .22, metal=.85)
    torno([(0, -1.5), (.85, -1.5), (.85, -1.25), (.5, -1.15), (.2, -.9), (.17, -.45), (.34, -.3), (.8, .05), (1.02, .6), (1.08, 1.25), (1.16, 1.34), (1.08, 1.42), (.96, 1.3), (.9, .7), (.6, .2), (0, .1)], oro)
    piedra = mat('piedra', (.33, .24, .17), .8, bump=.5)
    caja((0, 0, -1.72), (1.9, 1.5, .46), piedra)
    marfil = mat('hueso', (.95, .88, .7), .45)
    for s in (-1, 1):
        hueso((s * 1.0, 0, 1.05), (s * 1.5, 0, .75), .11, marfil)
        hueso((s * 1.5, 0, .75), (s * .75, 0, .1), .11, marfil)
    estrella_en((0, -1.08, .72), .36, mat('brillo', (1, .97, .8), .3, emit=(1, .9, .5), emit_s=.6))
    foto(sc, nombre, 384, 384, 4.1, (0, 0, -.2))

# ---- estrella
def estrella_en(loc, r, m, grueso=None):
    g = grueso or r * .22
    V = []
    for y in (-g, g):
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * .5
            V.append((loc[0] + rr * math.cos(a), loc[1] + y, loc[2] + rr * math.sin(a)))
    F = [tuple(range(10)), tuple(range(19, 9, -1))] + [(i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10) for i in range(10)]
    me = bpy.data.meshes.new('e'); me.from_pydata(V, [], F); me.update(); me.materials.append(m)
    o = bpy.data.objects.new('e', me); bpy.context.scene.collection.objects.link(o)
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = r * .12; bv.segments = 5
    for p in me.polygons: p.use_smooth = True
    return o

def estrella():
    sc = escena()
    estrella_en((0, 0, 0), 1.6, mat('oro', (1, .62, .02), .25, emit=(1, .5, 0), emit_s=.25), .4)
    estrella_en((0, -.34, -.02), .95, mat('centro', (1, .86, .2), .25, emit=(1, .8, .1), emit_s=.4), .2)
    foto(sc, 'estrella', 192, 192, 3.4, (0, 0, 0), 0)

# ---- huevos sorpresa (cofres)
def perfil_huevo():
    return [((1.05 - .2 * ((z + 1.3) / 2.6)) * math.sqrt(max(0, 1 - (z / 1.3) ** 2)), z) for z in [1.3 * math.sin(a) for a in [-math.pi / 2 + i * math.pi / 24 for i in range(25)]]]

def superficie(a, z):
    r = (1.05 - .2 * ((z + 1.3) / 2.6)) * math.sqrt(max(0, 1 - (z / 1.3) ** 2))
    return Vector((r * math.sin(a), -r * math.cos(a), z))

def huevo(nombre, base, mancha, rough=.4, metal=0, emit=None, huesos=False):
    sc = escena(); random.seed(nombre)
    torno(perfil_huevo(), mat('cascara', base, rough, metal, emit, .25 if emit else 0, bump=.25 if rough > .6 else 0))
    mm = mat('mancha', mancha, .5)
    for _ in range(16):
        a, z = random.uniform(-1.5, 1.5), random.uniform(-.85, .95)
        t = random.uniform(.09, .2)
        o = sphere(superficie(a, z) * .97, (t, t * .45, t), mm); o.rotation_euler = (0, 0, a)
    if huesos:
        marfil = mat('hueso', (.97, .92, .78), .45)
        hueso(superficie(-.55, -.35) * 1.05, superficie(.55, .25) * 1.05, .09, marfil)
        hueso(superficie(.55, -.35) * 1.05, superficie(-.55, .25) * 1.05, .09, marfil)
    # nido de hojas
    hoja = mat('hoja', (.14, .55, .16), .55)
    for i in range(14):
        a = i / 14 * math.tau
        sphere((1.0 * math.sin(a), -1.0 * math.cos(a), -1.18 + .08 * (i % 2)), (.46, .16, .12), hoja, rot=(0, math.radians(-18), a - math.pi / 2))
    foto(sc, nombre, 320, 320, 3.2, (0, 0, -.05), 12)

# ---- podio de piedra: 2.º a la izquierda, 1.º al centro, 3.º a la derecha
def podio():
    sc = escena()
    piedra = mat('piedra', (.45, .33, .23), .85, bump=.6, noise=4)
    tapa = mat('tapa', (.72, .58, .4), .75, bump=.35, noise=5)
    musgo = mat('musgo', (.17, .52, .14), .7)
    marfil = mat('hueso', (.96, .9, .74), .45)
    random.seed(7)
    for n, x, h, col in (('1', 0, 2.0, (1, .66, .05)), ('2', -2.3, 1.4, (.8, .84, .9)), ('3', 2.3, 1.0, (.82, .42, .16))):
        caja((x, 0, h / 2), (2.2, 1.8, h), piedra, .16)
        caja((x, 0, h + .08), (2.34, 1.92, .2), tapa, .08)
        texto(n, (x, -.96, h * .52), min(1.0, h * .62), mat('num' + n, col, .3, metal=.5, emit=col, emit_s=.2))
    for x in (-3.55, 3.55):
        hueso((x, -.5, .15), (x, -.5, 1.0), .14, marfil)
    for i in range(26):
        x = -3.4 + i * .272
        sphere((x, -1.0 - random.random() * .12, .02), (.2 + random.random() * .12, .16, .12 + random.random() * .1), musgo)
    foto(sc, 'podio', 1024, 384, 7.8, (0, 0, 1.15), 12)

for nombre, color in (('copa_oro', (1, .62, .08)), ('copa_plata', (.78, .82, .9)), ('copa_bronce', (.72, .32, .1))):
    copa(nombre, color)
estrella()
huevo('huevo_dia', (.35, .78, .9), (1, .95, .75))
huevo('huevo_piedra', (.42, .4, .38), (.2, .17, .15), .85)
huevo('huevo_ambar', (1, .55, .04), (1, .85, .3), .15, emit=(1, .4, 0))
huevo('huevo_fosil', (.55, .25, .65), (.95, .75, .3), .35, huesos=True)
podio()
sc = bpy.context.scene  # vista previa: el podio otra vez, en PNG
sc.render.image_settings.file_format = 'PNG'
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'ui_premios.png'), 640, 240, 16)
