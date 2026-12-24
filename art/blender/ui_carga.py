"""Arte de la pantalla de carga: los cinco pilotos en sus karts corriendo en el Valle del Toqui.
Usa los mismos modelos del juego. Sale assets/ui/carga.webp."""
import sys, os, math, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import numpy as np
from mathutils import Vector, Matrix

sc = reset()
data = json.load(open(os.path.join(ROOT, 'assets', 'tracks', 'toqui.json')))
PTS = [Vector((p[0], p[2], p[1])) for p in data['pts']]; N = len(PTS)

def imp(*ruta):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, *ruta))
    return list(set(bpy.data.objects) - antes)

def emision(mats):  # como en el juego: color sin luz
    for m in mats:
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b or not out or not b.inputs['Base Color'].is_linked: continue
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(b.inputs['Base Color'].links[0].from_socket, e.inputs['Color'])
        nt.links.new(e.outputs['Emission'], out.inputs['Surface'])

# ---- mundo y su vegetacion
for o in imp('assets', 'models', 'raw', 'mundo_toqui.glb'):
    if o.name.startswith('ala_'): o.hide_render = True
nuevos = imp('assets', 'models', 'kits', data['kit'] + '.glb')
kit = {o.name.split('.')[0]: o for o in nuevos if o.type == 'MESH'}
for o in nuevos: o.hide_render = True
for nom, lista in data['props'].items():
    src = kit.get(nom)
    if not src: continue
    for x, alt, y, giro, esc in lista:
        c = src.copy(); c.parent = None; c.matrix_world = src.matrix_world.copy()
        sc.collection.objects.link(c); c.hide_render = False
        c.location = (x, y, alt); c.rotation_mode = 'XYZ'
        c.rotation_euler = (src.matrix_world.to_euler().x, 0, -giro); c.scale = (esc,) * 3
emision(list(bpy.data.materials))

# ---- kart (misma malla que el juego)
s = open(os.path.join(ROOT, 'assets', 'data', 'modelos.js'), encoding='utf-8').read()
j = s.index('const GK_KART=') + len('const GK_KART='); KART = json.loads(s[j:s.index('\n', j)].rstrip(';'))
dec = lambda b, t: np.frombuffer(base64.b64decode(b), dtype=t)
tex_path = os.path.join(outdir('assets', 'models', 'preview'), '_kart_tex.jpg')
open(tex_path, 'wb').write(base64.b64decode(KART['tex'].split(',')[-1]))
base_img = bpy.data.images.load(tex_path)
W, H = base_img.size
base_px = np.empty(W * H * 4, np.float32); base_img.pixels.foreach_get(base_px); base_px = base_px.reshape(-1, 4)

def pintar(color, nombre):
    if color is None: return base_img
    r, g, b = color; mx, mn = max(color), min(color); d = mx - mn
    h = ((g - b) / d) % 6 if mx == r else (b - r) / d + 2 if mx == g else (r - g) / d + 4
    a = math.radians(round(h * 60 - 190)); c, n = math.cos(a), math.sin(a)
    # misma matriz que el filtro hue-rotate del navegador
    M = np.array([[.213 + c * .787 - n * .213, .715 - c * .715 - n * .715, .072 - c * .072 + n * .928],
                  [.213 - c * .213 + n * .143, .715 + c * .285 + n * .140, .072 - c * .072 - n * .283],
                  [.213 - c * .213 - n * .787, .715 - c * .715 + n * .715, .072 + c * .928 + n * .072]], np.float32)
    px = base_px.copy(); rgb = np.clip(px[:, :3] @ M.T, 0, 1)
    lum = rgb @ np.array([.213, .715, .072], np.float32)
    px[:, :3] = np.clip(lum[:, None] + (rgb - lum[:, None]) * 1.15, 0, 1)
    im = bpy.data.images.new(nombre, W, H); im.pixels.foreach_set(px.ravel()); im.pack(); return im

def con_textura(nombre, img, rough=.35):
    m = mat(nombre, (1, 1, 1), rough)
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img
    m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m

def kart_xyz(x, y, z): return (z, -x, y)   # juego (derecha, arriba, adelante) -> Blender mirando +X

