"""Arte de la pantalla de carga: los cinco pilotos en sus karts corriendo en el Valle del Toqui.
Usa los mismos modelos del juego. Sale assets/ui/carga.webp."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
from _kart import *
from mathutils import Vector, Matrix

sc = reset()
data = json.load(open(os.path.join(ROOT, 'assets', 'tracks', 'toqui.json')))
PTS = [Vector((p[0], p[2], p[1])) for p in data['pts']]; N = len(PTS)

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

cargar_textura()

def orientar(i, lado, alto=0):
    a, b = PTS[(i - 1) % N], PTS[(i + 1) % N]; t = (b - a); t.z = 0; t.normalize()
    r = Vector((t.y, -t.x, 0))
    return PTS[i % N] + r * lado + Vector((0, 0, alto)), math.atan2(t.y, t.x)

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
