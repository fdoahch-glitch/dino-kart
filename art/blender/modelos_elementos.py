"""Elementos de pista propios de cada mundo (assets/models/elem_<mundo>.glb + previsualizacion).

Cada GLB trae: huevo (caja de item), roca (piedra ardiente del pterodactilo), llamaA/llamaB (su fuego),
caja (cajon de la orilla), penasco (grupo de rocas de la orilla) y moneda (ambar con el simbolo del mundo).
La luz y los colores se hornean en una sola textura por mundo: el juego los dibuja sin luces.
"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import bpy
from mathutils import Vector, noise

PI = math.pi

# ---------------------------------------------------------------- materiales
def _nodos(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = 1
    setin(b, ['Specular IOR Level', 'Specular'], 0)
    return m, n, l, b

def _mezcla(n, l, fac, c1, c2):
    x = n.new('ShaderNodeMixRGB'); x.blend_type = 'MIX'
    if isinstance(fac, float): x.inputs['Fac'].default_value = fac
    else: l.new(fac, x.inputs['Fac'])
    for k, c in (('Color1', c1), ('Color2', c2)):
        if isinstance(c, tuple): x.inputs[k].default_value = (*c, 1)
        else: l.new(c, x.inputs[k])
    return x.outputs['Color']

def _rampa(n, l, sal, a, b):
    r = n.new('ShaderNodeMapRange'); r.clamp = True
    r.inputs['From Min'].default_value = a; r.inputs['From Max'].default_value = b
    l.new(sal, r.inputs['Value']); return r.outputs['Result']

def pintura(nombre, c1, c2=None, esc=3.0, bandas=None, musgo=None, motas=None, grietas=None, brillo=0.0):
    """color base con manchas; opcional: bandas (color, frecuencia), musgo/nieve arriba (color, desde),
    motas (color, escala, umbral), grietas de lava (color, escala)."""
    m, n, l, b = _nodos(nombre)
    tc = n.new('ShaderNodeTexCoord'); obj = tc.outputs['Object']
    no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = esc; no.inputs['Detail'].default_value = 5
    l.new(obj, no.inputs['Vector'])
    col = _mezcla(n, l, _rampa(n, l, no.outputs['Fac'], .38, .64), c1, c2 or tuple(v*.72 for v in c1))
    if bandas:
        sep = n.new('ShaderNodeSeparateXYZ'); l.new(obj, sep.inputs[0])
        def mat_(op, a, v):
            x = n.new('ShaderNodeMath'); x.operation = op; l.new(a, x.inputs[0]); x.inputs[1].default_value = v; return x.outputs[0]
        z = n.new('ShaderNodeMath'); z.operation = 'ADD'; l.new(sep.outputs['Z'], z.inputs[0])
        l.new(mat_('MULTIPLY', no.outputs['Fac'], .18), z.inputs[1])
        onda = mat_('SINE', mat_('MULTIPLY', z.outputs[0], bandas[1]), 0)
        col = _mezcla(n, l, _rampa(n, l, onda, .25, .6), col, bandas[0])
    if motas:
        vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = motas[1]; l.new(obj, vo.inputs['Vector'])
        col = _mezcla(n, l, _rampa(n, l, vo.outputs['Distance'], motas[2], motas[2]*.7), col, motas[0])
    if musgo:
        ge = n.new('ShaderNodeNewGeometry'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(ge.outputs['Normal'], sep.inputs[0])
        s = n.new('ShaderNodeMath'); s.operation = 'ADD'; l.new(sep.outputs['Z'], s.inputs[0])
        k = n.new('ShaderNodeMath'); k.operation = 'SUBTRACT'; l.new(no.outputs['Fac'], k.inputs[0]); k.inputs[1].default_value = .5
        l.new(k.outputs[0], s.inputs[1])
        col = _mezcla(n, l, _rampa(n, l, s.outputs[0], musgo[1], musgo[1] + .12), col, musgo[0])
    if grietas:
        vo = n.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = grietas[1]
        l.new(obj, vo.inputs['Vector'])
        borde = _rampa(n, l, vo.outputs['Distance'], .11, .02)
        col = _mezcla(n, l, borde, col, grietas[0])
        fz = n.new('ShaderNodeMath'); fz.operation = 'MULTIPLY'; l.new(borde, fz.inputs[0]); fz.inputs[1].default_value = .9
        l.new(fz.outputs[0], b.inputs['Emission Strength'])
        setin(b, ['Emission Color', 'Emission'], (*grietas[0], 1))
    l.new(col, b.inputs['Base Color'])
    if brillo and not grietas:
        setin(b, ['Emission Color', 'Emission'], (*c1, 1)); setin(b, ['Emission Strength'], brillo)
    return m

# ---------------------------------------------------------------- geometria
def _obj(nombre, V, F, m, liso=True):
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    me.materials.append(m); me.polygons.foreach_set('use_smooth', [liso]*len(F))
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o); return o

def roca_(c, e, m, semilla, ruido=.22, sub=3, liso=False, plano_abajo=False, escalon=0.0):
    """roca: icosfera deformada con ruido; escalon > 0 la corta en estratos"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    o = bpy.context.object; o.data.materials.append(m)
    d = Vector((semilla*1.7, semilla*3.1, semilla*.9))
    for v in o.data.vertices:
        p = v.co.copy()
        k = 1 + ruido*2*noise.noise(p*1.6 + d) + ruido*noise.noise(p*3.7 + d)
        p *= k
        if escalon:
            z = math.floor(p.z/escalon + .5)*escalon
            s = 1.1 if int(math.floor(p.z/escalon + .5)) % 2 else .9
            p = Vector((p.x*s, p.y*s, z*.6 + p.z*.4))
        if plano_abajo and p.z < -.45: p.z = -.45 + (p.z + .45)*.15
        v.co = p
    o.scale = e; o.location = c
    o.data.polygons.foreach_set('use_smooth', [liso]*len(o.data.polygons))
    return o

