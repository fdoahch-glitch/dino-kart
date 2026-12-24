"""Arte del menú: un retrato de cada dino en su kart (fondo transparente) y la portada de inicio.
Sale assets/ui/piloto_<dino>.webp y assets/ui/portada.webp."""
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _lib import *
from _kart import *
from mathutils import Vector

# (dino, color del kart como en el juego, inicial)
PILOTOS = [('chilesaurus', (.96, .47, .16), 'CH'), ('atacamatitan', (.86, .26, .3), 'T'), ('arackar', (.18, .56, .86), 'A'),
           ('gonkoken', None, 'G'), ('stegouros', (.96, .72, .14), 'S')]

def mundo_fondo(sc, fuerza, color):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (*color, 1); bg.inputs['Strength'].default_value = fuerza

def sol(sc, energia, rot):
    l = bpy.data.lights.new('sol', 'SUN'); l.energy = energia; l.color = (1, .94, .84); l.angle = .15
    o = bpy.data.objects.new('sol', l); sc.collection.objects.link(o); o.rotation_euler = rot; return o

# ---- retratos para la selección
def retrato(dino, color, letra):
    sc = reset(); cargar_textura()
    root = bpy.data.objects.new('kart_' + dino, None); sc.collection.objects.link(root)
    hacer_kart(dino, color, letra, root); piloto(dino, root)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in sc.objects if o.type == 'MESH' for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    # sombra de contacto bajo las ruedas
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, lo.z - .01))
    bpy.context.object.is_shadow_catcher = True
    mundo_fondo(sc, .75, (.85, .92, 1))
    sol(sc, 2.8, (math.radians(45), 0, math.radians(55)))
    # camara en 3/4 de frente; la distancia se calcula para que todo quepa justo
    centro = (lo + hi) / 2
    hacia = Vector((1, -.72, .30)).normalized()
    der = Vector((0, 0, 1)).cross(hacia).normalized(); arriba = hacia.cross(der)
    medio = 18 / 80
    dist = max(max(abs((p - centro).dot(der)), abs((p - centro).dot(arriba))) / medio + (p - centro).dot(hacia) for p in pts)
    cam_look(sc, centro + hacia * dist * 1.06, centro, 80)
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.quality = 90
    render(sc, os.path.join(outdir('assets', 'ui'), 'piloto_' + dino + '.webp'), 640, 640, 48)

# ---- portada: los cinco en la pista de Loma Koken, a la derecha para dejar sitio al logo y a los botones
def portada(mundo='loma'):
    sc = reset(); cargar_textura()
    data = json.load(open(os.path.join(ROOT, 'assets', 'tracks', mundo + '.json')))
    PTS = [Vector((p[0], p[2], p[1])) for p in data['pts']]; N = len(PTS)
    for o in imp('assets', 'models', 'raw', 'mundo_' + mundo + '.glb'):
        if o.name.startswith('ala_'): o.hide_render = True
    nuevos = imp('assets', 'models', 'kits', data['kit'] + '.glb')
    kit = {o.name.split('.')[0]: o for o in nuevos if o.type == 'MESH'}
    for o in nuevos: o.hide_render = True
    for nom, lista in data['props'].items():
        src = kit.get(nom)
        if not src: continue
        for x, alt, y, giro, esc in lista:
            c = src.copy(); c.parent = None; c.matrix_world = src.matrix_world.copy()
            sc.collection.objects.link(c); c.hide_render = False
            c.location = (x, y, alt); c.rotation_mode = 'XYZ'
            c.rotation_euler = (src.matrix_world.to_euler().x, 0, -giro); c.scale = (esc,) * 3
    for m in list(bpy.data.materials):  # el mundo va como en el juego: color sin luz
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b or not out or not b.inputs['Base Color'].is_linked: continue
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(b.inputs['Base Color'].links[0].from_socket, e.inputs['Color'])
        nt.links.new(e.outputs['Emission'], out.inputs['Surface'])

    def orientar(i, lado, alto=0):
        a, b = PTS[(i - 1) % N], PTS[(i + 1) % N]; t = (b - a); t.z = 0; t.normalize()
        r = Vector((t.y, -t.x, 0))
        return PTS[i % N] + r * lado + Vector((0, 0, alto)), math.atan2(t.y, t.x)

    I = 26
    # (atras en la pista, lado, giro); lado negativo = derecha de la imagen
    puesto = {'chilesaurus': (0, -1.6, 10), 'gonkoken': (-2, -4.4, -4), 'arackar': (-3, 1.0, -6),
              'stegouros': (-5, -3.6, 6), 'atacamatitan': (-6, -.4, 2)}
    for dino, color, letra in PILOTOS:
        di, lado, giro = puesto[dino]
        pos, yaw = orientar(I + di, lado, .55)
        root = bpy.data.objects.new('kart_' + dino, None); sc.collection.objects.link(root)
        root.location = pos; root.rotation_euler = (0, 0, yaw + math.radians(giro))
        hacer_kart(dino, color, letra, root); piloto(dino, root)
    mundo_fondo(sc, .9, (.3, .58, 1))
    _, yaw = orientar(I, 0)
    sol(sc, 3.2, (math.radians(48), 0, yaw + math.radians(55)))
    cam, _ = orientar(I + 4, .8, 2.3); tg, _ = orientar(I - 2, 1.15, 1.7)
    cam_look(sc, cam, tg, 40); sc.camera.data.clip_end = 8000
    sc.render.image_settings.file_format = 'WEBP'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.quality = 86
    render(sc, os.path.join(outdir('assets', 'ui'), 'portada.webp'), 1920, 1080, 48, False)
    sc.render.image_settings.file_format = 'PNG'
    render(sc, os.path.join(outdir('assets', 'models', 'preview'), 'ui_menu.png'), 640, 360, 16, False)

for p in PILOTOS: retrato(*p)
portada()