def hacer_kart(dino, color, letra, root):
    m = con_textura('k_' + dino, pintar(color, 't_' + dino))
    for p in KART['parts']:
        pos = dec(p['pos'], '<u2').reshape(-1, 3).astype(np.float64)
        P = np.array(p['lo']) + pos * np.array(p['sc'])
        if p.get('c'): P = P + np.array(p['c'])
        U = dec(p['uv'], '<u2').reshape(-1, 2) / 65535
        F = dec(p['idx'], '<u4' if p.get('i32') else '<u2').reshape(-1, 3)
        V = [kart_xyz(v[0] * 3.4, v[1] * 3.4 - .55, v[2] * 3.4) for v in P]
        me = bpy.data.meshes.new(p['n']); me.from_pydata(V, [], F.tolist()); me.update()
        uv = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                u = U[me.loops[li].vertex_index]; uv.data[li].uv = (u[0], 1 - u[1])
            poly.use_smooth = True
        me.materials.append(m)
        o = bpy.data.objects.new(p['n'], me); sc.collection.objects.link(o); o.parent = root
    # inicial en la nariz
    base = color or (.55, .3, .82)
    for r_, mm, dz in ((.42, mat('borde_' + letra, (1, .95, .8), .5), 0), (.34, mat('fondo_' + letra, tuple(c * .55 for c in base), .5), .02)):
        o = cyl((1.55 + dz, 0, .42), r_, .05, mm, (0, math.radians(62), 0), 32); o.parent = root
    cu = bpy.data.curves.new(letra, 'FONT'); cu.body = letra; cu.size = .40 if len(letra) > 1 else .52; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.offset = .012; cu.extrude = .01
    t = bpy.data.objects.new(letra, cu); sc.collection.objects.link(t); cu.materials.append(mat('letra_' + letra, (1, 1, 1), .4, emit=(1, 1, 1), emit_s=.4))
    t.parent = root; t.location = (1.62, 0, .46); t.rotation_euler = (math.radians(62), 0, math.radians(90))

def orientar(i, lado, alto=0):
    a, b = PTS[(i - 1) % N], PTS[(i + 1) % N]; t = (b - a); t.z = 0; t.normalize()
    r = Vector((t.y, -t.x, 0))
    return PTS[i % N] + r * lado + Vector((0, 0, alto)), math.atan2(t.y, t.x)

def piloto(dino, root):
    nuevos = imp('assets', 'models', 'raw', 'dino_' + dino + '.glb')
    e = bpy.data.objects.new('p_' + dino, None); sc.collection.objects.link(e)
    for o in nuevos:
        if o.parent is None: o.parent = e
    e.parent = root; e.location = (-.3, 0, -.1); e.scale = (1.5,) * 3

I = 26
CORREDORES = [('chilesaurus', (.96, .47, .16), 'CH', 0, -1.0, 8), ('gonkoken', None, 'G', -2, 4.2, -6),
              ('stegouros', (.96, .72, .14), 'S', -3, -5.6, 5), ('arackar', (.18, .56, .86), 'A', -5, 1.2, -3),
              ('atacamatitan', (.86, .26, .3), 'T', -6, -3.0, 4)]
for dino, color, letra, di, lado, giro in CORREDORES:
    pos, yaw = orientar(I + di, lado, .55)
    root = bpy.data.objects.new('kart_' + dino, None); sc.collection.objects.link(root)
    root.location = pos; root.rotation_euler = (0, 0, yaw + math.radians(giro))
    hacer_kart(dino, color, letra, root); piloto(dino, root)

# ---- ambar y huevos sorpresa
oro = mat('oro', (1, .72, .05), .25, emit=(1, .6, 0), emit_s=.5); borde = mat('oro_borde', (.45, .17, 0), .35)
centro = mat('oro_centro', (1, .95, .6), .25, emit=(1, .9, .4), emit_s=.7)
for di, lado, alto in ((-4, 1.0, 4.4), (-5, 2.2, 4.8), (-6, 3.4, 4.6), (-4, -4.6, 3.4), (-5, -5.4, 3.6)):
    pos, yaw = orientar(I + di, lado, alto); giro = (0, math.radians(90), yaw + .3)
    cyl(pos, .36, .14, oro, giro, 32)
    bpy.ops.mesh.primitive_torus_add(location=pos, rotation=giro, major_radius=.38, minor_radius=.075)
    bpy.context.object.data.materials.append(borde)
    cyl(pos, .17, .2, centro, giro, 6)

# ---- cielo, sol y camara
w = bpy.data.worlds.new('cielo'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], rp.inputs['Fac'])
els = rp.color_ramp.elements; els[0].position = 0; els[0].color = (.75, .9, 1, 1); els[1].position = .35; els[1].color = (.09, .33, .9, 1)
nt.links.new(rp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = .9
L = bpy.data.lights.new('sol', 'SUN'); L.energy = 3.2; L.color = (1, .93, .8); L.angle = .1
o = bpy.data.objects.new('sol', L); sc.collection.objects.link(o)
p0, yaw = orientar(I, 0)
o.rotation_euler = (math.radians(48), 0, yaw + math.radians(55))
cam, _ = orientar(I + 3, 1.7, 1.9); tg, _ = orientar(I - 2, .2, 2.3)
cam_look(sc, cam, tg, 34); sc.camera.data.clip_end = 8000

sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.quality = 88
render(sc, os.path.join(outdir('assets', 'ui'), 'carga.webp'), 1920, 1080, 48, False)
sc.render.image_settings.file_format = 'PNG'
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'ui_carga.png'), 640, 360, 16, False)
os.remove(tex_path)
