"""Amonite (concha en espiral) para el cargador. Salida: assets/ui/amonite.png"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
sc = reset()
cu = bpy.data.curves.new('esp', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 6; cu.use_fill_caps = True
sp = cu.splines.new('POLY'); N = 90; sp.points.add(N-1)
for i in range(N):
    a = i/(N-1)*3.6*math.pi; r = .29*math.exp(.11*a)
    p = sp.points[i]; p.co = (r*math.cos(a), 0, r*math.sin(a), 1); p.radius = .03 + .33*r
o = bpy.data.objects.new('amonite', cu); sc.collection.objects.link(o)
m = bpy.data.materials.new('concha'); m.use_nodes = True
n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .45
tc = n.new('ShaderNodeTexCoord'); vl = n.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'
mp = n.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = .2; mp.inputs['From Max'].default_value = 1.2
rp = n.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (.55, .22, .06, 1); rp.color_ramp.elements[1].color = (1, .78, .45, 1)
l.new(tc.outputs['Object'], vl.inputs[0]); l.new(vl.outputs['Value'], mp.inputs['Value']); l.new(mp.outputs['Result'], rp.inputs['Fac']); l.new(rp.outputs['Color'], b.inputs['Base Color'])
no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 14; bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5
l.new(no.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs['Normal'], b.inputs['Normal'])
o.data.materials.append(m)
cam_front(sc, 3.3); lights(sc)
render(sc, os.path.join(outdir('assets', 'ui'), 'amonite.png'), 512, 512, 48)
