"""Interfaz de inicio épica: logo 3D, fondo prehistórico a todo color y botones de escamas brillantes.
Sale assets/ui/logo.webp, assets/ui/fondo_inicio.webp y assets/ui/btn_<color>.webp."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
from mathutils import Vector

UI = outdir('assets', 'ui'); PV = outdir('assets', 'models', 'preview')
FUENTE = os.path.join(ROOT, 'art', 'fuente', 'Baloo2-ExtraBold.ttf')

def lin(c):  # color de pantalla (sRGB) a lineal
    return tuple((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)

def brillo(nombre, col, rough=.35, emit=0.0):
    c = lin(col); return mat(nombre, c, rough, emit=c if emit else None, emit_s=emit)

def degradado(nombre, abajo, arriba, z0, z1, rough=.28, emit=.12):
    """Material con degradado vertical en coordenadas del mundo."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], s.inputs[0])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1
    l.new(s.outputs['Z'], mr.inputs['Value'])
    r = n.new('ShaderNodeValToRGB'); l.new(mr.outputs['Result'], r.inputs['Fac'])
    r.color_ramp.elements[0].color = (*lin(abajo), 1); r.color_ramp.elements[1].color = (*lin(arriba), 1)
    l.new(r.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    for nm in ('Emission Color', 'Emission'):
        if nm in b.inputs: l.new(r.outputs['Color'], b.inputs[nm]); break
    setin(b, ['Emission Strength'], emit)
    return m

def salida(sc, ruta, w, h, muestras, alfa, calidad=90):
    im = sc.render.image_settings
    im.file_format = 'PNG' if ruta.endswith('.png') else 'WEBP'
    im.color_mode = 'RGBA' if alfa else 'RGB'; im.quality = calidad
    render(sc, ruta, w, h, muestras, alfa)

def luces(sc, fuerza=1.0, cielo=(.8, .88, 1), amb=.55):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (*cielo, 1); bg.inputs['Strength'].default_value = amb
    for nm, rot, e, col in (('sol', (48, 0, -32), 2.6, (1, .95, .86)), ('relleno', (62, 0, 50), .8, (.75, .85, 1))):
        L = bpy.data.lights.new(nm, 'SUN'); L.energy = e * fuerza; L.color = col; L.angle = .3
        o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.rotation_euler = tuple(math.radians(a) for a in rot)

def pieza(nombre, pts, caras, m, suave=True):
    me = bpy.data.meshes.new(nombre); me.from_pydata(pts, [], caras); me.update()
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    if suave:
        for p in me.polygons: p.use_smooth = True
    return o

# ---------- botones: píldora brillante de escamas con aro dorado; se estiran por los lados (9 cortes) ----------
COLORES = dict(rojo=(.93, .13, .12), naranja=(1, .47, .02), amarillo=(1, .76, .03), verde=(.09, .70, .17),
               turquesa=(.02, .70, .72), azul=(.07, .40, .95), morado=(.52, .20, .88), rosa=(.95, .17, .55))

def contorno(ancho, alto, radio, seg=14):
    pts = []
    for cx, cz, a0 in ((ancho / 2 - radio, alto / 2 - radio, 0), (-ancho / 2 + radio, alto / 2 - radio, 90),
                       (-ancho / 2 + radio, -alto / 2 + radio, 180), (ancho / 2 - radio, -alto / 2 + radio, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg); pts.append((cx + radio * math.cos(a), cz + radio * math.sin(a)))
    return pts

def losa(nombre, ancho, alto, radio, fondo, y, m, bisel):
    c = contorno(ancho, alto, radio); n = len(c)
    pts = [(x, y, z) for x, z in c] + [(x, y + fondo, z) for x, z in c]
    caras = [list(range(n))[::1], [i + n for i in range(n)][::-1]]
    for i in range(n):
        j = (i + 1) % n; caras.append([j, i, i + n, j + n])
    o = pieza(nombre, pts, caras, m)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bisel; b.segments = 6; b.limit_method = 'ANGLE'
    try: o.data.use_auto_smooth = True
    except AttributeError: pass
    return o

def boton(nombre, col):
    sc = reset()
    oscuro = tuple(v * .5 for v in col)
    aro = brillo('aro', (1, .86, .36), .22, .10)
    base = brillo('base', oscuro, .4, .05)
    cara = brillo('cara', col, .26, .16)
    nt = cara.node_tree; b = nt.nodes['Principled BSDF']
    g = nt.nodes.new('ShaderNodeNewGeometry'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 5.2
    nt.links.new(g.outputs['Position'], vo.inputs['Vector'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .75; bu.inputs['Distance'].default_value = .09; bu.invert = True
    nt.links.new(vo.outputs['Distance'], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    losa('sombra', 5.86, 1.80, .78, .3, .28, base, .12)
    losa('aro', 5.86, 1.72, .80, .34, 0, aro, .15).location.z = .08
    losa('cara', 5.44, 1.32, .62, .34, -.16, cara, .16).location.z = .08
    # reflejo superior
    r = brillo('reflejo', (1, 1, 1), .3, .9); r.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .38
    losa('reflejo', 4.7, .26, .128, .02, -.34, r, .008).location.z = .50
    cam_front(sc, 6.0); luces(sc, .9)
    salida(sc, os.path.join(UI, 'btn_%s.webp' % nombre), 480, 160, 40, True)

# ---------- logo ----------
def texto(cuerpo, tam, z, y, offset, extr, bisel, m, fuente, x=0, espacio=1.0):
    cu = bpy.data.curves.new(cuerpo, 'FONT'); cu.body = cuerpo; cu.font = fuente; cu.size = tam
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.offset = offset; cu.extrude = extr; cu.bevel_depth = bisel; cu.bevel_resolution = 4
    cu.space_character = espacio
    o = bpy.data.objects.new(cuerpo, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(m)
    o.location = (x, y, z); o.rotation_euler = (math.radians(90), 0, 0); return o

def logo():
    sc = reset(); f = bpy.data.fonts.load(FUENTE)
    blanco = brillo('blanco', (1, 1, 1), .25, .25); noche = brillo('noche', (.09, .14, .42), .35, .15)
    for cuerpo, tam, z, x, esp in (('DINO', 2.5, 1.05, -.15, 1.02), ('KART', 2.9, -1.0, .15, 1.02)):
        cara = degradado('g' + cuerpo, (1, .36, 0), (1, .93, .16), z - .8, z + .9)
        texto(cuerpo, tam, z, -.22, 0, .06, .045, cara, f, x, esp)
        texto(cuerpo, tam, z, 0, .075, .10, .03, blanco, f, x, esp)
        texto(cuerpo, tam, z - .10, .28, .17, .14, .03, noche, f, x, esp)
    # cinta roja con CHILE
    rojo = degradado('cinta', (.72, .02, .08), (1, .24, .18), -2.85, -2.05)
    losa('cinta', 3.9, .86, .3, .3, -.55, rojo, .1).location.z = -2.42
    losa('cintab', 4.1, 1.06, .38, .2, -.30, blanco, .08).location.z = -2.42
    texto('C H I L E', .82, -2.44, -.62, 0, .04, .015, blanco, f)
    # huellas de dino y banderas a cuadros
    negro = brillo('negro', (.08, .08, .10), .3); piel = degradado('verde', (.04, .48, .14), (.45, .92, .2), -2, 3)
    for lado in (-1, 1):
        base = Vector((lado * 3.75, .45, .55))
        for i in range(5):
            for j in range(4):
                bpy.ops.mesh.primitive_cube_add(size=.34)
                c = bpy.context.object; c.location = base + Vector((lado * (i * .34 - .5), math.sin(i * 1.3) * .12, j * .34 - i * lado * .0 + math.sin(i * 1.2) * .1))
                c.scale.y = .3; c.data.materials.append(blanco if (i + j) % 2 else negro)
        cyl((lado * 3.08, .5, -.15), .07, 3.0, brillo('palo%d' % lado, (.9, .7, .3), .3), verts=12)
    for x, z, s, g in ((-3.55, -1.55, 1.0, 25), (3.55, -1.55, 1.0, -25)):
        sphere((x, 0, z), (.34 * s, .2, .40 * s), piel)
        for k in (-1, 0, 1):
            a = math.radians(90 + k * 38 - g)
            sphere((x + math.cos(a) * .56 * s, 0, z + math.sin(a) * .56 * s), (.13, .13, .25), piel, rot=(0, -a + math.pi / 2, 0))
    cam_front(sc, 10.2); luces(sc, .8)
    salida(sc, os.path.join(UI, 'logo.webp'), 1000, 640, 48, True)
    salida(sc, os.path.join(PV, 'ui_inicio_logo.png'), 640, 410, 24, True)

# ---------- fondo: cielo de atardecer, volcán, cerros, selva y huevos ----------
def cono(x, y, z, r0, r1, h, m, seg=48, ruido=0.0, semilla=1):
    rnd = random.Random(semilla); pts = []; caras = []; filas = 12
    for j in range(filas + 1):
        t = j / filas; r = r0 + (r1 - r0) * (t ** .7)
        for i in range(seg):
            a = i / seg * 6.28318; k = 1 + (rnd.uniform(-ruido, ruido) if 0 < j < filas else 0)
            pts.append((x + math.cos(a) * r * k, y + math.sin(a) * r * k, z + t * h))
    for j in range(filas):
        for i in range(seg):
            a = j * seg + i; b = j * seg + (i + 1) % seg
            caras.append([a, b, b + seg, a + seg])
    caras.append([filas * seg + i for i in range(seg)])
    return pieza('cono', pts, caras, m)

def hoja(p, largo, ancho, rumbo, sube, m, caida=.9):
    pts = []; n = 10
    d = Vector((math.cos(rumbo), math.sin(rumbo), 0)); l = Vector((-d.y, d.x, 0))
    for i in range(n + 1):
        t = i / n; c = Vector(p) + d * (largo * t) + Vector((0, 0, largo * (sube * t - caida * t * t)))
        a = ancho * math.sin(math.pi * min(.97, t * .92 + .05)) * (1 - .25 * (i % 2))
        pts += [c + l * a, c + Vector((0, 0, a * .35)), c - l * a]
    caras = []
    for i in range(n):
        q = i * 3; caras += [[q, q + 1, q + 4, q + 3], [q + 1, q + 2, q + 5, q + 4]]
    return pieza('hoja', [tuple(v) for v in pts], caras, m)

def palmera(x, y, z, alto, m_tronco, m_hojas, rnd):
    px, py = x, y
    for i in range(8):
        t = i / 8; px = x + math.sin(t * 1.7) * alto * .12
        cyl((px, py, z + alto * (t + .0625)), alto * (.05 - .022 * t), alto * .15, m_tronco, verts=12)
    cima = (x + math.sin(1.7) * alto * .12, y, z + alto * 1.02)
    for i in range(10):
        hoja(cima, alto * rnd.uniform(.42, .55), alto * .10, i / 10 * 6.283 + rnd.uniform(-.2, .2), .7, m_hojas[i % len(m_hojas)])
    for i in range(3):
        sphere((cima[0] + math.cos(i * 2.1) * alto * .05, y - alto * .04, cima[2] - alto * .05), (alto * .04,) * 3, m_tronco)

def huevo(x, y, z, s, m, mm, rnd):
    sphere((x, y, z), (s * .78, s * .78, s), m, 32, 20)
    for _ in range(9):
        a = rnd.uniform(-2.6, -.5); b = rnd.uniform(-.7, .7)
        sphere((x + math.cos(a) * math.cos(b) * s * .76, y + math.sin(a) * math.cos(b) * s * .76, z + math.sin(b) * s * .97), (s * .11, s * .05, s * .12), mm, 12, 8)

def fondo():
    sc = reset(); rnd = random.Random(7)
    # cielo: degradado morado → rosa → naranja → amarillo según la altura de la mirada
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.02; mr.inputs['From Max'].default_value = .36
    nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
    r = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(mr.outputs['Result'], r.inputs['Fac'])
    el = r.color_ramp.elements; el[0].position = 0; el[0].color = (*lin((1, .90, .42)), 1); el[1].position = 1; el[1].color = (*lin((.13, .22, .78)), 1)
    for pos, col in ((.22, (1, .60, .24)), (.45, (.98, .36, .52)), (.68, (.55, .28, .82))):
        e = el.new(pos); e.color = (*lin(col), 1)
    nt.links.new(r.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    for nm, rot, e, col in (('sol', (52, 0, -38), 3.0, (1, .90, .76)), ('contra', (70, 0, 130), 1.6, (1, .55, .45))):
        L = bpy.data.lights.new(nm, 'SUN'); L.energy = e; L.color = col; L.angle = .2
        o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.rotation_euler = tuple(math.radians(a) for a in rot)

    verdes = [brillo('v%d' % i, c, .5, .06) for i, c in enumerate(((.10, .68, .20), (.42, .84, .12), (.02, .50, .34), (.70, .90, .14)))]
    tronco = brillo('tronco', (.66, .36, .14), .7)
    # suelo y cerros por capas (los lejanos más azulados)
    pieza('suelo', [(-200, -20, 0), (200, -20, 0), (200, 300, 0), (-200, 300, 0)], [[0, 1, 2, 3]], brillo('pasto', (.30, .76, .14), .8, .04), False)
    capas = ((95, (.45, .45, .82), 16, 26), (66, (.10, .55, .55), 9, 17), (44, (.14, .70, .28), 5, 11), (30, (.46, .82, .14), 3, 7))
    for k, (y, col, alto, ancho) in enumerate(capas):
        m = brillo('cerro%d' % k, col, .8, .10)
        for i in range(-6, 7):
            x = i * ancho * 1.15 + rnd.uniform(-4, 4)
            if abs(x) < 16 and y > 60: continue
            sphere((x, y + rnd.uniform(-4, 4), -1), (ancho * rnd.uniform(.8, 1.2), ancho * .6, alto * rnd.uniform(.7, 1.15)), m, 40, 24)
    # volcán al centro, con lava y humo
    roca = degradado('volcan', (.45, .16, .34), (.78, .30, .30), 0, 24, .7, .10)
    cono(2, 90, 0, 27, 6, 25, roca, 56, .05)
    lava = brillo('lava', (1, .42, .02), .35, 2.2); lava2 = brillo('lava2', (1, .80, .06), .35, 2.4)
    sphere((2, 90, 24.9), (6.2, 6.2, 1.3), lava2, 40, 16)
    for dx, largo, gr in ((-4.6, 11, 1.1), (-1.2, 6, .9), (2.8, 14, 1.3), (5.0, 7, .8)):
        for i in range(12):
            t = i / 11; rad = 6 + 21 * (t * largo / 25) ** 1.35 + .1
            a = math.asin(max(-.95, min(.95, dx / 6.3)))
            sphere((2 + math.sin(a + math.sin(t * 6) * .07) * rad, 90 - math.cos(a) * rad, 25 - t * largo), (gr * (1 - .4 * t), gr * .7, largo / 14), lava if i > 2 else lava2, 12, 8)
    humo = brillo('humo', (1, .82, .86), 1, .25)
    for i in range(22):
        t = i / 21
        sphere((2 + t * 17 + rnd.uniform(-2, 2), 92, 29 + t * 9 + rnd.uniform(-1.5, 1.5)), (2.0 + 2.6 * t,) * 3, humo, 24, 16)
    nube = brillo('nube', (1, .96, .98), 1, .42)
    for x, z, s in ((-42, 24, 3.2), (-22, 31, 2.2), (36, 21, 3.4), (58, 33, 2.4)):
        for i in range(7):
            sphere((x + (i - 3) * s * .85 + rnd.uniform(-.5, .5), 100, z + rnd.uniform(-.3, .9) * s * (1 - abs(i - 3) / 4)), (s * (1.25 - abs(i - 3) * .17),) * 3, nube, 24, 16)
    # camino de tierra con bordes rojos y blancos que se va hacia el volcán
    def eje(t): return Vector((math.sin(t * 4.6) * 5.0 * t + 1.0 * t, -12 + t * 62, .06))
    tierra = brillo('camino', (.98, .72, .30), .8, .05); rojo = brillo('bordeR', (.95, .10, .10), .4, .1); blanco = brillo('bordeB', (1, 1, 1), .4, .15)
    N = 90
    for i in range(N):
        a, b = eje(i / N), eje((i + 1) / N)
        d = (b - a).normalized(); l = Vector((-d.y, d.x, 0))
        pieza('tramo', [tuple(v) for v in (a + l * 3.6, a - l * 3.6, b - l * 3.6, b + l * 3.6)], [[0, 1, 2, 3]], tierra, False)
        for s in (-1, 1):
            z = Vector((0, 0, .06))
            pieza('borde', [tuple(v) for v in (a + l * s * 3.6 + z, a + l * s * 4.3 + z, b + l * s * 4.3 + z, b + l * s * 3.6 + z)], [[0, 1, 2, 3]], rojo if (i // 2) % 2 else blanco, False)
    # palmeras y helechos a los lados
    for x, y, alto in ((-17, 9, 10.5), (-25, 20, 12), (-12, 28, 7), (18, 12, 11), (27, 24, 13), (12, 34, 6.5), (-34, 34, 11), (36, 38, 12)):
        palmera(x, y, 0, alto, tronco, verdes, rnd)
    for _ in range(90):
        x = rnd.choice((-1, 1)) * rnd.uniform(6.5, 30); y = rnd.uniform(-4, 30)
        if abs(x - eje(max(0, min(1, (y + 12) / 62))).x) < 5.6: continue
        m = verdes[rnd.randrange(4)]; n = rnd.randrange(5, 8); s = rnd.uniform(.9, 2.1)
        for i in range(n):
            hoja((x, y, 0), s, s * .22, i / n * 6.283 + rnd.uniform(-.3, .3), 1.5, m, 1.1)
    flores = [brillo('f%d' % i, c, .4, .2) for i, c in enumerate(((1, .25, .55), (1, .85, .05), (.65, .30, 1), (1, 1, 1)))]
    for _ in range(260):
        x = rnd.uniform(-26, 26); y = rnd.uniform(-6, 26)
        if abs(x - eje(max(0, min(1, (y + 12) / 62))).x) < 4.8: continue
        sphere((x, y, .18), (.16, .16, .12), flores[rnd.randrange(4)], 8, 6)
    # huevos de ítem en los costados
    cascara = brillo('cascara', (1, .95, .78), .25, .08)
    pintas = [brillo('p%d' % i, c, .3, .15) for i, c in enumerate(((.02, .66, .80), (1, .35, .05), (.56, .22, .9)))]
    for x, y, s, k in ((-7.4, -1.5, 1.15, 0), (-9.2, 1.0, .8, 1), (8.4, .2, 1.3, 2), (10.4, -2.2, .8, 0)):
        huevo(x, y, s * .9, s, cascara, pintas[k], rnd)
    cam_look(sc, (0, -25, 8.2), (.6, 30, 8.6), 27); sc.camera.data.clip_end = 2000
    salida(sc, os.path.join(UI, 'fondo_inicio.webp'), 1600, 720, 48, False, 86)
    salida(sc, os.path.join(PV, 'ui_inicio.png'), 640, 288, 20, False)

for n, c in COLORES.items(): boton(n, c)
logo()
fondo()
