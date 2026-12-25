"""Pilotos: los 5 dinos chilenos de Dino Run (art/fuente/dinos, con esqueleto) sentados para ir en el kart.
Sale un GLB por dino con nodos hd (cabeza), tl (cola) y sh_L / sh_R (brazos) para animarlos en el juego.
Miran hacia +X, Z arriba, asiento en el origen."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
import bmesh
import numpy as np
from mathutils import Vector, Matrix

DINOS = ['chilesaurus', 'atacamatitan', 'arackar', 'gonkoken', 'stegouros']
# inclinacion del tronco (grados) y direcciones del cuello (adelante, arriba) por especie
POSE = {'chilesaurus': (40, (.4, .92)), 'atacamatitan': (50, (.3, .95)), 'arackar': (55, (.35, .94)),
        'gonkoken': (60, (.35, .94)), 'stegouros': (55, (.55, .84))}
def upd(): bpy.context.view_layer.update()

def aclarar():
    """piel mas clara y saturada: en el juego se mira de espaldas y la textura original se veia oscura"""
    vistas = set()
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or not b.inputs['Base Color'].is_linked: continue
        n = b.inputs['Base Color'].links[0].from_node
        if n.type != 'TEX_IMAGE' or not n.image or n.image.name in vistas: continue
        im = n.image; vistas.add(im.name)
        a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
        rgb = np.power(np.clip(a[:, :3], 0, 1), .72)
        gris = rgb @ np.array([.3, .59, .11], np.float32)
        a[:, :3] = np.clip(gris[:, None] + (rgb - gris[:, None]) * 1.18, 0, 1)
        im.pixels.foreach_set(a.ravel()); im.update(); im.pack()

# volante del kart del juego (assets/data/modelos.js), en coordenadas del kart: adelante, arriba, al lado
VOLANTE = (.46, .52, .29)
ASIENTO = (-.3, -.1)     # donde el juego sienta al dino (PILOTO.z, PILOTO.y en index.html)

def evaluados(mesh):
    """vertices de la malla tal como quedan con la pose puesta, en el mundo"""
    o = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = o.to_mesh()
    co = [o.matrix_world @ v.co for v in me.vertices]; o.to_mesh_clear(); return co

def encuadre(mesh, arm, fwd):
    """transformacion que orienta a +X, asienta en el origen y escala; devuelve tambien el alto final"""
    P = arm.pose.bones; W = arm.matrix_world
    hips = W @ P['Hips'].head; wf = (W.to_3x3() @ fwd).normalized()
    R = Matrix.Rotation(-math.atan2(wf.y, wf.x), 4, 'Z')
    co = [R @ c for c in evaluados(mesh)]
    hp = R @ hips
    names = [g.name for g in mesh.vertex_groups]
    body = []
    for v, c in zip(mesh.data.vertices, co):
        g = max(v.groups, key=lambda g: g.weight, default=None)
        n = names[g.group] if g else ''
        if not ((n.startswith('Tail') and n != 'Tail1') or n == 'Head' or 'Front' in n or 'Arm' in n) and abs(c.x - hp.x) < .12: body.append(c)
    seat = min((c.z for c in body), default=hp.z - .1)
    s = min(2.0 / (max(c.z for c in co) - seat), 2.1 / (max(c.x for c in co) - min(c.x for c in co)))
    T = Matrix.Scale(s, 4) @ Matrix.Translation((-hp.x - .12, -hp.y, -seat)) @ R
    return T, s * (max(c.z for c in co) - min(c.z for c in co))

def al_volante(name, arm, mesh, T, H, side, up, fwd, turn):
    """dobla hombro y codo para que cada mano quede sobre el aro del volante (alarga el brazo si no llega)"""
    P = arm.pose.bones; W = arm.matrix_world; Wi = W.inverted()
    escala = min(1.5, 2.7 / H)          # la misma escala con que el juego pone al dino
    names = [g.name for g in mesh.vertex_groups]
    for s in ('L', 'R'):
        base = s + ('_Front' if s + '_Front1' in P else '_Arm')
        b1, b2, b3 = P[base + '1'], P[base + '2'], P[base + '3']
        lado = 1 if (T @ (W @ b1.head)).y > 0 else -1
        meta = Vector(((VOLANTE[0] - ASIENTO[0]) / escala, lado * VOLANTE[2] / escala, (VOLANTE[1] - ASIENTO[1]) / escala))
        meta = Wi @ (T.inverted() @ meta)        # al espacio del esqueleto
        fuera = side if (b1.head - P['Hips'].head).dot(side) > 0 else -side
        def mano():
            co = evaluados(mesh); pts = []
            for v in mesh.data.vertices:
                g = max(v.groups, key=lambda g: g.weight, default=None)
                if g and names[g.group] == base + '3': pts.append(co[v.index])
            return Wi @ (sum(pts, Vector()) / len(pts)) if pts else b3.head.copy()
        for paso in range(4):
            S = b1.head.copy(); E = b2.head.copy(); Wr = b3.head.copy()
            obj = meta - (mano() - Wr)            # donde debe quedar la muneca
            l1 = (E - S).length; l2 = (Wr - E).length
            d = obj - S; dist = d.length
            if paso == 0 and dist > .96 * (l1 + l2):
                k = min(1.9, dist / (.96 * (l1 + l2))); b1.scale = b1.scale * k; upd(); continue
            dist = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, dist)); d.normalize()
            a = math.acos(max(-1, min(1, (l1*l1 + dist*dist - l2*l2) / (2*l1*dist))))
            codo = fuera * .8 - up * .6; codo = (codo - d * codo.dot(d)).normalized()
            d1 = (d * math.cos(a) + codo * math.sin(a)).normalized()
            turn(b1, (b2.head - b1.head).normalized().rotation_difference(d1))
            turn(b2, (b3.head - b2.head).normalized().rotation_difference((S + d * dist - b2.head).normalized()))
        print('MANO', name, s, 'error', round((mano() - meta).length * T.to_scale().x * escala, 3))

def build(name):
    sc = reset()
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'art', 'fuente', 'dinos', name + '.glb'))
    arm = next(o for o in sc.objects if o.type == 'ARMATURE')
    mesh = next(o for o in sc.objects if o.type == 'MESH' and o.find_armature())
    arm.animation_data_clear()
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    upd()
    P = arm.pose.bones
    W = arm.matrix_world; Wi = W.inverted()
    up = (Wi.to_3x3() @ Vector((0, 0, 1))).normalized()
    f = P['Head'].head - P['Hips'].head; fwd = (f - up * f.dot(up)).normalized()
    side = up.cross(fwd).normalized()
    rest_head = P['Head'].matrix.to_quaternion()
    def V(a, b, c=0): return (fwd * a + up * b + side * c).normalized()
    def turn(pb, q):
        h = pb.head.copy()
        pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
        upd()
    def aim(a, b, d):
        if a not in P or b not in P: return
        cur = (P[b].head - P[a].head).normalized()
        turn(P[a], cur.rotation_difference(d))
    pitch, neck = POSE[name]
    a = math.radians(pitch)
    turn(P['Hips'], fwd.rotation_difference(V(math.cos(a), math.sin(a))))
    necks = [n for n in ('Neck1', 'Neck2', 'Neck3', 'Neck4') if n in P] + ['Head']
    for i in range(len(necks) - 1):
        t = i / max(1, len(necks) - 2)
        aim(necks[i], necks[i + 1], V(neck[0] + .35 * t, neck[1] - .25 * t))
    # la cabeza queda mirando al frente, como en reposo
    h = P['Head']; m = rest_head.to_matrix().to_4x4(); m.translation = h.head.copy(); h.matrix = m; upd()
    for s in ('L', 'R'):
        k = 1 if (P[s + '_Hind1'].head - P['Hips'].head).dot(side) > 0 else -1
        aim(s + '_Hind1', s + '_Hind2', V(1, .12, .32 * k))
        aim(s + '_Hind2', s + '_Hind3', V(.75, -.65, .05 * k))
    tails = [n for n in ('Tail1', 'Tail2', 'Tail3', 'Tail4', 'Tail5') if n in P]
    curve = [(-1, .12), (-.8, .6), (-.45, .9), (-.1, 1), (.2, 1)]
    for i in range(len(tails) - 1):
        aim(tails[i], tails[i + 1], V(*curve[i]))
    # proporciones de dibujo animado: cabeza grande y cola corta (de atras se ve el dino, no un palito)
    P['Head'].scale = P['Head'].scale * 1.42; upd()
    P['Tail1'].scale = P['Tail1'].scale * .78; upd()
    T, H = encuadre(mesh, arm, fwd)
    al_volante(name, arm, mesh, T, H, side, up, fwd, turn)
    joints = {'hd': W @ P['Head'].head, 'tl': W @ P['Tail1'].head}
    for s in ('L', 'R'):
        n = s + ('_Front1' if s + '_Front1' in P else '_Arm1'); joints['sh_' + s] = W @ P[n].head
    hips = W @ P['Hips'].head; wf = (W.to_3x3() @ fwd).normalized()
    # hornear la pose en la malla
    names = [g.name for g in mesh.vertex_groups]
    weights = []
    for v in mesh.data.vertices:
        acc = {}
        for g in v.groups:
            n = names[g.group]
            part = ('tl' if n.startswith('Tail') and n != 'Tail1' else 'hd' if n == 'Head' else
                    'sh_' + n[0] if n[:2] in ('L_', 'R_') and ('Front' in n or 'Arm' in n) else 'body')
            acc[part] = acc.get(part, 0) + g.weight
        weights.append(max(acc, key=acc.get) if acc else 'body')
    cuello = []   # cuanto pertenece cada vertice al cuello, para engrosarlo
    for v in mesh.data.vertices:
        tot = sum(g.weight for g in v.groups) or 1
        cuello.append(sum(g.weight for g in v.groups if names[g.group].startswith('Neck')) / tot)
    bpy.context.view_layer.objects.active = mesh
    for m in list(mesh.modifiers):
        if m.type == 'ARMATURE': bpy.ops.object.modifier_apply(modifier=m.name)
    mw = mesh.matrix_world.copy(); mesh.parent = None; mesh.data.transform(mw); mesh.matrix_world = Matrix.Identity(4)
    bpy.data.objects.remove(arm)
    for o in list(sc.objects):
        if o != mesh: bpy.data.objects.remove(o)
    mesh.data.transform(T)
    # mas redondo: inflar cuerpo y sobre todo cuello; las costuras comparten normal para que no se abran
    def llave(v): return (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
    normal = {}
    for v in mesh.data.vertices:
        normal[llave(v)] = normal.get(llave(v), Vector()) + v.normal
    mover = []
    for v, w, c in zip(mesh.data.vertices, weights, cuello):
        g = .045 if w == 'body' else .012
        mover.append(normal[llave(v)].normalized() * (g + .075 * c))
    for v, m in zip(mesh.data.vertices, mover): v.co += m
    mesh.data.update()
    aclarar()
    joints = {k: T @ v for k, v in joints.items()}
    if joints['sh_L'].y > joints['sh_R'].y:  # en el juego sh_L es el del lado -Y
        joints['sh_L'], joints['sh_R'] = joints['sh_R'], joints['sh_L']
        weights = [{'sh_L': 'sh_R', 'sh_R': 'sh_L'}.get(w, w) for w in weights]
    face = [max((weights[i] for i in p.vertices), key=[weights[i] for i in p.vertices].count) for p in mesh.data.polygons]
    for part in ('hd', 'tl', 'sh_L', 'sh_R', 'body'):
        o = mesh.copy(); o.data = mesh.data.copy(); sc.collection.objects.link(o); o.name = 'm_' + part
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bf for bf in bm.faces if face[bf.index] != part], context='FACES')
        bm.to_mesh(o.data); bm.free(); o.vertex_groups.clear()
        for p in o.data.polygons: p.use_smooth = True
        if part != 'body':
            e = bpy.data.objects.new(part, None); sc.collection.objects.link(e); e.location = joints[part]; upd()
            o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    bpy.data.objects.remove(mesh)
    export_glb('dino_' + name)

for n in DINOS: build(n)

# vista previa: los cinco en fila, de frente en 3/4 y de lado
for tag, rz in (('', -55), ('_lado', 0)):
    sc = reset()
    for i, n in enumerate(DINOS):
        antes = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'models', 'raw', 'dino_' + n + '.glb'))
        root = bpy.data.objects.new('r' + str(i), None); sc.collection.objects.link(root)
        for o in set(sc.objects) - antes - {root}:
            if o.parent is None: o.parent = root
        root.location = ((i - 2) * 2.6, 0, 0); root.rotation_euler = (0, 0, math.radians(rz))
    lights(sc); cam_look(sc, (0, -20, 5), (0, 0, .9), 52)
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'modelos_pilotos' + tag + '.png'), 1280, 360, transparent=False)
