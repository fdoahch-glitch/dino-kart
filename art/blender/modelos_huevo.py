"""Caja de ítem: huevo de brillo con "?" en cuatro lados (GLB + previsualización)."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import bmesh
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

def signo(giro):
    cu = bpy.data.curves.new('q', 'FONT'); cu.body = '?'; cu.size = .95
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.offset = .022  # trazo grueso: se lee de lejos
    cu.resolution_u = 4
    o = bpy.data.objects.new('q', cu); sc.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    ys = [v.co.y for v in bm.verts]; cy = (max(ys) + min(ys))/2
    for v in bm.verts:  # envolver el texto plano sobre el huevo
        x, z = v.co.x, v.co.y - cy
        r = radio(z) + .022; a = giro + x/max(radio(z), .2)
        v.co = (r*math.sin(a), -r*math.cos(a), z)
    bm.normal_update()
    for f in bm.faces:  # normales hacia afuera
        c = f.calc_center_median()
        if f.normal.x*c.x + f.normal.y*c.y < 0: f.normal_flip()
    bm.to_mesh(me); bm.free()
    q = bpy.data.objects.new('signo', me); sc.collection.objects.link(q); me.materials.append(white); return q
for k in range(4):
    objs.append(signo(k*math.pi/2))
for k in range(4):  # motas doradas entre los signos
    for z, s in ((.36, .085), (-.34, .11)):
        a = math.pi/4 + k*math.pi/2; r = radio(z)*.97
        objs.append(sphere((r*math.sin(a), -r*math.cos(a), z), (s, s, s), gold, 10, 6))
join(objs).name = 'huevo_item'
export_glb('huevo_item')
cam_look(sc, (1.2, -3.0, .8), (0, 0, 0)); lights(sc)
render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'huevo_item.png'), 640, 640, 32)
