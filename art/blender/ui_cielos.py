"""Cielos pintados, uno por mundo: degradado con nubes suaves en una franja de 360 grados (de -6 a 60 de altura).
El juego la pone en la cupula del cielo (una sola llamada de dibujo, en vez de las nubes de bolitas)."""
import bpy, os
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 2048, 512
E0, E1 = -6.0, 60.0
# (horizonte, alto, sombra de nube, semilla): los mismos colores que sky/fog en index.html
MUNDOS = dict(
    hornitos=((.72, .91, 1.0), (.04, .42, .93), (.80, .84, 1.0), 5),
    tolar=((1.0, .86, .62), (.10, .45, .92), (1.0, .80, .70), 1),
    toqui=((.78, .95, .86), (.05, .44, .80), (.74, .90, .92), 4),
    loma=((.80, .93, 1.0), (.06, .34, .82), (.72, .82, .98), 2),
    guido=((1.0, .78, .66), (.30, .32, .78), (.96, .62, .76), 6))

elev = E0 + (E1 - E0)*(np.arange(H) + .5)/H          # fila 0 = abajo
ppx, ppy = W/360.0, H/(E1 - E0)                      # pixeles por grado
def suave(a, b, x):
    t = np.clip((x - a)/(b - a), 0, 1); return t*t*(3 - 2*t)

def pintar(img, rs, az, alt, ancho, sombra, fuerza):
    """una nube: varias bolas fundidas, base plana, luz arriba y sombra de color abajo"""
    bolas = []
    n = int(5 + rs.randint(4))
    for k in range(n):
        u = (k + .5)/n*2 - 1
        r = ancho*(.16 + .16*(1 - u*u) + .05*rs.rand())
        bolas.append((az + u*ancho*.5, alt + r*.45 + rs.uniform(-.2, .4), r))
    x0 = int((az - ancho)*ppx) - 4; x1 = int((az + ancho)*ppx) + 4
    y0 = max(0, int((alt - E0 - 1.5)*ppy)); y1 = min(H, int((alt - E0 + ancho*.8)*ppy) + 4)
    xs = np.arange(x0, x1)/ppx; X, Y = np.meshgrid(xs, elev[y0:y1])
    a = np.zeros_like(X); luz = np.zeros_like(X)
    for cx, cy, r in bolas:
        d = np.hypot(X - cx, Y - cy)/r
        ab = 1 - suave(.86, 1.04, d)
        li = np.clip(.62 + .55*((Y - cy)/r) - .18*((X - cx)/r), 0, 1)     # cada bola con su volumen
        luz = np.where(ab > a*.6, np.maximum(luz*(1 - ab), li*ab), luz); a = np.maximum(a, ab)
    a *= suave(alt - .9, alt + .5, Y)                                      # base plana
    col = np.array(sombra)[None, None]*(1 - luz[..., None]) + np.array((1.0, 1.0, 1.0))[None, None]*luz[..., None]
    cols = np.arange(x0, x1) % W
    m = (a*fuerza)[..., None]
    img[y0:y1, cols] = img[y0:y1, cols]*(1 - m) + col*m

for mundo, (hor, alto, sombra, semilla) in MUNDOS.items():
    rs = np.random.RandomState(semilla)
    t = suave(0, 1, np.clip(elev/44.0, 0, 1)**.72)[:, None]
    base = np.array(hor)[None]*(1 - t) + np.array(alto)[None]*t
    img = np.repeat(base[:, None, :], W, 1).astype(np.float32)
    for k in range(26):                 # franja de nubes lejanas, chicas y tenues
        pintar(img, rs, k*360/26 + rs.uniform(-5, 5), rs.uniform(1.5, 6), rs.uniform(5, 9), np.array(hor)*.5 + np.array(sombra)*.5, .75)
    for k in range(11):                 # nubes grandes
        pintar(img, rs, k*360/11 + rs.uniform(-10, 10), rs.uniform(9, 24), rs.uniform(9, 17), sombra, .97)
    im = bpy.data.images.new('cielo_' + mundo, W, H, alpha=False)
    px = np.ones((H, W, 4), np.float32); px[..., :3] = np.clip(img, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw = os.path.join(RAIZ, 'assets', 'ui', 'cielo_%s.webp' % mundo); im.file_format = 'WEBP'
    im.save(quality=88)
    print('cielo', mundo, os.path.getsize(im.filepath_raw))