def bloque(c, tam, m, bisel=.06, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot)
    o = bpy.context.object; o.scale = tam; o.data.materials.append(m)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bisel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bisel; md.segments = 2
        bpy.ops.object.modifier_apply(modifier=md.name)
    return o

def cono(base, punta, r1, m, r2=0.0, lados=8, liso=False):
    a = Vector(base); b = Vector(punta); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=lados, radius1=r1, radius2=r2, depth=d.length, location=(a + b)/2)
    o = bpy.context.object; o.data.materials.append(m)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    o.data.polygons.foreach_set('use_smooth', [liso]*len(o.data.polygons))
    return o

def tubo(pts, r, m, punta=1.0, lados=6):
    """tubo redondeado por una lista de puntos; el radio final es r*punta"""
    P = [Vector(p) for p in pts]; V = []; F = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized() if i == 0 else (u - d*u.dot(d)).normalized()
        w = d.cross(u); rr = r*(1 + (punta - 1)*i/(len(P) - 1))
        V += [p + (u*math.cos(k*2*PI/lados) + w*math.sin(k*2*PI/lados))*rr for k in range(lados)]
    for i in range(len(P) - 1):
        for k in range(lados):
            a = i*lados + k; b = i*lados + (k + 1) % lados
            F.append((a, b, b + lados, a + lados))
    F.append(tuple(reversed(range(lados)))); F.append(tuple(range((len(P) - 1)*lados, len(P)*lados)))
    return _obj('tubo', V, F, m)

def hoja(base, ang, largo, ancho, m, sube=.5, cae=.8):
    """hoja curva (helecho, junco, palma): cinta que sube y se dobla"""
    V = []; F = []; n = 7
    d = Vector((math.cos(ang), math.sin(ang), 0)); lado = Vector((-d.y, d.x, 0))
    for i in range(n):
        t = i/(n - 1)
        c = Vector(base) + d*(largo*t) + Vector((0, 0, largo*(sube*t - cae*t*t)))
        a = ancho*math.sin(PI*(.12 + .86*t))*(1 if i % 2 else .72)
        V += [c - lado*a, c + Vector((0, 0, a*.45)), c + lado*a]
    for i in range(n - 1):
        k = i*3
        F += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
    return _obj('hoja', V, F, m)

def aligerar(o, razon):
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = razon
    bpy.ops.object.modifier_apply(modifier=md.name)
    return o

def unir(objs, nombre):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); o = bpy.context.object
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.name = nombre; o.data.name = nombre; return o

# ---------------------------------------------------------------- huevo (caja de item)
RX, RZ = .55, .72
def radio(z): return RX*math.sqrt(max(0.0, 1 - (z/RZ)**2))*(1 - .1*z/RZ)
def sobre(giro, x, z, fuera=.03):
    r = radio(z) + fuera; a = giro + x/max(radio(z), .2)
    return (r*math.sin(a), -r*math.cos(a), z)
