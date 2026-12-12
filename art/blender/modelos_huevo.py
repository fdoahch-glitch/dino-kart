"""Caja de ítem en forma de huevo (GLB + previsualización)."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
sc = reset(); random.seed(5)
shell = mat('cascara', (.3, .85, .78), .35, emit=(.1, .5, .45), emit_s=.5)
spot = mat('mancha', (1, .55, .12), .45, emit=(.8, .3, .05), emit_s=.4)
gold = mat('anillo', (1, .8, .3), .3, .6)
rx, rz = .5, .68
objs = [sphere((0, 0, 0), (rx, rx, rz), shell, 28, 18)]
for k in range(10):
    th = random.uniform(0, 2*math.pi); ph = random.uniform(.35, 2.8)
    x, y, z = rx*math.sin(ph)*math.cos(th)*.98, rx*math.sin(ph)*math.sin(th)*.98, rz*math.cos(ph)*.98
    objs.append(sphere((x, y, z), (.1, .1, .1), spot, 10, 6))
bpy.ops.mesh.primitive_torus_add(major_radius=rx*.97, minor_radius=.045, location=(0, 0, .05), major_segments=32, minor_segments=8)
t = bpy.context.object; t.data.materials.append(gold); smooth(t); objs.append(t)
join(objs).name = 'huevo_item'
export_glb('huevo_item')
cam_look(sc, (2.4, -2.8, 1.4), (0, 0, 0)); lights(sc)
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'huevo_item.png'), 640, 640, 32)
