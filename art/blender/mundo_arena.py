"""El Nido del Cráter: arena redonda de la Batalla de huevos (modelo + datos de juego).
Coordenadas: x, y en planta y h = altura. En el juego: (x, h, y).
Sale assets/models/raw/mundo_arena.glb, assets/tracks/arena.json y vistas previas."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import _tex as TX
from _pista import luz, suelo, RAIZ

R = 62.0                       # radio jugable
PILARES = [(33*math.cos(a), 33*math.sin(a)) for a in (math.pi/4 + k*math.pi/2 for k in range(4))]
R_PILAR, R_NIDO = 3.6, 9.0

def polar(r, a): return (r*math.cos(a), r*math.sin(a))

def datos():
    """todo lo que el juego necesita saber de la arena"""
    pts = [[round(polar(40, k/96*math.tau)[0], 2), 0, round(polar(40, k/96*math.tau)[1], 2)] for k in range(96)]
    col = [dict(t='c', x=0, z=0, r=R_NIDO, y=2, h=6)] + [dict(t='c', x=round(x, 2), z=round(y, 2), r=R_PILAR, y=4, h=8) for x, y in PILARES]
    cajas = [[round(v, 2) for v in polar(r, k/8*math.tau + d)] for r, d in ((21, math.pi/8), (49, 0)) for k in range(8)]
    amb = []
    for k in range(24):
        x, y = polar(35, (k + .5)/24*math.tau)
        if all(math.hypot(x - a, y - b) > 7 for a, b in PILARES):
            amb.append([round(x, 2), .9, round(y, 2)])
    pads = []
    for k in range(4):
        a = k*math.pi/2 + math.pi/4
        x, y = polar(51, a)
        pads.append([round(x, 2), round(y, 2), round(math.atan2(-math.sin(a), math.cos(a)), 4)])   # mira en sentido del giro
    salidas = []
    for k in range(5):
        a = -math.pi/2 + k/5*math.tau
        x, y = polar(46, a)
        salidas.append([round(x, 2), round(y, 2), round(math.atan2(-x, -y), 4)])                    # mirando al nido
    return dict(id='arena', arena=R, pista=1, unlit=1, tunnel=None, halfWidth=R, spacing=round(math.tau*40/96, 3),
                largo=round(math.tau*40), pts=pts, colliders=col, jumps=[], glides=[], pads=pads, boxes=[],
                cajas=cajas, ambers=amb, salidas=salidas)

def construir():
    import bpy
    from _lib import reset, export_glb, outdir, cam_look, render
    sc = reset(); rs = np.random.RandomState(7)

    def material(nombre, tex=None):
        m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
        if tex is None:
            nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
        else:
            a = np.clip(tex, 0, 1); hh, ww, _ = a.shape
            im = bpy.data.images.new(nombre, ww, hh, alpha=False); px = np.ones((hh, ww, 4), np.float32); px[..., :3] = a
            im.pixels.foreach_set(px[::-1].ravel()); im.pack()
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
            mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 1
            nt.links.new(t.outputs['Color'], mix.inputs['Color1']); nt.links.new(vc.outputs['Color'], mix.inputs['Color2'])
            nt.links.new(mix.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 1
        return m

    msuelo = material('suelo', suelo())
    mroca = material('roca', TX.strata(512, 4, [(.96, .72, .46), (.86, .55, .34), (.99, .84, .58), (.80, .48, .30), (.93, .66, .42)], 5, False))
    mliso = material('liso')

    def malla(nombre, V, F, C, m, UV=None, liso=True):
        me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update()
        me.materials.append(m); me.polygons.foreach_set('use_smooth', [liso]*len(F))
        at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        rgba = np.ones((len(V), 4), np.float32); rgba[:, :3] = C
        at.data.foreach_set('color', rgba.ravel()); me.color_attributes.active_color = at
        if UV is not None:
            u = me.uv_layers.new(name='uv')
            lp = np.array([l.vertex_index for l in me.loops]); u.data.foreach_set('uv', np.asarray(UV, np.float32)[lp].ravel())
        o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o

    def torno(nombre, centro, perfil, seg, color, m, ruido=0.0, uv=None, sombra=True, adentro=False):
        """solido de revolucion: perfil = [(radio, altura), ...]; color(k, i) por anillo y gajo"""
        cx, cy, cz = centro; V = []; F = []; C = []; UV = []; K = len(perfil)
        for i in range(seg + 1):
            a = i/seg*math.tau
            for k, (r, h) in enumerate(perfil):
                j = 1 + ruido*(math.sin(a*5 + k*1.7) + math.sin(a*11 - k))*.5
                V.append((cx + r*j*math.cos(a), cy + r*j*math.sin(a), cz + h))
                C.append(color(k, i))
                UV.append((i/seg*(uv or 1), h/9.0))
        for i in range(seg):
            for k in range(K - 1):
                p = i*K + k
                F.append((p, p + 1, p + K + 1, p + K) if adentro else (p, p + K, p + K + 1, p + 1))   # el juego no dibuja caras traseras
        V = np.array(V, float); C = np.array(C, float)
        if sombra:                                  # luz horneada con la normal de cada vertice
            N = np.zeros_like(V)
            for f in F:
                a, b, c, d = (V[i] for i in f)
                n = np.cross(c - a, d - b)
                for i in f: N[i] += n
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
            C = C*luz(N)
        return malla(nombre, V, F, np.clip(C, 0, 1), m, UV if uv else None)

    # ---- suelo: anillos con la pista circular marcada
    anillos = np.r_[0, np.linspace(5, R + 3, 30)]; seg = 128
    V = []; C = []; UV = []; F = []
    for i in range(seg):
        a = i/seg*math.tau
        for k, r in enumerate(anillos):
            x, y = polar(r, a); V.append((x, y, 0)); UV.append((x/12, y/12))
            mancha = .5 + .5*math.sin(x*.11 + 2*math.sin(y*.07))*math.sin(y*.09)
            c = np.array((.99, .82, .54)) if 27 < r < 45 else np.array((.95, .72, .45))
            if r > R - 7: c = np.array((.50, .76, .22))
            if r < R_NIDO + 5: c = np.array((.86, .60, .38))
            C.append(c*(.90 + .14*mancha))
    K = len(anillos)
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(K - 1):
            F.append((i*K + k, i*K + k + 1, j*K + k + 1, j*K + k))
    malla('arena_suelo', V, F, np.clip(C, 0, 1), msuelo, UV)

    # ---- muro del crater: pared de estratos con borde verde, y afuera la ladera
    def cmuro(k, i): return (1, .93, .86) if k < 4 else ((.42, .78, .24) if i % 2 else (.36, .70, .20))
    torno('arena_muro', (0, 0, 0), [(R + 2.0, -.2), (R + 2.6, 2.5), (R + 3.6, 5.5), (R + 5.0, 8.4), (R + 6.5, 9.6), (R + 14, 8.0), (R + 34, -1.0)],
          120, cmuro, mroca, .025, 16, adentro=True)
    torno('arena_exterior', (0, 0, 0), [(R + 30, -1.1), (520, -1.2)], 48, lambda k, i: (.40, .68, .22), mliso, 0, None, False, adentro=True)

    # ---- piedras redondas al pie del muro (marcan el limite)
    def piedra(x, y, rad, tono):
        torno('piedra', (x, y, -.2), [(rad*1.0, 0), (rad*1.06, rad*.45), (rad*.8, rad*.95), (rad*.35, rad*1.2), (.01, rad*1.28)], 10,
              lambda k, i: tono, mliso, .09)
    for i in range(64):
        a = i/64*math.tau
        piedra(*polar(R + 1.6, a), 1.1 + .5*rs.rand(), (.80, .64, .50) if i % 3 else (.92, .78, .60))

    # ---- pilares de roca (obstaculos)
    for x, y in PILARES:
        torno('pilar', (x, y, -.2), [(R_PILAR, 0), (R_PILAR*.78, 2.4), (R_PILAR*.62, 6.0), (R_PILAR*.92, 7.0), (R_PILAR*.55, 8.4), (.01, 8.8)], 20,
              lambda k, i: (.98, .66, .40) if k in (1, 3) else (.90, .54, .32), mroca, .08, 3)

    # ---- nido central con huevos gigantes
    torno('nido', (0, 0, -.1), [(R_NIDO, 0), (R_NIDO*.96, 1.5), (R_NIDO*.82, 2.4), (R_NIDO*.66, 2.0), (R_NIDO*.3, 1.1), (.01, 1.0)], 40,
          lambda k, i: (.66, .44, .22) if (i + k) % 2 else (.80, .57, .30), mliso, .07)
    for i in range(70):                                   # ramas del nido
        a = i/70*math.tau + rs.rand()*.1; b = a + .34
        p = np.array((*polar(R_NIDO*.86, a), 1.5 + rs.rand())); q = np.array((*polar(R_NIDO*.9, b), 1.9 + rs.rand()*.8))
        d = q - p; n = np.cross(d, (0, 0, 1)); n /= np.linalg.norm(n); u = np.cross(n, d); u /= np.linalg.norm(u)
        V = [p + n*.22, p + u*.22, p - n*.22, p - u*.22, q + n*.14, q + u*.14, q - n*.14, q - u*.14]
        F = [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        malla('rama', V, F, [np.array((.58, .36, .18))*(1.15 if j % 4 == 1 else .85) for j in range(8)], mliso)
    def huevo(x, y, z, alto, color, pinta):
        perfil = [(alto*.36*math.sin(t)*(1 + .14*math.cos(t)) + .01, alto*.5*(1 - math.cos(t))) for t in np.linspace(0, math.pi, 14)]
        torno('huevo', (x, y, z), perfil, 24, lambda k, i: pinta if (k*7 + i*3) % 11 == 0 else color, mliso)
    huevo(0, 0, 1.0, 9.0, (1.0, .82, .18), (1.0, .96, .62))          # el Gran Huevo dorado
    huevo(4.2, 1.6, 1.2, 4.6, (.96, .94, .84), (.30, .66, .92))
    huevo(-3.4, -3.0, 1.2, 4.2, (.96, .94, .84), (.95, .46, .30))

    # ---- helechos y palmas sobre el borde, costillas gigantes y volcan de fondo
    def hoja(base, a, largo, ancho, sube, cae, color):
        V = []; C = []; F = []
        for i in range(8):
            t = i/7; d = largo*t
            h = sube*math.sin(t*math.pi*.75) - cae*t*t
            w = ancho*math.sin(math.pi*min(1, t*.92 + .06))
            px, py, pz = base[0] + math.cos(a)*d, base[1] + math.sin(a)*d, base[2] + h
            V += [(px - math.sin(a)*w, py + math.cos(a)*w, pz - .2*w), (px, py, pz), (px + math.sin(a)*w, py - math.cos(a)*w, pz - .2*w)]
            C += [np.array(color)*(.75 + .35*t)]*3
        for i in range(7):
            p = i*3
            F += [(p, p + 3, p + 4, p + 1), (p + 1, p + 4, p + 5, p + 2)]
        n = len(V)
        malla('hoja', V + V, F + [tuple(n + i for i in f[::-1]) for f in F], np.clip(C + C, 0, 1), mliso)
    for i in range(22):
        a = (i + .5)/22*math.tau + rs.rand()*.1
        x, y = polar(R + 9 + rs.rand()*3, a)
        alto = 5 + rs.rand()*5 if i % 2 else 1.0
        if i % 2:
            torno('tronco', (x, y, 8.4), [(.75, 0), (.55, alto*.5), (.45, alto)], 8, lambda k, j: (.68, .46, .28), mliso)
        for k in range(9):
            hoja((x, y, 8.6 + alto), k/9*math.tau + rs.rand()*.3, 5.5, 1.1, 2.4, 3.0, (.20, .72, .24) if k % 2 else (.34, .82, .28))
    def hueso_curvo(x, y, giro, alto):
        for lado in (-1, 1):
            V = []; C = []; F = []; n = 12
            for i in range(n):
                t = i/(n - 1); r = .9 - .55*t
                dx = lado*(alto*.55)*math.cos(t*1.9); h = alto*math.sin(t*1.9)
                px, py = x + math.cos(giro)*dx, y + math.sin(giro)*dx
                nx, nz = lado*math.cos(t*1.9), math.sin(t*1.9)      # normal de la curva
                for j in range(8):
                    b = j/8*math.tau; a1 = math.cos(b)*r*nx; a2 = math.sin(b)*r
                    V.append((px + math.cos(giro)*a1 - math.sin(giro)*a2, py + math.sin(giro)*a1 + math.cos(giro)*a2, h + math.cos(b)*r*nz))
                    C.append(np.array((.99, .94, .80))*(.84 + .16*math.cos(b)*nz))
            for i in range(n - 1):
                for j in range(8):
                    q = (i*8 + j, i*8 + (j + 1) % 8, (i + 1)*8 + (j + 1) % 8, (i + 1)*8 + j)
                    F.append(q if lado > 0 else q[::-1])
            malla('costilla', V, F, np.clip(C, 0, 1), mliso)
    for k in range(4):
        a = k*math.pi/2
        hueso_curvo(*polar(R + 8, a), a, 13)
    vx, vy = polar(230, math.pi/2)
    torno('volcan', (vx, vy, -2), [(120, 0), (80, 30), (48, 62), (30, 88), (24, 92), (18, 84)], 40,
          lambda k, i: (1.0, .42, .08) if k >= 4 else ((.60, .34, .28) if k >= 2 else (.44, .66, .26)), mliso, .06)

    export_glb('mundo_arena')
    os.makedirs(os.path.join(RAIZ, 'assets', 'tracks'), exist_ok=True)
    with open(os.path.join(RAIZ, 'assets', 'tracks', 'arena.json'), 'w') as f:
        json.dump(datos(), f, separators=(',', ':'))

    # ---- vistas previas sin luces, como se ve en el juego
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b or not out or not b.inputs['Base Color'].is_linked: continue
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(b.inputs['Base Color'].links[0].from_socket, e.inputs['Color'])
        nt.links.new(e.outputs['Emission'], out.inputs['Surface'])
    w = bpy.data.worlds.new('cielo'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.36, .66, 1, 1); bg.inputs['Strength'].default_value = 1
    PV = outdir('assets', 'models', 'preview')
    for nombre, pos, tg, lente in (('aerea', (0, -130, 105), (0, 0, 0), 34), ('dentro', (0, -52, 6), (0, 0, 4), 24)):
        cam_look(sc, pos, tg, lente); sc.camera.data.clip_end = 8000
        render(sc, os.path.join(PV, 'mundo_arena_%s.png' % nombre), 640, 360, 32, False)

if __name__ == '__main__':
    construir()