ARCO = [(.17*math.cos(a), .17 + .17*math.sin(a)) for a in [math.radians(g) for g in range(175, -46, -13)]]
TRAZO = ARCO + [(.05, -.01), (.0, -.07), (0, -.13)]

def cascara(m):
    o = sphere((0, 0, 0), (RX, RX, RZ), m, 32, 20)
    for v in o.data.vertices:
        k = 1 - .1*v.co.z; v.co.x *= k; v.co.y *= k
    return o

def signos(blanco, borde):
    objs = []
    for k in range(4):
        g = k*PI/2
        for m, gr, f in ((borde, .098, .015), (blanco, .060, .075)):
            objs.append(tubo([sobre(g, x, z, f) for x, z in TRAZO], gr, m))
            for (x, z), s in ((TRAZO[0], gr), (TRAZO[-1], gr), ((0, -.31), gr*1.35)):
                objs.append(sphere(sobre(g, x, z, f), (s, s, s), m, 10, 6))
    return objs

def huevo(w):
    blanco = pintura('signo', (1, .97, .82), brillo=.35)
    borde = pintura('borde', w['borde'])
    objs = [cascara(pintura('cascara', *w['huevo'], esc=2.5, brillo=.22, **w.get('cascara', {})))]
    objs += signos(blanco, borde)
    objs += w['adorno_huevo']()
    return aligerar(unir(objs, 'huevo'), .4)

# ---------------------------------------------------------------- moneda de ambar
def moneda(simbolo):
    oro = pintura('ambar', (1, .66, .05), (1, .48, .02), esc=2, brillo=.35)
    claro = pintura('ambar_claro', (1, .90, .35), brillo=.45)
    osc = pintura('ambar_osc', (.55, .24, .02))
    objs = [cyl((0, 0, 0), .80, .22, oro, (PI/2, 0, 0), 32)]
    bpy.ops.mesh.primitive_torus_add(major_radius=.80, minor_radius=.13, major_segments=32, minor_segments=8, rotation=(PI/2, 0, 0))
    t = bpy.context.object; t.data.materials.append(claro); smooth(t); objs.append(t)
    for cara in (-1, 1):
        y = cara*.13
        def P(x, z): return (x*cara*-1, y, z)
        for pts, gr in simbolo:
            q = [P(x, z) for x, z in pts]
            objs.append(tubo([(a, b + cara*.0, c) for a, b, c in q], gr, osc))
            objs.append(tubo([(a, b + cara*.06, c) for a, b, c in q], gr*.55, claro))
    return unir(objs, 'moneda')

def linea(*p): return [tuple(q) for q in p]
S_JUNCO = [(linea((0, -.5), (0, .1), (0, .5)), .09), (linea((0, -.45), (-.25, -.05), (-.36, .34)), .07), (linea((0, -.45), (.25, -.05), (.36, .34)), .07)]
S_CACTUS = [(linea((0, -.5), (0, .5)), .12), (linea((0, -.08), (-.28, -.08), (-.28, .28)), .085), (linea((0, -.22), (.28, -.22), (.28, .12)), .085)]
S_HELECHO = [(linea((-.05, -.52), (.02, 0), (.08, .52)), .06)] + [(linea((x, z), (x + s*.28, z + .16)), .055) for x, z in ((-.03, -.3), (.01, -.05), (.04, .2)) for s in (-1, 1)]
S_AMONITE = [([(math.cos(a)*(.06 + a*.043), math.sin(a)*(.06 + a*.043)) for a in [i*.32 for i in range(33)]], .07)]
S_HUELLA = [(linea((math.sin(a)*.5, -.3 + math.cos(a)*.75), (math.sin(a)*.52, -.3 + math.cos(a)*.77)), .16) for a in (-.7, 0, .7)] + [(linea((0, -.3), (math.sin(a)*.5, -.3 + math.cos(a)*.75)), .09) for a in (-.7, 0, .7)] + [(linea((0, -.5), (0, -.28)), .15)]

# ---------------------------------------------------------------- piedra ardiente y fuego
def roca_fuego(w):
    m = pintura('brasa', *w['brasa'], esc=2.2, grietas=(w['lava'], 1.9), **w.get('brasa_extra', {}))
    objs = [roca_((0, 0, 0), (1.12, 1.12, 1.0), m, w['semilla'], .17, 3, False, escalon=w.get('escalon', 0.0))]
    objs += w['adorno_roca'](m)
    return unir(objs, 'roca')

