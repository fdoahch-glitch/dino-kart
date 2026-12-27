"""Adornos y alas del garaje. Sale assets/models/kart_acc.glb (un nodo por pieza, ya colocado sobre el kart)
y assets/ui/acc_<pieza>.webp (miniatura para el garaje)."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
from mathutils import Vector

def G(x, y, z): return Vector((-x, -z, y))   # juego (derecha, arriba, adelante) -> Blender

def colores():
    return dict(hueso=mat('hueso', (.95, .88, .68), .45), oro=mat('oro', (1, .6, .02), .25, metal=.4),
                rojo=mat('rojo', (.85, .05, .04), .35), verde=mat('verde', (.07, .5, .1), .5), verde2=mat('verde2', (.3, .72, .12), .5),
                morado=mat('morado', (.3, .1, .55), .45), naranja=mat('naranja', (1, .3, .02), .4), celeste=mat('celeste', (.2, .65, .85), .4),
                crema=mat('crema', (1, .92, .7), .4), sombra=mat('sombra', (.10, .05, .03), .8),
                marfil=mat('marfil', (.55, .40, .18), .5))

def palo(a, b, r, m):
    d = b - a; return cyl((a + b) / 2, r, d.length, m, d.to_track_quat('Z', 'Y').to_euler(), 12)

def bola(p, esc, m): return sphere(p, (esc, esc, esc) if isinstance(esc, float) else esc, m, 20, 12)

def cono(a, b, r, m, punta=0.01):
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r, radius2=punta, depth=d.length, location=(a + b) / 2, rotation=d.to_track_quat('Z', 'Y').to_euler())
    o = bpy.context.object; o.data.materials.append(m); smooth(o); return o

def lamina(puntos, grueso, m, eje=(0, 0, 1)):
    """Polígono con un poco de grosor (vuelo de bandera, membrana de ala, hoja)."""
    n = len(puntos); d = Vector(eje)*grueso; V = [p + d for p in puntos] + [p - d for p in puntos]
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new('l'); me.from_pydata(V, [], F); me.update(); me.materials.append(m)
    o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); return o

# ---- adornos
def bandera(c):
    base = (.78, .5, -1.35)
    out = [palo(G(*base), G(.78, 2.5, -1.35), .05, c['hueso']), bola(G(.78, 2.55, -1.35), .11, c['oro'])]
    v = [G(.78, 2.45, -1.35), G(.78, 2.2, -2.3), G(.78, 1.9, -1.35)]
    me = bpy.data.meshes.new('v'); me.from_pydata(v + [p + Vector((.03, 0, 0)) for p in v], [], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]); me.materials.append(c['naranja'])
    o = bpy.data.objects.new('vuelo', me); bpy.context.scene.collection.objects.link(o)
    return out + [o]

def corona(c):
    cx, cy, cz = 0, .72, 1.05
    out = []
    bpy.ops.mesh.primitive_torus_add(location=G(cx, cy, cz), major_radius=.3, minor_radius=.08)
    o = bpy.context.object; o.data.materials.append(c['oro']); smooth(o); out.append(o)
    for i in range(5):
        a = i / 5 * math.tau
        p = G(cx + .3 * math.sin(a), cy + .02, cz + .3 * math.cos(a))
        q = G(cx + .36 * math.sin(a), cy + .45, cz + .36 * math.cos(a))
        out += [cono(p, q, .11, c['oro']), bola(q, .065, c['rojo'])]
    return out

def cuernos(c):
    out = [cono(G(0, .45, 1.55), G(0, .85, 2.1), .13, c['hueso'])]
    for s in (-1, 1):
        a, b, d = G(s * .36, .6, 1.15), G(s * .55, 1.15, 1.35), G(s * .6, 1.4, 1.8)
        out += [cono(a, b, .15, c['hueso'], .09), cono(b, d, .09, c['hueso'])]
    return out

def huevo(c):
    out = [bola(G(0, .88, 1.05), (.25, .25, .34), c['crema'])]
    for x, y, z in ((.2, .95, 1.15), (-.14, 1.05, 1.22), (.04, .8, 1.29), (-.2, .82, .98)):
        out.append(bola(G(x, y, z), .06, c['verde2']))
    for i in range(10):
        a = i / 10 * math.tau
        out.append(bola(G(.3 * math.sin(a), .6, 1.05 + .3 * math.cos(a)), (.14, .07, .07), c['verde']))
    return out

# ---- alas (van atrás)
def soportes(c, m):
    return [palo(G(s * .45, .5, -1.45), G(s * .45, 1.2, -1.75), .06, m) for s in (-1, 1)]

def ala_hueso(c):
    m = c['hueso']; out = soportes(c, m)
    out.append(palo(G(-1.15, 1.22, -1.76), G(1.15, 1.22, -1.76), .13, m))
    for s in (-1, 1):
        for dy in (-.13, .13): out.append(bola(G(s * 1.2, 1.22 + dy, -1.76), .17, m))
    return out

def ala_ptero(c):
    out = soportes(c, c['morado'])
    for s in (-1, 1):
        raiz, codo, punta = (s * .3, 1.2, -1.6), (s * 1.0, 1.75, -1.7), (s * 1.9, 1.55, -1.95)
        out += [palo(G(*raiz), G(*codo), .09, c['morado']), palo(G(*codo), G(*punta), .06, c['morado'])]
        out.append(lamina([G(*raiz), G(*codo), G(*punta), G(s * 1.35, 1.2, -2.15), G(s * 1.0, 1.35, -1.95), G(s * .6, 1.05, -2.1)], .02, c['celeste']))
    return out

def ala_helecho(c):
    out = soportes(c, c['verde'])
    for s in (-1, 1):
        a, b = Vector((s * .25, 1.2, -1.7)), Vector((s * 1.55, 1.5, -1.95))
        out.append(palo(G(*a), G(*b), .05, c['verde']))
        for i in range(1, 7):
            p = a.lerp(b, i / 6.5); t = .34 * (1 - i / 9)
            for lado in (-1, 1):
                out.append(lamina([G(*p), G(p.x + s * .1, p.y + .02, p.z + lado * t), G(p.x + s * .24, p.y + .06, p.z + lado * t * .6)], .018, c['verde2']))
    return out

# ---- carroceria: piezas que cambian la silueta del kart (ruedas en x=±.95, z=.7 y -.99; el dino va al centro)
def ca_pico(c):
    """trompa de pico de pterodactilo con cresta"""
    out = [cono(G(0, .05, 1.45), G(0, -.12, 2.75), .42, c['naranja'], .03), cono(G(0, -.22, 1.5), G(0, -.34, 2.3), .27, c['marfil'], .03)]
    for s in (-1, 1):
        out += [bola(G(s*.34, .27, 1.55), .13, c['marfil']), bola(G(s*.39, .29, 1.64), .07, c['morado'])]
    out.append(lamina([G(0, .34, 1.55), G(0, .95, 1.0), G(0, .42, 1.05)], .06, c['rojo'], (1, 0, 0)))
    return out

def ca_placas(c):
    """placas de estegosaurio en los costados y atras"""
    out = []
    for s in (-1, 1):
        for i, z in enumerate((.12, -.28, -.68)):
            h = .42 + .2*(i == 1)
            v = [G(s*1.02, .3, z + .2), G(s*1.12, .3 + h, z), G(s*1.02, .3, z - .2), G(s*.98, .2, z)]
            out.append(lamina(v, .06, c['verde2'] if i % 2 else c['naranja'], (1, 0, 0)))
        out.append(palo(G(s*1.0, .28, .34), G(s*1.0, .28, -.9), .07, c['verde']))
        out.append(cono(G(s*.5, .3, -1.7), G(s*.85, .75, -2.45), .12, c['marfil']))
    return out

def ca_frill(c):
    """parachoques con la gola y los cuernos del triceratops"""
    out = [bola(G(0, -.04, 1.78), (.62, .14, .46), c['celeste'])]
    for i in range(7):
        a = math.pi*(i/6 - .5)
        out.append(bola(G(.6*math.sin(a), .12 + .34*math.cos(a)*.6, 1.72), .12, c['naranja']))
    for s in (-1, 1):
        out += [cono(G(s*.36, .05, 1.9), G(s*.52, .42, 2.55), .14, c['marfil'])]
    out.append(cono(G(0, -.08, 2.1), G(0, .08, 2.55), .1, c['marfil']))
    return out

# ---- karts fosiles: esqueletos completos sobre el kart
def costillas(c, z0, n, paso, alto, ancho=1.06):
    out = []
    for s in (-1, 1):
        for i in range(n):
            z = z0 - i*paso; k = 1 - .12*abs(i - (n - 1)/2)
            a, b, d = G(s*.62, .34*k + alto, z), G(s*ancho*k + s*.06, .2 + alto*.5, z - .05), G(s*ancho*.96, -.3, z - .12)
            out += [palo(a, b, .065, c['marfil']), palo(b, d, .052, c['marfil']), bola(b, .07, c['marfil'])]
    return out

def cola_huesos(c, n, z0, y0, sube, fin):
    out = []; pts = [G(0, y0 + sube*math.sin(i/(n - 1)*math.pi*.8), z0 - .26*i) for i in range(n)]
    for i, p in enumerate(pts):
        r = .15*(1 - .6*i/n)
        out.append(bola(p, r, c['marfil']))
        out.append(cono(p, p + Vector((0, 0, r*2.1)), r*.45, c['marfil']))
        if i: out.append(palo(pts[i - 1], p, r*.5, c['marfil']))
    return out + fin(c, pts[-1])

def craneo(c, y, z, e=1.0):
    """calavera sobre la trompa, con orbitas y dientes"""
    out = [bola(G(0, y, z), (.36*e, .34*e, .27*e), c['marfil']), bola(G(0, y - .09*e, z + .42*e), (.24*e, .36*e, .16*e), c['marfil'])]
    for s in (-1, 1):
        out += [bola(G(s*.25*e, y + .08*e, z + .14*e), .12*e, c['sombra']), bola(G(s*.1*e, y - .02*e, z + .75*e), .045*e, c['sombra'])]
        for i in range(4):
            p = G(s*.17*e, y - .2*e, z + (.18 + .14*i)*e)
            out.append(cono(p, p - Vector((0, 0, .14*e)), .045*e, c['marfil']))
    return out

def fo_titan(c):
    punta = lambda c, p: [bola(p, .07, c['marfil'])]
    return craneo(c, .18, 1.72, 1.1) + costillas(c, .22, 4, .33, .1) + cola_huesos(c, 8, -1.62, .3, .55, punta)

def fo_stego(c):
    def puas(c, p):
        return [cono(p, p + Vector((sx*.36, .26, sz)), .09, c['marfil']) for sx in (-1, 1) for sz in (.26, -.06)]
    out = craneo(c, .08, 1.7, .9) + costillas(c, .12, 3, .36, 0) + cola_huesos(c, 6, -1.62, .3, .3, puas)
    for s in (-1, 1):
        for i, z in enumerate((.1, -.3, -.7)):
            h = .5 + .16*(i == 1)
            out.append(lamina([G(s*.86, .38, z + .2), G(s*1.04, .38 + h, z), G(s*.86, .38, z - .2)], .05, c['marfil'], (1, 0, 0)))
    return out

def concha(c, centro, r, s):
    """amonite: espiral que crece, con costillas"""
    cx, cy, cz = centro; out = []; ant = None
    for i in range(34):
        a = i*.36; rr = r*(.08 + .92*i/33)
        p = G(cx + s*.02*(i % 2), cy + math.sin(a)*rr, cz + math.cos(a)*rr)
        gr = r*(.1 + .34*i/33)
        out.append(bola(p, gr, c['marfil'] if (i//2) % 2 else c['marfil']))
        ant = p
    return out

def fo_amonite(c):
    out = []
    for s in (-1, 1):
        out += concha(c, (s*1.08, .12, -.2), .46, s)
        out.append(palo(G(s*.7, .1, -.2), G(s*1.05, .12, -.2), .09, c['marfil']))
    out += concha(c, (0, .72, -1.78), .48, 1)
    out += [palo(G(s*.3, .3, -1.6), G(s*.1, .5, -1.75), .07, c['marfil']) for s in (-1, 1)]
    out += craneo(c, .1, 1.7, .72)
    return out

PIEZAS = dict(ca_pico=ca_pico, ca_placas=ca_placas, ca_frill=ca_frill, fo_titan=fo_titan, fo_stego=fo_stego, fo_amonite=fo_amonite, ad_bandera=bandera, ad_corona=corona, ad_cuernos=cuernos, ad_huevo=huevo, ala_hueso=ala_hueso, ala_ptero=ala_ptero, ala_helecho=ala_helecho)

def unir(nombre, objs):
    o = join(objs); o.name = nombre; o.data.name = nombre; return o

# ---- el GLB con todas
sc = reset(); c = colores()
for nombre, f in PIEZAS.items():
    bpy.ops.object.select_all(action='DESELECT'); unir(nombre, f(c))
p = os.path.join(outdir('assets', 'models', 'raw'), 'kart_acc.glb')
bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_apply=True)

# ---- miniaturas
for nombre, f in PIEZAS.items():
    sc = reset(); o = unir(nombre, f(colores())); bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector([min(q[i] for q in pts) for i in range(3)]); hi = Vector([max(q[i] for q in pts) for i in range(3)])
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.85, .92, 1, 1); bg.inputs['Strength'].default_value = .8
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 2.6; s = bpy.data.objects.new('s', l); sc.collection.objects.link(s); s.rotation_euler = (math.radians(45), 0, math.radians(30))
    hacia = G(.6, .45, 1).normalized(); centro = (lo + hi) / 2
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'
    der = Vector((0, 0, 1)).cross(hacia).normalized(); arr = hacia.cross(der)
    cam.ortho_scale = 2.15 * max(max(abs((q - centro).dot(der)), abs((q - centro).dot(arr))) for q in pts)
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = centro + hacia * 20
    co.rotation_euler = hacia.to_track_quat('Z', 'Y').to_euler(); sc.camera = co
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'
    render(sc, os.path.join(outdir('assets', 'ui'), 'acc_' + nombre + '.webp'), 192, 192, 24)

sc.render.image_settings.file_format = 'PNG'
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'kart_acc.png'), 320, 320, 16)
