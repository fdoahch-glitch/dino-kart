"""Interfaz prehistorica: pared de roca con fosiles, losas talladas, hojas de selva e iconos
(corre en GitHub: workflow "Assets 3D"). Colorido, brillante y suave, sin contornos.
Genera assets/ui/{fondo_roca,losa,losa_ambar,losa_oscura,hojas,ico_*}.webp"""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
from mathutils import noise, Vector

UI = outdir('assets', 'ui'); PV = outdir('assets', 'models', 'preview')

def piedra(nombre, c0, c1, rough=.8, escala=2.5, bump=.45):
    """Material de roca con vetas de dos tonos."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    tc = n.new('ShaderNodeTexCoord'); no = n.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = escala; no.inputs['Detail'].default_value = 9
    l.new(tc.outputs['Object'], no.inputs['Vector'])
    r = n.new('ShaderNodeValToRGB'); l.new(no.outputs['Fac'], r.inputs['Fac'])
    r.color_ramp.elements[0].position = .34; r.color_ramp.elements[0].color = (*c0, 1)
    r.color_ramp.elements[1].position = .68; r.color_ramp.elements[1].color = (*c1, 1)
    l.new(r.outputs['Color'], b.inputs['Base Color'])
    bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .25
    n2 = n.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = escala*5; n2.inputs['Detail'].default_value = 6
    l.new(tc.outputs['Object'], n2.inputs['Vector'])
    l.new(n2.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m

def malla(nombre, V, F, m, suave=True):
    me = bpy.data.meshes.new(nombre); me.from_pydata(V, [], F); me.update()
    o = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    if suave:
        for p in me.polygons: p.use_smooth = True
    return o

def curva(puntos, radios, m):
    """Tubo suave con radio variable."""
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 4; c.use_fill_caps = True
    s = c.splines.new('POLY'); s.points.add(len(puntos) - 1)
    for i, (p, r) in enumerate(zip(puntos, radios)):
        s.points[i].co = (p[0], p[1], p[2], 1); s.points[i].radius = r
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o

def amonite(x, z, r, y, m, giro=0):
    """Espiral con costillas, en relieve sobre el plano XZ."""
    n = 90; pts = []; rad = []
    for i in range(n):
        t = i / (n - 1); a = giro + t * 2.6 * 2 * math.pi; rr = r * (.08 + .92 * t ** 1.5)
        pts.append((x + rr * math.cos(a), y, z + rr * math.sin(a)))
        rad.append(r * (.04 + .17 * t ** 1.4) * (1 + .22 * (i % 4 == 0)))
    curva(pts, rad, m)

def hueso(x, z, largo, ang, y, m, g=1.0):
    dx, dz = math.cos(ang), math.sin(ang); h = largo / 2
    a = (x - dx*h, y, z - dz*h); b = (x + dx*h, y, z + dz*h)
    curva([a, (x, y, z), b], [largo*.075*g, largo*.052*g, largo*.075*g], m)
    for p, s in ((a, -1), (b, 1)):
        for k in (-1, 1):
            sphere((p[0] + s*dx*largo*.03 - dz*k*largo*.08, y, p[2] + s*dz*largo*.03 + dx*k*largo*.08), (largo*.11*g,)*3, m, 20, 12)

def huella(x, z, s, y, m, giro=0):
    """Huella de dinosaurio de tres dedos."""
    c, sn = math.cos(giro), math.sin(giro)
    p = lambda u, w: (x + (u*c - w*sn)*s, y, z + (u*sn + w*c)*s)
    sphere(p(0, -.25), (s*.34, s*.16, s*.30), m, 24, 14)
    for u, w, a in ((-.42, .22, .62), (0, .42, 0), (.42, .22, -.62)):
        base = p(u*.45, w*.25 - .12); punta = p(u*1.25, w*1.45)
        med = tuple((i + j) / 2 for i, j in zip(base, punta))
        curva([base, med, punta], [s*.19, s*.14, s*.035], m)

def escena(ortho, ambiente=.55, fuerza=1.0):
    sc = reset(); cam_front(sc, ortho)
    for nm, loc, e, sz in (('k', (-4, -6, 5), 480, 5), ('f', (5, -6, -1), 110, 8)):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = e*fuerza; L.size = sz; L.color = (1, .93, .82) if nm == 'k' else (.82, .9, 1)
        o = bpy.data.objects.new(nm, L); o.location = loc
        o.rotation_euler = Vector((-loc[0], -loc[1], -loc[2])).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.85, .87, 1, 1); bg.inputs['Strength'].default_value = ambiente
    return sc

def guardar(sc, nombre, w, h, transparente=True):
    sc.render.image_settings.file_format = 'WEBP'
    sc.render.image_settings.color_mode = 'RGBA' if transparente else 'RGB'; sc.render.image_settings.quality = 86
    render(sc, os.path.join(UI, nombre + '.webp'), w, h, 32, transparente)

# ---------- pared de roca con fosiles (fondo de menus) ----------
def fondo():
    sc = escena(16, .5, 3.2)
    roca = piedra('pared', (.050, .020, .010), (.20, .085, .035), .9, .55, .8)
    nx, nz = 260, 150; V = []; F = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x = -8.4 + 16.8*i/nx; z = -4.8 + 9.6*j/nz
            d = noise.noise(Vector((x*.45, z*.9, 3.1)))*.45 + noise.noise(Vector((x*1.6, z*2.4, 7.7)))*.14
            estrato = abs(((z + noise.noise(Vector((x*.3, 0, 1)))*.8)*.75) % 1 - .5)
            V.append((x, -d + (.16 if estrato < .06 else 0), z))
    for j in range(nz):
        for i in range(nx):
            a = j*(nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    malla('pared', V, F, roca)
    fos = piedra('fosil', (.20, .11, .055), (.42, .27, .14), .75, 3, .5)
    amonite(-5.9, 2.5, 1.35, -.42, fos, .6); amonite(5.6, -2.7, 1.75, -.42, fos, 2.4); amonite(2.4, 3.2, .65, -.45, fos, 4)
    hueso(-4.6, -3.0, 2.6, .45, -.45, fos); hueso(6.2, 2.4, 2.0, -.7, -.45, fos); hueso(.4, -3.6, 1.4, -.2, -.45, fos)
    huella(-1.6, 2.9, .75, -.45, fos, .5); huella(-.3, 3.7, .6, -.45, fos, .2); huella(3.4, -.3, .55, -.45, fos, -.9)
    guardar(sc, 'fondo_roca', 1280, 720, False)

# ---------- losas talladas (marcos de 9 partes para botones y paneles) ----------
def contorno(a, b, radio, n, rugoso, semilla):
    """Rectangulo redondeado con borde irregular (como piedra partida)."""
    rnd = random.Random(semilla); pts = []
    for cx, cz, a0 in ((a - radio, b - radio, 0), (-a + radio, b - radio, 90), (-a + radio, -b + radio, 180), (a - radio, -b + radio, 270)):
        for k in range(n):
            t = math.radians(a0 + 90*k/(n - 1)); pts.append((cx + radio*math.cos(t), cz + radio*math.sin(t)))
    out = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]; L = math.hypot(q[0] - p[0], q[1] - p[1]); tramos = max(1, int(L / .22))
        for k in range(tramos):
            t = k / tramos; x = p[0] + (q[0] - p[0])*t; z = p[1] + (q[1] - p[1])*t
            d = rnd.uniform(-rugoso, rugoso*.4); r = math.hypot(x, z) or 1
            out.append((x + d*x/r, z + d*z/r))
    return out

def placa(pts, y0, y1, bisel, m):
    n = len(pts); V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    F = [tuple(range(n))[::-1], tuple(range(n, 2*n))]
    F += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    o = malla('losa', V, F, m, False)
    bpy.context.view_layer.objects.active = o
    bv = o.modifiers.new('b', 'BEVEL'); bv.width = bisel; bv.segments = 4; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50)
    for p in o.data.polygons: p.use_smooth = True
    return o

def losa(nombre, borde, centro, detalle, semilla, rough=.8):
    W, H = 4.0, 3.0
    sc = escena(W + .06, .6)
    mb = piedra('borde', *borde, rough, 1.6, .5); mc = piedra('centro', *centro, rough, 1.1, .22); md = piedra('det', *detalle, .6, 4, .3)
    placa(contorno(W/2 - .03, H/2 - .03, .42, 7, .045, semilla), 0, .35, .10, mb)
    placa(contorno(W/2 - .27, H/2 - .27, .26, 7, .018, semilla + 1), -.07, .2, .06, mc)
    # fosiles pequenos en las esquinas (no se estiran)
    amonite(-W/2 + .27, H/2 - .27, .17, -.06, md, 1); amonite(W/2 - .27, -H/2 + .27, .17, -.06, md, 4)
    for x, z in ((W/2 - .22, H/2 - .22), (-W/2 + .22, -H/2 + .22)):
        sphere((x, -.05, z), (.10, .07, .10), md, 20, 12)
    guardar(sc, nombre, 512, 384)

# ---------- hojas de selva para las esquinas ----------
def hoja(base, ang, largo, ancho, caida, y, m, mn):
    n = 26; V = []; F = []; eje = []
    for i in range(n + 1):
        t = i / n
        x = base[0] + math.cos(ang)*largo*t; z = base[1] + math.sin(ang)*largo*t - caida*t*t
        eje.append((x, y, z))
    for i, (x, _, z) in enumerate(eje):
        t = i / n; a = eje[max(i - 1, 0)]; b = eje[min(i + 1, n)]
        tx, tz = b[0] - a[0], b[2] - a[2]; L = math.hypot(tx, tz) or 1; px, pz = -tz/L, tx/L
        w = ancho*math.sin(math.pi*min(1, t*.93 + .04))**.8 * (1 - .28*(i % 4 == 0 and 0 < i < n))
        for k, s in enumerate((-1, -.5, 0, .5, 1)):
            V.append((x + px*w*s + tx/L*abs(s)*w*.35, y - (1 - s*s)*.10 + .04, z + pz*w*s + tz/L*abs(s)*w*.35))
    for i in range(n):
        for k in range(4):
            a = i*5 + k; F.append((a, a + 1, a + 6, a + 5))
    malla('hoja', V, F, m)
    curva([(p[0], p[1] - .10, p[2]) for p in eje[:-2]], [.035*(1 - .8*i/n) for i in range(n - 1)], mn)

def hojas():
    sc = escena(6, .7)
    v = [mat('v%d' % i, c, .38, bump=.15, noise=14) for i, c in enumerate(((.015, .20, .03), (.05, .38, .045), (.20, .52, .02), (.0, .24, .14)))]
    nerv = mat('nervio', (.45, .72, .12), .5)
    rnd = random.Random(7); base = (-2.9, -2.9)
    for i, (ang, largo, ancho) in enumerate(((1.50, 4.9, .55), (1.18, 4.2, .72), (.86, 3.6, .60), (.52, 4.4, .74), (.22, 4.0, .52), (.05, 5.0, .46), (1.34, 3.0, .50), (.70, 2.4, .55), (.36, 2.6, .44))):
        hoja(base, ang, largo, ancho, rnd.uniform(.25, .8) if ang < 1.1 else .1, -.05*i, v[i % 4], nerv)
    guardar(sc, 'hojas', 512, 512)

# ---------- iconos (reemplazan los emojis) ----------
def icono(nombre, dibujo):
    sc = escena(2.3, .75)
    dibujo(); guardar(sc, 'ico_' + nombre, 160, 160)

def m_hueso(): return piedra('hueso', (.72, .60, .40), (.95, .88, .68), .45, 4, .2)
def m_piedra(): return piedra('gris', (.16, .13, .11), (.42, .34, .26), .75, 3, .5)
def m_ambar(): return mat('ambar', (.95, .36, .01), .12)

def i_historia():
    mp = piedra('tabla', (.45, .24, .10), (.72, .45, .20), .75, 2, .4)
    placa(contorno(.78, .95, .35, 7, .03, 3), 0, .25, .1, mp)
    amonite(0, .18, .42, -.08, m_hueso(), 1)
    for z, a in ((-.45, .55), (-.66, .4)): curva([(-a, -.07, z), (a, -.07, z)], [.055, .055], m_hueso())

def i_jugador(): huella(0, .05, 1.15, 0, mat('h', (.02, .36, .06), .35, bump=.2, noise=9))

def i_elim():
    h = m_hueso(); hueso(0, 0, 1.6, .78, 0, h, 1.25); hueso(0, 0, 1.6, -.78, -.16, h, 1.25)
    sphere((0, -.3, 0), (.34, .2, .34), mat('rojo', (.75, .02, .01), .2))

def huevo_(x, z, s, col, manchas):
    sphere((x, 0, z), (s*.72, s*.72, s*.92), mat('cascara', col, .25), 40, 24)
    mm = mat('mancha', manchas, .3)
    for u, w, r in ((-.32, .25, .14), (.25, -.1, .18), (-.1, -.45, .11), (.18, .5, .09)):
        y = -s*.72*math.sqrt(max(0, 1 - (u/.72)**2 - (w/.92)**2))
        sphere((x + u*s, y + .02, z + w*s), (r*s, .05, r*s), mm, 20, 10)

def i_batalla(): huevo_(0, 0, 1.0, (.95, .80, .50), (.85, .22, .02))

def i_multi():
    huevo_(-.42, -.15, .72, (.35, .75, .95), (.02, .18, .55)); huevo_(.45, .18, .72, (.95, .55, .30), (.55, .06, .02))

def i_premios():
    o = m_ambar()
    sphere((0, 0, .3), (.55, .55, .55), o, 40, 24)
    curva([(-.6, 0, .62), (-.55, 0, .3), (-.3, 0, -.12), (0, 0, -.2), (.3, 0, -.12), (.55, 0, .3), (.6, 0, .62)], [.09]*7, m_hueso())
    curva([(0, 0, -.2), (0, 0, -.62)], [.13, .1], m_hueso())
    placa(contorno(.5, .14, .1, 5, .02, 9), -.3, .2, .05, m_piedra()).location = (0, 0, -.78)
    amonite(0, .32, .28, -.55, m_hueso(), 1)

def i_ajustes():
    mp = m_piedra(); n = 8; pts = []
    for i in range(n*4):
        a = 2*math.pi*i/(n*4) + .1; r = .98 if i % 4 < 2 else .72
        pts.append((r*math.cos(a), r*math.sin(a)))
    placa(pts, 0, .3, .09, mp)
    sphere((0, -.02, 0), (.36, .2, .36), m_ambar(), 32, 16)

def i_garaje():
    h = m_hueso()
    curva([(-.6, 0, -.6), (.28, 0, .28)], [.17, .15], h)
    aro = [(.45 + .38*math.cos(a), 0, .45 + .38*math.sin(a)) for a in [math.radians(85 + i*14) for i in range(22)]]
    curva(aro, [.15]*len(aro), h)
    sphere((-.66, 0, -.66), (.24, .2, .24), h, 24, 14)

fondo()
losa('losa', ((.36, .19, .08), (.66, .42, .20)), ((.78, .60, .34), (.93, .79, .52)), ((.40, .24, .11), (.62, .42, .22)), 11)
losa('losa_ambar', ((.70, .24, .01), (.95, .45, .02)), ((1.0, .56, .02), (1.0, .76, .10)), ((.55, .18, .01), (.75, .30, .02)), 11, .35)
losa('losa_oscura', ((.24, .12, .05), (.48, .28, .12)), ((.045, .022, .012), (.10, .052, .028)), ((.50, .34, .17), (.72, .54, .30)), 23)
hojas()
for n, f in (('historia', i_historia), ('jugador', i_jugador), ('elim', i_elim), ('batalla', i_batalla), ('multi', i_multi), ('premios', i_premios), ('ajustes', i_ajustes), ('garaje', i_garaje)):
    icono(n, f)

# ---------- boton principal: piel de dino con placas de estegosaurio y huellas ----------
def boton_jugar():
    sc = escena(5.0, .65)
    piel = piedra('piel', (.012, .17, .02), (.07, .42, .05), .42, 2.0, .2)
    nt = piel.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 7
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .9; bu.inputs['Distance'].default_value = .12
    nt.links.new(vo.outputs['Distance'], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    ambar = mat('borde', (.90, .42, .02), .2); placas = mat('placa', (.95, .24, .01), .3); crema = m_hueso()
    for i, x in enumerate((-1.55, -1.03, -.51, .01, .53, 1.05, 1.57)):   # placas del lomo
        g = 1.0 - abs(i - 3)*.09
        o = placa([(x - .27*g, .42), (x, .42 + .40*g), (x + .27*g, .42)], .06, .34, .07, placas)
    placa(contorno(2.20, .62, .56, 10, .015, 4), .02, .42, .12, ambar).location = (0, 0, -.06)
    placa(contorno(2.05, .50, .46, 10, .012, 5), -.16, .25, .14, piel).location = (0, 0, -.06)
    huella(-1.56, -.07, .42, -.24, crema, .25); huella(1.56, -.07, .42, -.24, crema, -.25)
    guardar(sc, 'losa_jugar', 900, 300)

def boton_ancho():
    """boton principal de los menus: piel de dino con borde de ambar y huellas (se estira por el centro)"""
    sc = escena(4.0, .65)
    piel = piedra('piel2', (.012, .17, .02), (.07, .42, .05), .42, 2.0, .2)
    nt = piel.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 8
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .9; bu.inputs['Distance'].default_value = .1
    nt.links.new(vo.outputs['Distance'], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    placa(contorno(1.98, .48, .44, 10, .012, 14), .02, .42, .11, mat('borde2', (.90, .42, .02), .2))
    placa(contorno(1.84, .36, .34, 10, .008, 15), -.16, .25, .12, piel)
    for x, g in ((-1.50, .25), (1.50, -.25)): huella(x, -.03, .30, -.24, m_hueso(), g)
    guardar(sc, 'losa_pri', 640, 160)

def disco():
    """boton redondo de piedra para sonido y ajustes"""
    sc = escena(2.16, .65)
    n = 40
    placa([(math.cos(2*math.pi*i/n)*(1.02 + .025*math.sin(i*2.7)), math.sin(2*math.pi*i/n)*(1.02 + .025*math.sin(i*1.9))) for i in range(n)], .05, .4, .14, piedra('aro', (.34, .18, .07), (.66, .42, .20), .7, 2, .5))
    placa([(math.cos(2*math.pi*i/n)*.80, math.sin(2*math.pi*i/n)*.80) for i in range(n)], -.08, .2, .07, piedra('centro', (.72, .55, .30), (.92, .78, .50), .7, 1.4, .25))
    guardar(sc, 'losa_disco', 192, 192)

def cuerno():
    """cuerno de hueso que suena (icono de sonido)"""
    m = piedra('cuerno', (.30, .15, .05), (.55, .32, .12), .35, 5, .2)
    pts = [(-.78, 0, -.38), (-.52, 0, -.40), (-.26, 0, -.30), (-.04, 0, -.12), (.12, 0, .12)]
    curva(pts, [.07, .12, .19, .28, .40], m)
    aro = [(.12 + .40*math.cos(a)*.83, -.05, .12 - .40*math.cos(a)*.56 + .0) for a in (0,)]
    boca = [(.14 + math.cos(a)*.34, -.04, .15 - math.cos(a)*.22 + math.sin(a)*.22) for a in [2*math.pi*i/28 for i in range(29)]]
    curva(boca, [.085]*29, m_hueso())
    for x in (-.55, -.3): sphere((x, -.04, -.37 if x < -.4 else -.30), (.07, .2, .2), m_ambar(), 20, 12)

def i_son():
    cuerno(); h = mat('onda', (.02, .30, .55), .3)
    for r in (.34, .60):
        curva([(.26 + r*math.cos(a), 0, .26 + r*math.sin(a)) for a in [math.radians(5 + 80*i/12) for i in range(13)]], [.02] + [.075]*11 + [.02], h)

def i_mudo():
    cuerno(); r = mat('no', (.80, .02, .01), .25)
    curva([(.30, -.3, .30), (.86, -.3, .86)], [.11, .11], r); curva([(.30, -.3, .86), (.86, -.3, .30)], [.11, .11], r)

def moneda():
    """cara de la moneda de ambar: oro brillante con borde redondeado y huella en relieve"""
    sc = escena(2.04, .8)
    oro = mat('oro', (1.0, .56, .02), .18, metal=.55); claro = mat('oro_claro', (1.0, .80, .10), .14, metal=.45); hondo = mat('oro_hondo', (.80, .30, .0), .3, metal=.4)
    cyl((0, .2, 0), 1.0, .3, oro, (math.pi/2, 0, 0), 64)
    curva([(.88*math.cos(a), 0, .88*math.sin(a)) for a in [2*math.pi*i/64 for i in range(65)]], [.12]*65, claro)
    cyl((0, .04, 0), .74, .06, hondo, (math.pi/2, 0, 0), 64)
    huella(0, -.04, .66, -.05, claro)
    guardar(sc, 'ico_moneda', 160, 160)

moneda()
boton_jugar(); boton_ancho(); disco(); icono('son', i_son); icono('mudo', i_mudo)

# vista previa: una hoja de contacto con todo lo generado
def vista():
    sc = escena(16, 1.0, .0)
    def plano(nombre, x, z, w, h, y=0):
        img = bpy.data.images.load(os.path.join(UI, nombre + '.webp'))
        m = bpy.data.materials.new(nombre); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
        t = n.new('ShaderNodeTexImage'); t.image = img
        em = n.new('ShaderNodeEmission'); tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader')
        l.new(t.outputs['Color'], em.inputs['Color']); l.new(t.outputs['Alpha'], mix.inputs['Fac'])
        l.new(tr.outputs['BSDF'], mix.inputs[1]); l.new(em.outputs['Emission'], mix.inputs[2]); l.new(mix.outputs['Shader'], n['Material Output'].inputs['Surface'])
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z), rotation=(math.radians(90), 0, 0))
        o = bpy.context.object; o.scale = (w, h, 1); o.data.materials.append(m)
    plano('fondo_roca', 0, 0, 16, 9, .5)
    for i, n in enumerate(('losa', 'losa_ambar', 'losa_oscura')): plano(n, -5 + i*4.2, 1.8, 4, 3)
    for i, n in enumerate(('historia', 'jugador', 'elim', 'batalla', 'multi', 'premios', 'ajustes', 'garaje')): plano('ico_' + n, -6.3 + i*1.8, -1.2, 1.6, 1.6)
    plano('hojas', -6, -2.8, 3.6, 3.6, -.2)
    plano('losa_jugar', -.5, -3.0, 4.8, 1.6, -.2); plano('losa_disco', 2.8, -3.0, 1.5, 1.5, -.2)
    plano('ico_son', 4.6, -3.0, 1.5, 1.5); plano('ico_mudo', 6.3, -3.0, 1.5, 1.5); plano('ico_moneda', -6.4, .2, 1.3, 1.3, -.2)
    render(sc, os.path.join(PV, 'ui_roca.png'), 640, 360, 8, False)
vista()
