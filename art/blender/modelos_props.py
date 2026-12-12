"""Decorado de pistas: helecho, hueso gigante, costilla gigante y volcán (GLB + previsualizaciones)."""
import sys, os, math, random, bmesh; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
random.seed(3)
PREV = outdir('assets', 'models', 'preview')
def preview(name, loc, target, lens=40):
    sc = bpy.context.scene; cam_look(sc, loc, target, lens); lights(sc)
    render(sc, os.path.join(PREV, name + '.png'), 640, 640, 32)
def ground():
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.01)); g = bpy.context.object
    g.data.materials.append(mat('suelo', (.85, .7, .45), .9)); return g

# --- Helecho
def helecho():
    sc = reset(); g1 = mat('hoja1', (.2, .72, .25), .6); g2 = mat('hoja2', (.45, .85, .3), .6)
    objs = []
    for f in range(9):
        yaw = f/9*2*math.pi; mm = g1 if f % 2 else g2
        for j in range(8):
            t = j/7; r = .15 + t*1.5; z = .25 + 1.0*math.sin(t*1.9) - .2*t*t
            x, y = r*math.cos(yaw), r*math.sin(yaw)
            objs.append(sphere((x, y, z), (.30*(1-.45*t)+.08, .13, .04), mm, 8, 6, (0, math.radians(-25+50*t), yaw)))
    cyl((0, 0, .22), .09, .5, g1)
    o = join([o for o in bpy.data.objects if o.type == 'MESH']); o.name = 'helecho'; export_glb('helecho')
    ground(); preview('helecho', (3.5, -3.5, 2.2), (0, 0, .7))
# --- Hueso gigante
def hueso():
    sc = reset(); b = mat('hueso', (.95, .9, .78), .55, bump=.2, noise=8)
    objs = [cyl((0, 0, .45), .26, 4, b, (0, math.pi/2, 0), 20)]
    for e in (-2.05, 2.05):
        for s in (-.27, .27): objs.append(sphere((e, s, .45), (.42, .42, .42), b, 18, 12))
    o = join(objs); o.name = 'hueso_gigante'; export_glb('hueso_gigante')
    ground(); preview('hueso_gigante', (5, -5, 3), (0, 0, .5))
# --- Costillas
def costilla():
    sc = reset(); b = mat('hueso', (.95, .9, .78), .55, bump=.2, noise=8); objs = []
    for k, x in enumerate((0, 1.1, 2.2)):
        bpy.ops.mesh.primitive_torus_add(major_radius=2.0*(1-.08*k), minor_radius=.2, major_segments=28, minor_segments=8, rotation=(math.radians(90), 0, 0), location=(x, 0, 0))
        o = bpy.context.object; bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT'); bm = bmesh.from_edit_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.001], context='VERTS')
        bmesh.update_edit_mesh(o.data); bpy.ops.object.mode_set(mode='OBJECT')
        o.data.materials.append(b); smooth(o); objs.append(o)
    o = join(objs); o.name = 'costilla_gigante'; export_glb('costilla_gigante')
    ground(); preview('costilla_gigante', (7, -6, 3.5), (1, 0, 1.2))
# --- Volcán
def volcan():
    sc = reset(); rock = mat('roca', (.42, .3, .3), .85, bump=.5, noise=4); top = mat('cima', (.22, .15, .17), .85)
    lava = mat('lava', (1, .35, .05), .5, emit=(1, .3, .03), emit_s=4); smoke = mat('humo', (.78, .78, .8), .9)
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=7, radius2=1.9, depth=6.5, location=(0, 0, 3.25))
    c = bpy.context.object; c.data.materials.append(rock); smooth(c); objs = [c]
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.9, depth=.2, location=(0, 0, 6.5)); d = bpy.context.object; d.data.materials.append(lava); objs.append(d)
    tilt = math.atan2(7-1.9, 6.5)
    for k in range(5):
        ph = k/5*2*math.pi+.3
        bpy.ops.mesh.primitive_cube_add(size=1, location=(4.5*math.cos(ph)*1.0, 4.5*math.sin(ph)*1.0, 3.3))
        r = bpy.context.object; r.scale = (.08, .45, 3.4); r.rotation_euler = (0, -tilt, ph); r.data.materials.append(lava); objs.append(r)
    for (x, y, z, s) in ((0, 0, 8.0, 1.2), (.8, .3, 9.2, 1.0), (-.4, -.2, 10.3, .8)): objs.append(sphere((x, y, z), (s, s, s), smoke, 14, 10))
    for (x, y, s) in ((5.5, 2, 1.6), (-5, 3, 1.3), (1, -6, 1.5)): objs.append(sphere((x, y, s*.5), (s, s, s*.8), rock, 12, 8))
    o = join(objs); o.name = 'volcan'; export_glb('volcan')
    ground(); preview('volcan', (18, -18, 9), (0, 0, 4), 35)
for f in (helecho, hueso, costilla, volcan): f()
