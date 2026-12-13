"""Ayudas comunes para los scripts de Blender (el workflow ignora archivos que empiezan con _)."""
import bpy, math, os, sys, random
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
def outdir(*p):
    d = os.path.join(ROOT, *p); os.makedirs(d, exist_ok=True); return d
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def setin(b, names, v):
    for n in names:
        if n in b.inputs:
            b.inputs[n].default_value = v; return
def mat(name, col, rough=.6, metal=0, emit=None, emit_s=0, trans=0, bump=0, noise=6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        setin(b, ['Emission Color', 'Emission'], (emit[0], emit[1], emit[2], 1)); setin(b, ['Emission Strength'], emit_s)
    if trans: setin(b, ['Transmission Weight', 'Transmission'], trans)
    if bump:
        no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = noise
        bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump
        l.new(no.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs['Normal'], b.inputs['Normal'])
    return m
def smooth(o, subsurf=0):
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.shade_smooth()
    if subsurf:
        s = o.modifiers.new('s', 'SUBSURF'); s.levels = subsurf; s.render_levels = subsurf
def sphere(loc, scale, m, seg=16, rings=10, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, rotation=rot, segments=seg, ring_count=rings)
    o = bpy.context.object; o.scale = scale; o.data.materials.append(m); smooth(o); return o
def cyl(loc, r, depth, m, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.data.materials.append(m); smooth(o); return o
def join(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); return bpy.context.object
def lights(sc, power=1.0):
    for nm, loc, e, sz, rz in (('k', (-4, -5, 6), 500*power, 6, -30), ('f', (5, -5, 3), 140*power, 8, 30)):
        L = bpy.data.lights.new(nm, 'AREA'); L.energy = e; L.size = sz
        o = bpy.data.objects.new(nm, L); o.location = loc
        o.rotation_euler = (math.radians(55), 0, math.radians(rz)); sc.collection.objects.link(o)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
def cam_front(sc, scale):
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = scale
    o = bpy.data.objects.new('c', c); sc.collection.objects.link(o)
    o.location = (0, -9, 0); o.rotation_euler = (math.radians(90), 0, 0); sc.camera = o
def cam_look(sc, loc, target, lens=40):
    c = bpy.data.cameras.new('c'); c.lens = lens
    o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = loc
    t = bpy.data.objects.new('t', None); t.location = target; sc.collection.objects.link(t)
    k = o.constraints.new('TRACK_TO'); k.target = t; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'; sc.camera = o
def render(sc, path, w, h, samples=32, transparent=True):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.film_transparent = transparent
    sc.view_settings.view_transform = 'Standard'; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
def export_glb(name):
    p = os.path.join(outdir('assets', 'models', 'raw'), name + '.glb')
    try: bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_apply=True, export_vertex_color='ACTIVE')
    except TypeError: bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_apply=True)
    return p
