"""Los 4 dinos sentados (Chilesaurus, Atacamatitan, Arackar, Stegouros) con cabeza, mandíbula, cola y brazos animables.
Mira hacia +X, Z arriba (igual que el dino del juego). Nodos: hd (cabeza), jw (mandíbula), tl (cola), sh_L / sh_R (hombros)."""
import sys, os, math, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
V = mathutils = None
import mathutils
DIN = {
 'dino_chilesaurus': dict(c=(.38,.74,.4), b=(.99,.92,.66), st=(.2,.52,.3), neck=1.2, nr=.44, head=1.2, tail=2.7, spot=1),
 'dino_atacamatitan': dict(c=(.88,.56,.34), b=(.99,.92,.72), st=(.62,.3,.18), neck=2.6, nr=.52, head=1.0, tail=3.4, pl=1),
 'dino_arackar': dict(c=(.46,.64,.85), b=(.97,.92,.82), st=(.25,.38,.66), neck=2.0, nr=.47, head=1.0, tail=3.1, stripe=1),
 'dino_stegouros': dict(c=(.66,.42,.3), b=(.96,.85,.65), st=(.97,.66,.2), neck=.7, nr=.5, head=1.1, tail=2.1, pl=1, blade=1),
}
def bez(p, t):
    q = [mathutils.Vector(x) for x in p]
    while len(q) > 1: q = [q[i].lerp(q[i+1], t) for i in range(len(q)-1)]
    return q[0]
def parent_to(o, e):
    o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
def empty(name, loc):
    e = bpy.data.objects.new(name, None); e.location = loc; bpy.context.scene.collection.objects.link(e); bpy.context.view_layer.update(); return e
def build(name, P):
    sc = reset(); random.seed(7)
    sk = mat('piel', P['c'], .5); be = mat('panza', P['b'], .55); st = mat('detalle', P['st'], .5)
    wh = mat('ojo', (1, 1, 1), .25); bk = mat('pupila', (.04, .03, .05), .3); mo = mat('boca', (.9, .35, .4), .5)
    sph = lambda loc, sc3, m, **k: sphere(loc, sc3, m, k.get('seg', 18), k.get('rings', 12))
    sph((-.05, 0, 1.0), (1.15, .78, .8), sk, seg=28, rings=18)
    sph((.02, 0, .8), (1.1, .76, .62), be, seg=24, rings=14)
    N = P['neck']*.88; h = P['head']
    pts = [(.35, 0, 1.05), (.5+.15*N, 0, 1.05+.45*N), (.7+.3*N, 0, 1.05+.95*N), (.95+.4*N, 0, 1.05+1.3*N)]
    for i in range(12):
        t = i/11; p = bez(pts, t); r = P['nr']*(1.2-.55*t); sph(p, (r, r, r), sk, seg=14, rings=10)
    ne = mathutils.Vector(pts[-1])
    hd = empty('hd', ne)
    parts = [sph(ne+mathutils.Vector((.3*h, 0, .02*h)), (.52*h, .38*h, .38*h), sk, seg=22, rings=14),
             sph(ne+mathutils.Vector((.72*h, 0, -.06*h)), (.4*h, .27*h, .25*h), sk, seg=18, rings=12)]
    for sy in (-1, 1):
        parts.append(sph(ne+mathutils.Vector((.42*h, sy*.27*h, .17*h)), (.14*h,)*3, wh))
        parts.append(sph(ne+mathutils.Vector((.5*h, sy*.3*h, .18*h)), (.075*h,)*3, bk))
        parts.append(sph(ne+mathutils.Vector((.36*h, sy*.3*h, .02*h)), (.1*h, .06*h, .06*h), st))
    for o in parts: parent_to(o, hd)
    jw = empty('jw', ne+mathutils.Vector((.08*h, 0, -.2*h))); parent_to(jw, hd)
    j = sph(ne+mathutils.Vector((.4*h, 0, -.22*h)), (.4*h, .22*h, .13*h), be); parent_to(j, jw)
    t = P['tail']*.9; base = mathutils.Vector((-.9, 0, .95)); tl = empty('tl', base)
    tp = [(-.9, 0, .95), (-.9-.4*t, 0, .75), (-.9-.75*t, 0, .9), (-.9-t, 0, 1.35)]
    for i in range(14):
        u = i/13; p = bez(tp, u); r = P['nr']*1.35*math.pow(1-u, .9)+.04
        o = sph(p, (r, r, r), sk, seg=12, rings=8); parent_to(o, tl)
    if P.get('blade'):
        e = bez(tp, 1.0); o = sph(e+mathutils.Vector((-.1, 0, .15)), (.75, .5, .06), st, 20, 10); parent_to(o, tl)
    for sy in (-1, 1):
        shd = empty('sh_L' if sy < 0 else 'sh_R', (.4, sy*.62, 1.0))
        ap = [(.4, sy*.62, 1.0), (.6, sy*.67, .75), (.95, sy*.64, .68), (1.18, sy*.62, .8)]
        for i, q in enumerate(ap):
            r = .15 if i < 3 else .19
            o = sph(q, (r, r, r), sk, seg=12, rings=8); parent_to(o, shd)
    top = lambda x: 1.0+.8*math.sqrt(max(0, 1-(x/1.15)**2))
    if P.get('pl'):
        for i, x in enumerate((-.7, -.35, 0, .35, .7)):
            s = .22 if P.get('blade') else .16
            sph((x, 0, top(x+.05)-.02), (s*1.3, s, s*1.1), st, 12, 8)
        for i in range(5):
            u = (i+1)/7; p = bez(tp, u)
            if P.get('blade'): pass
            o = sph(p+mathutils.Vector((0, 0, P['nr']*.9*(1-u)+.02)), (.11, .09, .13), st, 10, 6); parent_to(o, tl)
    if P.get('stripe'):
        for x in (-.8, -.45, -.1, .25, .6):
            f = math.sqrt(max(.05, 1-((x+.05)/1.15)**2)); sph((x, 0, 1.0), (.06, .79*f*1.03, .8*f*1.03), st, 16, 10)
    if P.get('spot'):
        for k in range(14):
            th = random.uniform(-.6, 2.4); ph = random.uniform(.5, 2.5)
            x, y, z = -.05+1.15*math.sin(ph)*math.cos(th), .78*math.sin(ph)*math.sin(th), 1.0+.8*math.cos(ph)
            if z < .85: continue
            sph((x*.98, y*.98, z), (.11, .11, .11), st, 8, 6)
    export_glb(name)
    # vista previa
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -.01)); g = bpy.context.object; g.data.materials.append(mat('suelo', (.85, .75, .5), .9))
    cam_look(sc, (4.5, -6.5, 3.2), (.6, 0, 1.4), 45); lights(sc, 1.2)
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), name + '.png'), 640, 640, 32, False)
for n, P in DIN.items(): build(n, P)
