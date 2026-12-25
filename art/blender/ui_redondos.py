"""Botones redondos con volumen y brillo para la carrera (corre en GitHub: workflow "Assets 3D").
Genera assets/ui/redondo_{azul,naranja,rosa,verde}.webp. Color liso y brillante, aro claro, sin contornos."""
import bpy, math, os
RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(RAIZ, 'assets', 'ui'); PV = os.path.join(RAIZ, 'assets', 'models', 'preview')
os.makedirs(OUT, exist_ok=True); os.makedirs(PV, exist_ok=True)

def mat(nombre, col, rough):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1)
    b.inputs['Roughness'].default_value = rough
    return m

def boton(col, ruta, px=256):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_torus_add(major_radius=.93, minor_radius=.11, major_segments=96, minor_segments=24)
    aro = bpy.context.object; bpy.ops.object.shade_smooth(); aro.data.materials.append(mat('aro', (.86, .82, .70), .22))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=.9)
    d = bpy.context.object; d.scale = (1, 1, .34); bpy.ops.object.shade_smooth(); d.data.materials.append(mat('gema', col, .16))
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2.14
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, 0, 5); sc.camera = co
    for nm, loc, e, sz, rot in (('k', (-2.2, 2.4, 3), 110, 1.6, (-40, -32, 0)), ('f', (2.4, -2, 2.5), 35, 4, (38, 42, 0))):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = e; L.size = sz
        o = bpy.data.objects.new(nm, L); o.location = loc; o.rotation_euler = tuple(math.radians(a) for a in rot); sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.8, .86, 1, 1); bg.inputs['Strength'].default_value = .5
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = px; sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'WEBP' if ruta.endswith('.webp') else 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 90
    sc.render.filepath = ruta; bpy.ops.render.render(write_still=True)

TONOS = dict(azul=(.02, .16, .55), naranja=(.95, .24, .01), rosa=(.68, .03, .22), verde=(.02, .42, .09))
for nombre, col in TONOS.items():
    boton(col, os.path.join(OUT, 'redondo_%s.webp' % nombre))
boton(TONOS['naranja'], os.path.join(PV, 'ui_redondos.png'), 640)
