"""Marco de piedra con huesos en las esquinas (se usa como border-image de los paneles). Salida: assets/ui/marco-fosil.png"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
sc = reset()
st = mat('piedra', (.86, .55, .3), .75, bump=.6, noise=5)
bone = mat('hueso', (.98, .93, .8), .5, bump=.15, noise=9)
S, T = 1.9, .26  # mitad del lado y mitad del grosor
bars = [((0, S, 0), (S+T, T, .3)), ((0, -S, 0), (S+T, T, .3)), ((S, 0, 0), (T, S+T, .3)), ((-S, 0, 0), (T, S+T, .3))]
objs = []
for loc, sc3 in bars:
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = (sc3[0]*2, sc3[1]*2, sc3[2]*2)
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new('b', 'BEVEL'); b.width = .12; b.segments = 5; b.limit_method = 'NONE'
    o.data.materials.append(st); smooth(o, 2); objs.append(o)
for sx in (-1, 1):
    for sy in (-1, 1):
        sphere((sx*(S+.02), sy*(S+.02), .22), (.4, .4, .3), bone, 24, 14)
        sphere((sx*(S+.38), sy*(S-.15), .2), (.18, .18, .16), bone); sphere((sx*(S-.15), sy*(S+.38), .2), (.18, .18, .16), bone)
cam_front(sc, 4.9); lights(sc)
render(sc, os.path.join(outdir('assets', 'ui'), 'marco-fosil.png'), 512, 512, 48)