def fuego(w):
    """dos coronas de lenguas de fuego, amarillas abajo y del color del mundo en la punta (sin hornear)"""
    out = []; punta_c, base_c = w['fuego']
    for nombre, n, r, alto, gr in (('llamaA', 7, .98, 2.5, .34), ('llamaB', 5, .50, 2.0, .28)):
        m = bpy.data.materials.new('fuego_' + nombre); m.use_nodes = True
        nt = m.node_tree; vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        nt.links.new(vc.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
        objs = []
        for k in range(n):
            a = k*2*PI/n + (.4 if nombre == 'llamaB' else 0); h = alto*(.6 + .65*((k*7) % 5)/5)
            perfil = (((math.cos(a)*r*.7, math.sin(a)*r*.7, .1), gr*.55, 0.0),
                      ((math.cos(a + .3)*r, math.sin(a + .3)*r, h*.33), gr, .15),
                      ((math.cos(a + .1)*r*.72, math.sin(a + .1)*r*.72, h*.66), gr*.55, .6),
                      ((math.cos(a - .35)*r*.55, math.sin(a - .35)*r*.55, h), .01, 1.0))
            V = []; F = []; C = []; lados = 6
            for p, rr, t in perfil:
                col = tuple(base_c[i]*(1 - t) + punta_c[i]*t for i in range(3))
                V += [Vector(p) + Vector((math.cos(q*2*PI/lados), math.sin(q*2*PI/lados), 0))*rr for q in range(lados)]
                C += [col]*lados
            for i in range(len(perfil) - 1):
                F += [(i*lados + q, i*lados + (q + 1) % lados, (i + 1)*lados + (q + 1) % lados, (i + 1)*lados + q) for q in range(lados)]
            o = _obj('lengua', V, F, m)
            at = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            at.data.foreach_set('color', [x for c in C for x in (*c, 1)])
            o.data.color_attributes.active_color = at
            objs.append(o)
        out.append(unir(objs, nombre))
    return out

# ---------------------------------------------------------------- cajon de la orilla
def cajon(w):
    tabla = pintura('tabla', *w['madera'], esc=4, bandas=(tuple(v*.8 for v in w['madera'][0]), 26))
    marco = pintura('marco', tuple(v*.62 for v in w['madera'][0]), esc=5)
    hierro = pintura('amarra', w['amarra'])
    objs = []
    def una(cx, cy, z0, L, giro):
        c, s = math.cos(giro), math.sin(giro)
        def R(x, y, z): return (cx + x*c - y*s, cy + x*s + y*c, z0 + z)
        objs.append(bloque(R(0, 0, L/2), (L*.9, L*.9, L*.9), tabla, .04, (0, 0, giro)))
        for x in (-1, 1):
            for y in (-1, 1):
                objs.append(bloque(R(x*L*.45, y*L*.45, L/2), (L*.16, L*.16, L*1.02), marco, .04, (0, 0, giro)))
        for z in (.07, .93):
            for k in (-1, 1):
                objs.append(bloque(R(0, k*L*.45, L*z), (L*1.0, L*.14, L*.14), marco, .03, (0, 0, giro)))
                objs.append(bloque(R(k*L*.45, 0, L*z), (L*.14, L*1.0, L*.14), marco, .03, (0, 0, giro)))
        for k in (-1, 1):
            objs.append(bloque(R(0, k*L*.47, L/2), (L*1.08, L*.05, L*.12), hierro, .015, (0, k*.75, giro)))
            objs.append(bloque(R(k*L*.47, 0, L/2), (L*.05, L*1.08, L*.12), hierro, .015, (k*.75, 0, giro)))
    una(-.55, 0, 0, 1.5, .15); una(.95, .15, 0, 1.15, -.35); una(-.35, .05, 1.5, 1.05, -.2)
    objs += w['adorno_caja']()
    return aligerar(unir(objs, 'caja'), .45)

# ---------------------------------------------------------------- mundos
def verdes(a, b): return pintura('hoja', a, b, esc=4)

def reed(x, y, z, n=9, largo=1.0, col=((.45, .72, .14), (.75, .88, .24)), punta=True):
    m = verdes(*col); cafe = pintura('totora', (.45, .22, .08))
    out = []
    for k in range(n):
        a = k*2.4; out.append(hoja((x, y, z), a, largo*(.7 + .3*(k % 3)/2), .07*largo, m, 1.5, .8))
        if punta and k % 3 == 0:
            t = (x + math.cos(a)*.15, y + math.sin(a)*.15, z + largo*1.15)
            out.append(tubo([(x, y, z), t], .025, m)); out.append(sphere(t, (.07, .07, .2), cafe, 8, 6))
    return out

def cactus(x, y, z, h):
    v = pintura('cactus', (.16, .55, .22), (.30, .70, .26), esc=5); fl = pintura('flor', (1, .28, .50), brillo=.2)
    out = [tubo([(x, y, z), (x, y, z + h)], h*.16, v, .85, 9), sphere((x, y, z + h), (h*.136,)*3, v, 10, 8)]
    for s, zb, zt in ((-1, .35, .72), (1, .52, .9)):
        out.append(tubo([(x, y, z + h*zb), (x + s*h*.34, y, z + h*zb + .05), (x + s*h*.34, y, z + h*zt)], h*.10, v, .85, 8))
        out.append(sphere((x + s*h*.34, y, z + h*zt), (h*.085,)*3, v, 8, 6))
    out.append(sphere((x, y - .02, z + h + h*.15), (h*.09, h*.09, h*.06), fl, 8, 6))
    return out

def helecho(x, y, z, n=9, largo=1.0):
    m = verdes((.10, .52, .16), (.36, .76, .20))
    return [hoja((x, y, z), k*2*PI/n, largo*(.85 + .15*(k % 2)), .17*largo, m, 1.0 + .3*(k % 2), 1.0) for k in range(n)]

def amonite(c, r, col=(.93, .74, .46), giro=0.0):
    m = pintura('concha', col, tuple(v*.7 for v in col), esc=9)
    cx, cy, cz = c; pts = []
    for i in range(48):
        a = i*.29; rr = r*(.10 + .9*i/47)
        x, z = math.cos(a)*rr, math.sin(a)*rr
        pts.append((cx + x*math.cos(giro), cy + x*math.sin(giro), cz + z))
    out = [tubo(pts, r*.06, m, 4.5, 8)]
    for i in range(6, 48, 3):
        p = Vector(pts[i]); out.append(sphere(tuple(p), (r*.07 + r*.0028*i,)*3, m, 8, 6))
    return out

def cristales(x, y, z, n, h, col=((.10, .82, .85), (.55, 1, .95))):
    m = pintura('cristal', *col, esc=3, brillo=.3)
    out = []
    for k in range(n):
        a = k*2.4; inc = 0 if k == 0 else .45
        b = (x + math.cos(a)*.18*(k > 0), y + math.sin(a)*.18*(k > 0), z)
        hh = h*(1 if k == 0 else .45 + .25*(k % 3)/2)
        t = (b[0] + math.cos(a)*hh*inc, b[1] + math.sin(a)*hh*inc, z + hh)
        med = tuple(b[i] + (t[i] - b[i])*.76 for i in range(3))
        out.append(cono(b, med, hh*.13, m, hh*.15, 6)); out.append(cono(med, t, hh*.15, m, 0, 6))
    return out

def nieve(c, e, semilla):
    return roca_(c, e, pintura('nieve', (.94, .97, 1), (.72, .84, 1), esc=2, brillo=.12), semilla, .12, 3, True)

def lenga(x, y, z, n, r):
    a = pintura('lenga_a', (.86, .16, .05), (1, .42, .04), esc=3); out = []
    for k in range(n):
        an = k*2.4; d = r*math.sqrt(k/n)
        out.append(roca_((x + math.cos(an)*d, y + math.sin(an)*d, z + .12*(1 - k/n)), (.2, .16, .07), a, k, .2, 1, False))
    return out

def mundos():
    R = random.Random(7)
    W = {}
    # --- Humedal de Hornitos: caliche claro, sal, cristales turquesa y totoras
    cal = lambda: pintura('caliche', (.90, .80, .62), (.72, .56, .38), esc=2.4, bandas=((.98, .94, .84), 11), motas=((.99, .98, .93), 7, .2))
    W['hornitos'] = dict(semilla=3, simbolo=S_JUNCO, borde=(.02, .22, .30),
        huevo=((.05, .72, .74), (.10, .50, .72)), cascara=dict(motas=((.96, .98, .90), 8, .28)),
        adorno_huevo=lambda: [o for k in range(8) for o in [hoja((math.cos(k*PI/4)*.2, math.sin(k*PI/4)*.2, -.74), k*PI/4, .62, .085, verdes((.42, .70, .12), (.78, .88, .22)), 1.25, .6)]],
        brasa=((.80, .62, .42), (.50, .34, .22)), lava=(1, .55, .02), fuego=((1, .45, .02), (1, .88, .15)),
        adorno_roca=lambda m: cristales(0, 0, .75, 4, .75) + cristales(.7, -.4, -.1, 3, .55),
        madera=((.86, .62, .26), (.66, .44, .16)), amarra=(.05, .55, .58),
        adorno_caja=lambda: reed(1.55, -.55, 0, 10, 1.5) + reed(-1.6, .4, 0, 8, 1.2) + cristales(.45, -.95, 0, 4, .6),
        penasco=lambda: [roca_((0, 0, .55), (1.7, 1.3, .8), cal(), 11, .15, 3, False, True, .34),
                         roca_((1.5, .5, .35), (1.0, .9, .6), cal(), 12, .18, 3, False, True, .34),
                         roca_((-1.4, -.3, .3), (.9, .8, .5), cal(), 13, .18, 3, False, True)]
                        + cristales(-.3, -.2, 1.0, 6, 1.5) + cristales(1.6, -.5, .5, 4, .8) + reed(-2.2, -.5, 0, 10, 1.6))
    # --- Quebrada del Tolar: arenisca roja en estratos y cactus
    are = lambda: pintura('arenisca', (.86, .36, .12), (.66, .22, .08), esc=2.2, bandas=((1, .66, .30), 14))
    W['tolar'] = dict(semilla=8, simbolo=S_CACTUS, borde=(.35, .06, .02),
        huevo=((1, .46, .04), (.92, .28, .03)), cascara=dict(bandas=((.62, .08, .03), 19)),
        adorno_huevo=lambda: cactus(0, 0, .66, .42),
        brasa=((.74, .26, .08), (.42, .10, .05)), lava=(1, .34, .0), fuego=((1, .18, .01), (1, .66, .04)), escalon=.36,
        adorno_roca=lambda m: [],
        madera=((.72, .36, .14), (.52, .24, .09)), amarra=(.06, .34, .80),
        adorno_caja=lambda: cactus(1.85, .1, 0, 2.0) + cactus(-1.75, -.3, 0, 1.2),
        penasco=lambda: [roca_((0, 0, .45), (1.7, 1.5, .75), are(), 21, .12, 3, False, True, .3),
                         roca_((.1, .05, 1.35), (1.15, 1.05, .6), are(), 22, .14, 3, False, False, .3),
                         roca_((-.05, 0, 2.1), (.9, .85, .42), are(), 23, .12, 3, False, False),
                         roca_((-1.7, -.4, .25), (.75, .7, .45), are(), 24, .2, 2, False, True)]
                        + cactus(1.9, -.4, 0, 2.3) + cactus(2.45, .35, 0, 1.1))
    # --- Valle del Toqui: basalto con musgo, helechos y lava
    bas = lambda: pintura('basalto', (.20, .22, .26), (.09, .10, .13), esc=2.6, musgo=((.28, .66, .08), .55))
    def columnas():
        out = []
        for k, (x, y, h) in enumerate(((0, 0, 2.7), (.78, .1, 2.0), (-.72, .15, 1.6), (.35, -.62, 1.2), (-.4, -.6, .8), (1.35, -.35, .9))):
            o = cyl((x, y, h/2), .46, h, bas(), (0, 0, k*.4), 6)
            o.data.polygons.foreach_set('use_smooth', [False]*len(o.data.polygons)); out.append(o)
        return out
    W['toqui'] = dict(semilla=14, simbolo=S_HELECHO, borde=(.02, .20, .06),
        huevo=((.24, .74, .10), (.08, .50, .12)), cascara=dict(motas=((.80, .94, .20), 6, .34)),
        adorno_huevo=lambda: helecho(0, 0, .68, 7, .42),
        brasa=((.16, .14, .15), (.06, .05, .07)), lava=(1, .24, .0), fuego=((1, .10, .0), (1, .50, .02)),
        adorno_roca=lambda m: [],
        madera=((.46, .28, .12), (.30, .18, .08)), amarra=(.20, .55, .08),
        adorno_caja=lambda: helecho(1.7, -.4, 0, 10, 1.3) + helecho(-1.7, .2, 0, 8, 1.0)
                            + [roca_((-.35, .05, 2.58), (.6, .55, .12), pintura('musgo', (.30, .68, .08), (.14, .46, .06), esc=4), 31, .3, 3, True)],
        penasco=lambda: columnas() + helecho(-1.6, -.5, 0, 11, 1.5) + helecho(1.7, .6, 0, 9, 1.2) + amonite((.1, -.52, 1.55), .42))
    # --- Loma Koken (Magallanes, costa): bolones grises con liquen, conchas y amonites
    bol = lambda: pintura('bolon', (.44, .54, .62), (.28, .36, .46), esc=2.2, motas=((1, .56, .06), 3.2, .3), musgo=((.66, .72, .74), .85))
    cuerda = lambda: pintura('cuerda', (.94, .74, .36), (.74, .54, .22), esc=12)
    def aro(c, r, gr):
        return tubo([(c[0] + math.cos(i*PI/10)*r, c[1] + math.sin(i*PI/10)*r, c[2] + .03*math.sin(i*PI/5)) for i in range(21)], gr, cuerda())
    W['loma'] = dict(semilla=19, simbolo=S_AMONITE, borde=(.03, .08, .36),
        huevo=((.12, .42, .96), (.06, .24, .72)), cascara=dict(bandas=((.62, .86, 1), 24)),
        adorno_huevo=lambda: [o for k in range(4) for o in amonite((math.sin(PI/4 + k*PI/2)*.55, -math.cos(PI/4 + k*PI/2)*.55, -.06), .15, (1, .82, .50), PI/4 + k*PI/2)],
        brasa=((.34, .42, .52), (.18, .22, .32)), lava=(1, .40, .0), fuego=((1, .28, .01), (1, .80, .10)),
        adorno_roca=lambda m: amonite((0, -1.12, 0), .5) + amonite((0, 1.12, 0), .5),
        madera=((.62, .50, .38), (.44, .34, .26)), amarra=(.96, .56, .08),
        adorno_caja=lambda: [aro((1.0, .15, 1.2 + k*.09), .36 - k*.05, .06) for k in range(3)] + amonite((-.55, -.85, .75), .45, giro=.15),
        penasco=lambda: [roca_((0, 0, .85), (1.5, 1.35, 1.15), bol(), 41, .12, 4, True, True),
                         roca_((1.65, -.2, .45), (.9, .85, .68), bol(), 42, .14, 3, True, True),
                         roca_((-1.5, .3, .35), (.8, .75, .52), bol(), 43, .14, 3, True, True)]
                        + amonite((-.1, -1.42, .9), .65) + amonite((1.7, -1.05, .5), .3, (.98, .60, .46))
                        + reed(-2.0, -.6, 0, 9, 1.0, ((.66, .62, .18), (.92, .82, .30)), False))
    # --- Cerro Guido: pizarra en agujas, nieve y hojas rojas de lenga
    piz = lambda: pintura('pizarra', (.36, .34, .50), (.20, .19, .32), esc=2.6, bandas=((.54, .50, .66), 8), musgo=((.95, .98, 1), .68))
    def puas(z, r, col):
        m = pintura('pua', col, esc=5); out = []
        for k in range(4):
            a = PI/4 + k*PI/2
            out.append(cono((math.cos(a)*r, math.sin(a)*r, z), (math.cos(a)*(r + .26), math.sin(a)*(r + .26), z + .10), .09, m, 0, 8, True))
        return out
    W['guido'] = dict(semilla=27, simbolo=S_HUELLA, borde=(.22, .02, .20),
        huevo=((.66, .12, .72), (.40, .06, .58)), cascara=dict(motas=((1, .50, .10), 6, .26)),
        adorno_huevo=lambda: [nieve((0, 0, .60), (.30, .30, .17), 51)] + puas(.02, .52, (1, .86, .55)) + puas(-.34, .46, (1, .86, .55)),
        brasa=((.26, .22, .38), (.12, .10, .22)), lava=(1, .12, .22), fuego=((.95, .05, .18), (1, .55, .05)),
        adorno_roca=lambda m: [cono((math.cos(a)*.8, math.sin(a)*.8, b*.7), (math.cos(a)*1.55, math.sin(a)*1.55, b*1.25), .26, m, 0, 6)
                               for a, b in ((0, .4), (1.3, -.3), (2.5, .6), (3.9, .1), (5.1, -.5))],
        madera=((.42, .20, .12), (.28, .12, .08)), amarra=(.55, .12, .70),
        adorno_caja=lambda: [nieve((-.35, .05, 2.6), (.68, .66, .2), 52), nieve((.95, .15, 1.2), (.66, .64, .16), 53)] + lenga(1.6, -.7, .05, 22, .9) + lenga(-1.5, -.6, .05, 16, .7),
        penasco=lambda: [roca_((x, y, h*.42), (.62, .58, h*.62), piz(), 60 + k, .18, 3, False, True)
                         for k, (x, y, h) in enumerate(((0, 0, 3.4), (1.0, .2, 2.3), (-.95, .1, 1.8), (.45, -.75, 1.0)))]
                        + [nieve((0, 0, .08), (1.9, 1.35, .22), 66)] + lenga(-1.5, -.9, .2, 20, .8) + lenga(1.5, -.8, .2, 16, .7))
    return W

# ---------------------------------------------------------------- hornear, exportar y previsualizar
def hornear(objs, lado=1024):
    sc = bpy.context.scene
    for i, o in enumerate(objs): o.location.x = i*12
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='uv'); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=.003)
    bpy.ops.object.mode_set(mode='OBJECT')

    img = bpy.data.images.new('atlas', lado, lado, alpha=False)
    for m in {m for o in objs for m in o.data.materials}:
        n = m.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = img
        for x in n: x.select = False
        t.select = True; n.active = t

    sol = bpy.data.lights.new('sol', 'SUN'); sol.energy = 2.3; sol.color = (1, .94, .84); sol.angle = math.radians(20)
    so = bpy.data.objects.new('sol', sol); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(42), math.radians(-28), 0)
    mu = bpy.data.worlds.new('cielo'); sc.world = mu; mu.use_nodes = True
    bg = mu.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.72, .82, 1, 1); bg.inputs['Strength'].default_value = .62

    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48
    bpy.ops.object.bake(type='COMBINED', pass_filter={'EMIT', 'DIRECT', 'INDIRECT', 'DIFFUSE', 'COLOR'},
                        margin=6, use_clear=True)
    img.pack()
    bpy.data.objects.remove(so)
    for o in objs: o.location.x = 0

    final = bpy.data.materials.new('atlas'); final.use_nodes = True
    n = final.node_tree.nodes; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = 1
    t = n.new('ShaderNodeTexImage'); t.image = img
    final.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(final)
        o.data.polygons.foreach_set('material_index', [0]*len(o.data.polygons))
    return img

