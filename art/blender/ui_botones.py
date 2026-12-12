"""Botones de piedra con huesos, hechos con Blender (corre en GitHub: workflow "Assets 3D").
Genera assets/ui/boton-piedra.png (naranja), boton-piedra-verde.png (JUGAR) y boton-piedra-azul.png.
Estilo: colorido, brillante, suave, sin contornos."""
import bpy, math, os
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'ui'))
os.makedirs(OUT, exist_ok=True)

def mat(name, col, rough, bump, noise):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    tc = n.new('ShaderNodeTexCoord'); no = n.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = noise; no.inputs['Detail'].default_value = 8
    l.new(tc.outputs['Object'], no.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB'); l.new(no.outputs['Fac'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (col[0]*.62, col[1]*.62, col[2]*.62, 1)
    ramp.color_ramp.elements[1].color = (min(1, col[0]*1.05), min(1, col[1]*1.05), min(1, col[2]*1.05), 1)
    l.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if bump > 0:
        bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump
        l.new(no.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m

def build(stone, filename):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add(size=1)
    s = bpy.context.object; s.scale = (3.7, 0.9, 1.0); bpy.ops.object.transform_apply(scale=True)
    bv = s.modifiers.new('bv', 'BEVEL'); bv.width = .3; bv.segments = 8; bv.limit_method = 'NONE'
    ss = s.modifiers.new('ss', 'SUBSURF'); ss.levels = 2; ss.render_levels = 3
    bpy.ops.object.shade_smooth(); s.data.materials.append(mat('piedra', stone, .75, .6, 5))
    bone = mat('hueso', (.98, .93, .80), .5, .15, 9)
    def add(kind, loc, scale, rot=(0, 0, 0)):
        if kind == 'cyl': bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, location=loc, rotation=rot)
        else: bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, segments=32, ring_count=16)
        o = bpy.context.object; o.scale = scale; bpy.ops.object.shade_smooth(); o.data.materials.append(bone)
    for sx in (-1, 1):  # huesos solo en los extremos, el centro queda libre para el texto
        add('cyl', (sx*2.05, -.05, 0), (.13, .13, .75), (0, math.pi/2, 0))
        add('sph', (sx*2.4, -.05, .17), (.2, .2, .2)); add('sph', (sx*2.4, -.05, -.17), (.2, .2, .2))
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 5.3
    co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
    co.location = (0, -8, 1.4); co.rotation_euler = (math.radians(80), 0, 0); sc.camera = co
    for nm, loc, e, sz in (('k', (-3, -4, 6), 420, 6), ('f', (4, -5, 3), 110, 8)):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = e; L.size = sz
        lo = bpy.data.objects.new(nm, L); lo.location = loc
        lo.rotation_euler = (math.radians(50), 0, math.radians(-30 if loc[0] < 0 else 30)); sc.collection.objects.link(lo)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = .45
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x = 832; sc.render.resolution_y = 208; sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = os.path.join(OUT, filename); bpy.ops.render.render(write_still=True)

build((.92, .42, .10), 'boton-piedra.png')
build((.12, .62, .28), 'boton-piedra-verde.png')
build((.15, .35, .85), 'boton-piedra-azul.png')
