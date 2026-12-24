"""Kart y piloto para las imágenes (portada, carga y selección). El workflow ignora archivos con _.
Usa la malla sin simplificar del kart (art/fuente/kart_hd.json). La malla trae rendijas entre triángulos
(se ven como grietas negras de cerca), así que se tapan con una segunda capa un poco hundida."""
import os, math, json, base64
import numpy as np
from _lib import *

def imp(*ruta):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, *ruta))
    return list(set(bpy.data.objects) - antes)

# ---- kart: malla original + textura del juego
s = open(os.path.join(ROOT, 'assets', 'data', 'modelos.js'), encoding='utf-8').read()
j = s.index('const GK_KART=') + len('const GK_KART='); TEX = json.loads(s[j:s.index('\n', j)].rstrip(';'))['tex']
KART = json.load(open(os.path.join(ROOT, 'art', 'fuente', 'kart_hd.json')))
dec = lambda b, t: np.frombuffer(base64.b64decode(b), dtype=t)
tex_path = os.path.join(outdir('assets', 'models', 'preview'), '_kart_tex.jpg')
base_img = base_px = W = H = None

def cargar_textura():
    """Llamar después de cada reset(): reset borra las imágenes de Blender."""
    global base_img, base_px, W, H
    open(tex_path, 'wb').write(base64.b64decode(TEX.split(',')[-1]))
    base_img = bpy.data.images.load(tex_path); base_img.pack()
    W, H = base_img.size
    base_px = np.empty(W * H * 4, np.float32); base_img.pixels.foreach_get(base_px); base_px = base_px.reshape(-1, 4)
    os.remove(tex_path)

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
    sc = bpy.context.scene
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
        for hundir in (.015, .04):  # capas interiores del mismo color: tapan las rendijas
            capa = me.copy(); normales = [v.normal.copy() for v in me.vertices]
            for v, n in zip(capa.vertices, normales): v.co = v.co - n * hundir
            oc = bpy.data.objects.new(p['n'] + '_capa', capa); sc.collection.objects.link(oc); oc.parent = root
    # inicial en la nariz
    base = color or (.55, .3, .82)
    for r_, mm, dz in ((.42, mat('borde_' + letra, (1, .95, .8), .5), 0), (.34, mat('fondo_' + letra, tuple(c * .55 for c in base), .5), .02)):
        o = cyl((1.55 + dz, 0, .42), r_, .05, mm, (0, math.radians(62), 0), 32); o.parent = root
    cu = bpy.data.curves.new(letra, 'FONT'); cu.body = letra; cu.size = .40 if len(letra) > 1 else .52; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.offset = .012; cu.extrude = .01
    t = bpy.data.objects.new(letra, cu); sc.collection.objects.link(t); cu.materials.append(mat('letra_' + letra, (1, 1, 1), .4, emit=(1, 1, 1), emit_s=.4))
    t.parent = root; t.location = (1.62, 0, .46); t.rotation_euler = (math.radians(62), 0, math.radians(90))

def piloto(dino, root):
    sc = bpy.context.scene
    nuevos = imp('assets', 'models', 'raw', 'dino_' + dino + '.glb')
    e = bpy.data.objects.new('p_' + dino, None); sc.collection.objects.link(e)
    for o in nuevos:
        if o.parent is None: o.parent = e
    e.parent = root; e.location = (-.3, 0, -.1); e.scale = (1.5,) * 3
