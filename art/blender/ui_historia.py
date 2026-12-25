"""Modo historia: el Gran Huevo, Trueno (el pterodáctilo ladrón) y las letras H-U-E-V-O. Sale assets/ui/*.webp."""
import sys, os, math; import numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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

def letra(ch):
    sc = escena()
    piedra = mat('piedra', (.93, .34, .02), .25, .1, emit=(.9, .35, .0), emit_s=.18)
    borde = mat('borde', (.99, .92, .66), .5)
    for grosor, m, prof, y in ((.075, borde, .10, .12), (.022, piedra, .16, -.02)):
        cu = bpy.data.curves.new(ch, 'FONT'); cu.body = ch; cu.size = 2.0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        cu.extrude = prof; cu.offset = grosor; cu.bevel_depth = .03; cu.bevel_resolution = 3
        o = bpy.data.objects.new(ch, cu); sc.collection.objects.link(o); cu.materials.append(m)
        o.location = (0, y, 0); o.rotation_euler = (math.radians(90), 0, 0)
    foto(sc, 'letra_' + ch, 192, 192, 2.3)

def gran_huevo():
    sc = escena()
    oro = mat('oro', (1, .66, .05), .22, .75, emit=(1, .6, .05), emit_s=.12)
    gema = mat('gema', (.10, .55, .95), .1, .3, emit=(.1, .5, 1), emit_s=.5)
    nido = mat('nido', (.42, .24, .08), .8, bump=.5)
    alto = 2.4
    torno([(alto*.36*math.sin(t)*(1 + .14*math.cos(t)) + .004, alto*.5*(1 - math.cos(t)) - 1.05) for t in [i/28*math.pi for i in range(29)]], oro)
    for i in range(7):
        a = i/7*math.tau; sphere((math.cos(a)*.86, math.sin(a)*.86, -.18), (.13, .13, .17), gema)
    for i in range(44):
        a = i/44*math.tau; b = a + .55
        p = Vector((math.cos(a)*.95, math.sin(a)*.95, -1.0 + (i % 3)*.12)); q = Vector((math.cos(b)*1.0, math.sin(b)*1.0, -.82 + (i % 4)*.09))
        d = q - p; cyl((p + q)/2, .075, d.length, nido, d.to_track_quat('Z', 'Y').to_euler())
    foto(sc, 'gran_huevo', 384, 384, 2.9, (0, 0, .05), 12)

def trueno():
    """retrato del pterodáctilo ladrón a partir del modelo del juego"""
    sc = escena()
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'models', 'ptero.glb'))
    bpy.context.view_layer.update()
    pts = []
    for o in sc.collection.all_objects:
        if o.type == 'MESH':
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    c = (lo + hi)/2; d = max(hi - lo)
    cam_look(sc, c + Vector((d*.95, -d*1.25, d*.45)), c, 55)
    ruta = os.path.join(OUT, 'trueno.webp')
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 90
    render(sc, ruta, 1600, 1600, 24)
    recortar(ruta, 480)

def recortar(ruta, lado):
    """encuadra lo que tiene algo dibujado (la caja del modelo con huesos no sirve para centrar)"""
    im = bpy.data.images.load(ruta); w, h = im.size
    a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    ys, xs = np.nonzero(a[..., 3] > .05)
    m = int(max(xs.max() - xs.min(), ys.max() - ys.min())*1.06) + 2
    lienzo = np.zeros((m, m, 4), np.float32); rec = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    oy, ox = (m - rec.shape[0])//2, (m - rec.shape[1])//2; lienzo[oy:oy + rec.shape[0], ox:ox + rec.shape[1]] = rec
    out = bpy.data.images.new('recorte', m, m, alpha=True); out.pixels.foreach_set(lienzo.ravel()); out.scale(lado, lado)
    out.filepath_raw = ruta; out.file_format = 'WEBP'; out.save()

for ch in 'HUEVO':
    letra(ch)
gran_huevo()
trueno()

# hoja de control para revisar desde el celular
sc = reset()
nombres = ['letra_H', 'letra_U', 'letra_E', 'letra_V', 'letra_O', 'gran_huevo', 'trueno']
for i, n in enumerate(nombres):
    im = bpy.data.images.load(os.path.join(OUT, n + '.webp'))
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
    e = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL')
    nt.links.new(t.outputs['Color'], e.inputs['Color']); nt.links.new(t.outputs['Alpha'], mx.inputs['Fac'])
    nt.links.new(tr.outputs['BSDF'], mx.inputs[1]); nt.links.new(e.outputs['Emission'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1.9, location=((i % 4)*2 - 3, 0, 1 - (i // 4)*2), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(m)
cam_front(sc, 8.2)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (.03, .09, .25, 1)
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'ui_historia.png'), 640, 360, 32, False)
