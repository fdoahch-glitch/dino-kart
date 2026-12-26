"""Kart y piloto para las imágenes (portada, carga y selección). El workflow ignora archivos con _.
Usa la misma malla del juego (GK_KART, hecha por art/tools/kart_colores.py): se ve igual dentro y fuera de la carrera."""
import os, math, json, base64
import numpy as np
from _lib import *

def imp(*ruta):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, *ruta))
    return list(set(bpy.data.objects) - antes)

# ---- kart: la malla del juego, pintada por clases
s = open(os.path.join(ROOT, 'assets', 'data', 'modelos.js'), encoding='utf-8').read()
j = s.index('const GK_KART=') + len('const GK_KART='); KART = json.loads(s[j:s.index('\n', j)].rstrip(';'))
dec = lambda b, t: np.frombuffer(base64.b64decode(b), dtype=t)

def cargar_textura():
    """Ya no hay textura; se mantiene porque los scripts la llaman después de reset()."""

def paleta(color):  # igual que paleta() en index.html: carrocería, detalle, blanco, goma, metal
    c = color or (.55, .3, .82)
    return [c, (.16, .42, .86) if c[0] > .8 and c[1] > .6 else (1, .8, .12), (.95, .95, .93), (.17, .17, .21), (.66, .69, .75)]

def kart_xyz(x, y, z): return (z, -x, y)   # juego (derecha, arriba, adelante) -> Blender mirando +X

def hacer_kart(dino, color, letra, root):
    sc = bpy.context.scene
    mats = [mat('k%d_%s' % (i, dino), tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c), .32)
            for i, c in enumerate(paleta(color))]
    for p in KART['parts']:
        P = np.array(p['lo']) + dec(p['pos'], '<u2').reshape(-1, 3) * np.array(p['sc'])
        if p.get('c'): P = P + np.array(p['c'])
        F = dec(p['idx'], '<u4' if p.get('i32') else '<u2').reshape(-1, 3)
        cls = dec(p['cls'], 'u1')
        V = [kart_xyz(v[0] * 3.4, v[1] * 3.4 - .55, v[2] * 3.4) for v in P]
        me = bpy.data.meshes.new(p['n']); me.from_pydata(V, [], F.tolist()); me.update()
        for m in mats: me.materials.append(m)
        for poly, f in zip(me.polygons, F):
            poly.material_index = int(cls[f[0]]); poly.use_smooth = True
        # soldar las costuras entre colores para que el sombreado sea continuo
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bm.normal_update(); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(p['n'], me); sc.collection.objects.link(o); o.parent = root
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
    for o in nuevos:   # piel limpia como en Dino Run: el mapa de brillo granulado la hacia ver como plasticina
        for sl in getattr(o, 'material_slots', []):
            nt = sl.material.node_tree
            b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            for nombre, valor in (('Roughness', .42), ('Metallic', 0.0)):
                for l in list(b.inputs[nombre].links): nt.links.remove(l)
                b.inputs[nombre].default_value = valor
    e.parent = root; e.location = (-.3, 0, -.1); e.scale = (1.5,) * 3
