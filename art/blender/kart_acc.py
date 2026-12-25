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
                crema=mat('crema', (1, .92, .7), .4))

def palo(a, b, r, m):
    d = b - a; return cyl((a + b) / 2, r, d.length, m, d.to_track_quat('Z', 'Y').to_euler(), 12)

def bola(p, esc, m): return sphere(p, (esc, esc, esc) if isinstance(esc, float) else esc, m, 20, 12)

def cono(a, b, r, m, punta=0.01):
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r, radius2=punta, depth=d.length, location=(a + b) / 2, rotation=d.to_track_quat('Z', 'Y').to_euler())
    o = bpy.context.object; o.data.materials.append(m); smooth(o); return o

def lamina(puntos, grueso, m):
    """Polígono con un poco de grosor (vuelo de bandera, membrana de ala, hoja)."""
    n = len(puntos); V = [p + Vector((0, 0, grueso)) for p in puntos] + [p - Vector((0, 0, grueso)) for p in puntos]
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

# ---- parte trasera (va en todos los karts): escapes cromados, parachoques de hueso y luces
def base(c):
    cromo = mat('cromo', (.22, .27, .36), .18, metal=.6); negro = mat('negro', (.02, .02, .025), .7); hueso = mat('hueso_base', (.66, .50, .26), .55)
    out = []
    for s in (-1, 1):
        a, b = Vector((s * .36, .42, -1.35)), Vector((s * .4, .74, -2.02))
        out += [palo(G(*a), G(*b), .15, cromo), palo(G(*b.lerp(a, .02)), G(*(b + (b - a) * .04)), .11, negro)]
        out.append(palo(G(*a.lerp(b, .82)), G(*a.lerp(b, .9)), .18, c['oro']))
        out.append(bola(G(s * .82, .4, -1.68), (.16, .09, .13), c['rojo']))
        for dy in (-.08, .08): out.append(bola(G(s * 1.0, -.2 + dy, -1.84), .1, hueso))
    out.append(palo(G(-1.0, -.2, -1.84), G(1.0, -.2, -1.84), .075, hueso))
    return out

PIEZAS = dict(ad_bandera=bandera, ad_corona=corona, ad_cuernos=cuernos, ad_huevo=huevo, ala_hueso=ala_hueso, ala_ptero=ala_ptero, ala_helecho=ala_helecho)

def unir(nombre, objs):
    o = join(objs); o.name = nombre; o.data.name = nombre; return o

# ---- el GLB con todas
sc = reset(); c = colores()
for nombre, f in PIEZAS.items():
    bpy.ops.object.select_all(action='DESELECT'); unir(nombre, f(c))
bpy.ops.object.select_all(action='DESELECT'); unir('base', base(c))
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
