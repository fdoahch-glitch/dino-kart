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

def pintar(color, rgb):
    """Mismo giro de tono que el juego, aplicado a una lista de colores sRGB (n, 3)."""
    if color is None: return rgb
    r, g, b = color; mx, mn = max(color), min(color); d = mx - mn
    h = ((g - b) / d) % 6 if mx == r else (b - r) / d + 2 if mx == g else (r - g) / d + 4
    a = math.radians(round(h * 60 - 190)); c, n = math.cos(a), math.sin(a)
    # misma matriz que el filtro hue-rotate del navegador
    M = np.array([[.213 + c * .787 - n * .213, .715 - c * .715 - n * .715, .072 - c * .072 + n * .928],
                  [.213 - c * .213 + n * .143, .715 + c * .285 + n * .140, .072 - c * .072 - n * .283],
                  [.213 - c * .213 - n * .787, .715 - c * .715 + n * .715, .072 + c * .928 + n * .072]], np.float32)
    rgb = np.clip(rgb @ M.T, 0, 1)
    lum = rgb @ np.array([.213, .715, .072], np.float32)
    return np.clip(lum[:, None] + (rgb - lum[:, None]) * 1.15, 0, 1)

LUM = np.array([.213, .715, .072], np.float32)

def mediana_por_grupo(grupo, colores, n):
    """Color de luminancia mediana de cada grupo (0..n-1)."""
    orden = np.lexsort((colores @ LUM, grupo))
    cuenta = np.bincount(grupo, minlength=n)
    inicio = np.concatenate([[0], np.cumsum(cuenta)[:-1]])
    medio = np.minimum(inicio + cuenta // 2, len(orden) - 1)
    return colores[orden[medio]]

def colores_por_cara(P, U, F):
    """Un color limpio por triángulo. La textura es un mosaico de parches y los bordes de cada parche
    caen sobre el vecino (a menudo negro): muestrear la textura directa deja rayas como grietas."""
    uv = U[F]; centro = uv.mean(1, keepdims=True)
    muestras = np.concatenate([centro, centro * .5 + uv * .5], 1)  # 4 puntos por cara
    x = np.clip((muestras[..., 0] * W).astype(int), 0, W - 1)
    y = np.clip(((1 - muestras[..., 1]) * H).astype(int), 0, H - 1)
    c = base_px[y * W + x, :3]
    cara = mediana_por_grupo(np.repeat(np.arange(len(F)), 4), c.reshape(-1, 3), len(F))
    _, v = np.unique(np.round(P, 5), axis=0, return_inverse=True); G = v.reshape(-1)[F]
    for _ in range(3):  # quita los triángulos sueltos de otro color
        vert = mediana_por_grupo(G.reshape(-1), np.repeat(cara, 3, 0), G.max() + 1)
        cara = mediana_por_grupo(np.repeat(np.arange(len(F)), 3), vert[G].reshape(-1, 3), len(F))
    return cara

def con_color_de_cara(nombre, rough=.35):
    m = mat(nombre, (1, 1, 1), rough)
    a = m.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'tinte'
    m.node_tree.links.new(a.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m

def kart_xyz(x, y, z): return (z, -x, y)   # juego (derecha, arriba, adelante) -> Blender mirando +X

def hacer_kart(dino, color, letra, root):
    sc = bpy.context.scene
    m = con_color_de_cara('k_' + dino)
    for p in KART['parts']:
        pos = dec(p['pos'], '<u2').reshape(-1, 3).astype(np.float64)
        P = np.array(p['lo']) + pos * np.array(p['sc'])
        if p.get('c'): P = P + np.array(p['c'])
        U = dec(p['uv'], '<u2').reshape(-1, 2) / 65535
        F = dec(p['idx'], '<u4' if p.get('i32') else '<u2').reshape(-1, 3)
        V = [kart_xyz(v[0] * 3.4, v[1] * 3.4 - .55, v[2] * 3.4) for v in P]
        me = bpy.data.meshes.new(p['n']); me.from_pydata(V, [], F.tolist()); me.update()
        rgb = pintar(color, colores_por_cara(P, U, F))
        lin = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
        rgba = np.ones((len(F) * 3, 4), np.float32); rgba[:, :3] = np.repeat(lin, 3, 0)
        me.attributes.new('tinte', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', rgba.ravel())
        for poly in me.polygons: poly.use_smooth = True
        me.materials.append(m)
        o = bpy.data.objects.new(p['n'], me); sc.collection.objects.link(o); o.parent = root
        # capa interior: cada triángulo suelto, al doble de tamaño y un poco hundido, tapa las rendijas
        T = np.array(V, np.float64)[F]; c = T.mean(1, keepdims=True)
        nor = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nor /= np.linalg.norm(nor, axis=1, keepdims=True).clip(1e-12)
        if (nor * (c[:, 0] - c[:, 0].mean(0))).sum() < 0: nor = -nor  # que apunte hacia fuera
        capa_v = (c + (T - c) * 2 - nor[:, None] * .012).reshape(-1, 3)
        capa = bpy.data.meshes.new(p['n'] + '_capa')
        capa.from_pydata(capa_v.tolist(), [], np.arange(len(F) * 3).reshape(-1, 3).tolist()); capa.update()
        capa.attributes.new('tinte', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', rgba.ravel()); capa.materials.append(m)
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