def plano(m, color=None, tex=None):
    """material sin luz para la captura: se ve igual que en el juego"""
    n = m.node_tree.nodes; l = m.node_tree.links; e = n.new('ShaderNodeEmission')
    if tex is not None: l.new(tex.outputs['Color'], e.inputs['Color'])
    else: e.inputs['Color'].default_value = color
    l.new(e.outputs['Emission'], n['Material Output'].inputs['Surface'])

def preview(ident, objs):
    sc = bpy.context.scene
    vistos = set()
    for o in objs:
        for m in o.data.materials:
            if m.name in vistos: continue
            vistos.add(m.name); n = m.node_tree.nodes
            tex = next((x for x in n if x.type == 'TEX_IMAGE'), None)
            plano(m, None, tex or next((x for x in n if x.type == 'VERTEX_COLOR'), None))
    por = {o.name: o for o in objs}
    sitio = dict(huevo=(-4.2, 0, 4.6), roca=(0, 0, 4.2), llamaA=(0, 0, 4.2), llamaB=(0, 0, 4.2),
                 moneda=(4.2, 0, 4.6), caja=(-3.0, 0, 0), penasco=(3.0, 0, 0))
    for k, p in sitio.items():
        por[k].location = p
    por['huevo'].scale = (1.9, 1.9, 1.9); por['moneda'].scale = (1.5, 1.5, 1.5)
    por['huevo'].rotation_mode = 'XYZ'; por['huevo'].rotation_euler = (0, 0, math.radians(12))
    w = sc.world.node_tree.nodes['Background']
    w.inputs['Color'].default_value = (.33, .58, .95, 1); w.inputs['Strength'].default_value = 1
    cam_look(sc, (3, -24, 8), (0, 0, 2.6), 62)
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'elem_%s.png' % ident), 960, 640, 16, False)

def construir(ident):
    reset(); random.seed(5)
    w = mundos()[ident]
    horneados = [huevo(w), roca_fuego(w), cajon(w)]
    pen = unir(w['penasco'](), 'penasco')
    if len(pen.data.polygons) > 2500: aligerar(pen, 2200/len(pen.data.polygons))
    horneados += [pen, moneda(w['simbolo'])]
    hornear(horneados)
    llamas = fuego(w)
    export_glb('elem_' + ident)
    for o in horneados + llamas: print(ident, o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), 'triangulos')
    preview(ident, horneados + llamas)

for ident in ('hornitos', 'tolar', 'toqui', 'loma', 'guido'):
    construir(ident)
