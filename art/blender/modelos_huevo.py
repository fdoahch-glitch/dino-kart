"""Caja de ítem: huevo de brillo con "?" en cuatro lados (GLB + previsualización)."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
sc = reset(); random.seed(5)
shell = mat('cascara', (.36, .12, .9), .18, emit=(.22, .06, .75), emit_s=.6)
white = mat('signo', (1, .97, .8), .35, emit=(1, .92, .6), emit_s=.9)
gold = mat('mancha', (1, .62, .05), .3, .3, emit=(1, .5, .02), emit_s=.6)
rx, rz = .55, .72
def radio(z):  # radio del huevo a la altura z (un poco más angosto arriba)
    return rx*math.sqrt(max(0.0, 1 - (z/rz)**2))*(1 - .1*z/rz)
objs = [sphere((0, 0, 0), (rx, rx, rz), shell, 32, 20)]
for v in objs[0].data.vertices:  # forma de huevo (coordenadas locales de la esfera unitaria)
    k = 1 - .1*v.co.z; v.co.x *= k; v.co.y *= k

# el "?" es un tubo redondeado (sin fuentes): arco de arriba, cuello y punto
ARCO = [(.17*math.cos(a), .17 + .17*math.sin(a)) for a in [math.radians(g) for g in range(175, -46, -13)]]
TRAZO = ARCO + [(.05, -.01), (.0, -.07), (0, -.13)]
def sobre(giro, x, z):  # punto (x, z) del dibujo plano, apoyado sobre el huevo
    r = radio(z) + .03; a = giro + x/max(radio(z), .2)
    return (r*math.sin(a), -r*math.cos(a), z)

def signo(giro, grosor=.062):
    cu = bpy.data.curves.new('q', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = grosor; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(TRAZO) - 1)
    for p, (x, z) in zip(sp.points, TRAZO):
        p.co = (*sobre(giro, x, z), 1)
    o = bpy.data.objects.new('q', cu); sc.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    q = bpy.data.objects.new('signo', me); sc.collection.objects.link(q); me.materials.append(white); smooth(q)
    partes = [q]
    for (x, z), s in ((TRAZO[0], grosor), (TRAZO[-1], grosor), ((0, -.31), grosor*1.35)):  # puntas redondas y punto
        partes.append(sphere(sobre(giro, x, z), (s, s, s), white, 10, 6))
    return partes
for k in range(4):
    objs += signo(k*math.pi/2)
for k in range(4):  # motas doradas entre los signos
    for z, s in ((.36, .085), (-.34, .11)):
        a = math.pi/4 + k*math.pi/2; r = radio(z)*.97
        objs.append(sphere((r*math.sin(a), -r*math.cos(a), z), (s, s, s), gold, 10, 6))
join(objs).name = 'huevo_item'
export_glb('huevo_item')
cam_look(sc, (1.2, -3.0, .8), (0, 0, 0)); lights(sc)
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'huevo_item.png'), 640, 640, 32)
