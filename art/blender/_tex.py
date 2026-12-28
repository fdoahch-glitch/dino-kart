"""Texturas procedurales (solo numpy) para los mundos. Todas son 'tileables'. Devuelven float32 HxWx3 en 0..1.
No se ejecuta solo (empieza con _). Se importa desde art/blender/mundo_*.py."""
import numpy as np

def pn(W, nx, ny, rs):
    """ruido de valor periodico (nx celdas en u, ny en v)"""
    g = rs.rand(ny, nx)
    xs = np.arange(W)*nx/W; ys = np.arange(W)*ny/W
    xi = xs.astype(int); yi = ys.astype(int); fx = xs - xi; fy = ys - yi
    fx = fx*fx*(3 - 2*fx); fy = fy*fy*(3 - 2*fy)
    x0, x1, y0, y1 = xi % nx, (xi + 1) % nx, yi % ny, (yi + 1) % ny
    a = g[:, x0]*(1 - fx)[None] + g[:, x1]*fx[None]
    return a[y0]*(1 - fy)[:, None] + a[y1]*fy[:, None]

def fbm(W, rs, base=4, octv=4, ax=1, ay=1):
    s = 0; tot = 0; a = 1
    for k in range(octv):
        s = s + a*pn(W, base*ax*2**k, base*ay*2**k, rs); tot += a; a *= .5
    return s/tot

def mix(c0, c1, t): return np.asarray(c0)[None, None]*(1 - t)[..., None] + np.asarray(c1)[None, None]*t[..., None]

def disk(img, cx, cy, r, col, a=1.0):
    W = img.shape[0]
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx*dx + dy*dy <= r*r:
                p = img[(cy + dy) % W, (cx + dx) % W]; p[:] = p*(1 - a) + np.asarray(col)*a

def ellipse(img, cx, cy, rx, ry, col, a=1.0):
    W = img.shape[0]
    ys, xs = np.mgrid[-ry:ry + 1, -rx:rx + 1]; m = (xs/max(rx, .5))**2 + (ys/max(ry, .5))**2 <= 1
    yy = (cy + ys[m]) % W; xx = (cx + xs[m]) % W
    img[yy, xx] = img[yy, xx]*(1 - a) + np.asarray(col)*a

def grass(W=512, seed=1):
    rs = np.random.RandomState(seed)
    t = fbm(W, rs, 3, 4)
    img = mix((.36, .78, .15), (.62, .94, .27), np.clip((t - .25)*2.2, 0, 1)).astype(np.float32)
    img *= (.93 + .14*pn(W, 24, 24, rs))[..., None]
    n = 5000; xs = rs.randint(W, size=n); ys = rs.randint(W, size=n); ln = rs.randint(4, 10, size=n); dl = np.where(rs.rand(n) < .5, .10, -.09)
    for k in range(10):
        m = ln > k; img[(ys[m] + k) % W, xs[m]] += (dl[m]*(1 - k/12.))[:, None]
    for _ in range(60):
        cx, cy = rs.randint(W), rs.randint(W); col = [(1, .86, .2), (1, .55, .72), (1, 1, 1), (.75, .6, 1)][rs.randint(4)]
        disk(img, cx, cy, 2, col); disk(img, cx, cy, 1, (1, .8, .1) if col[0] == 1 and col[1] == 1 else (1, .95, .5))
    return np.clip(img, 0, 1)

def dirt_road(W=512, seed=2):
    """Calzada Toqui: tierra ocre uniforme, tileable y sin bandas de color.
    Se conserva grano fino de baja amplitud; no se hornean surcos ni huellas
    contrastadas que puedan parecer cambios de material al recorrerla."""
    rs = np.random.RandomState(seed)
    t = fbm(W, rs, 5, 3)
    # Una sola familia cromática: la variación máxima queda limitada al ~8%, tonos de una sola familia.
    grain = (.95 + .10*pn(W, 36, 36, rs)) * (.96 + .08*(t - .5))
    base = np.array([.98, .88, .66], dtype=np.float32)
    img = base[None, None, :] * grain[..., None]
    # Grano mineral pequeño, cercano al color base y sin manchas grandes.
    for _ in range(420):
        cx, cy = rs.randint(W), rs.randint(W); r = rs.randint(1, 3)
        delta = .05 if rs.rand() < .5 else -.06
        col = np.clip(base + delta, 0, 1)
        ellipse(img, cx, cy, r, max(1, r-1), col, .28)
    return np.clip(img, 0, 1).astype(np.float32)

def relieve(img, k=1.4):
    """relieve pintado en la textura (como un normal map, pero sin costo en la GPU): luz por arriba a la izquierda"""
    l = img.mean(2)
    s = (np.roll(l, 2, 1) - np.roll(l, -2, 1))*.6 + (np.roll(l, 2, 0) - np.roll(l, -2, 0))*.8
    return np.clip(img*np.clip(1 + k*s, .72, 1.25)[..., None], 0, 1).astype(np.float32)

def camino(W=512, seed=8, piedras=380, grano=1.0):
    """Calzada con detalle: la textura cubre justo el ancho de la pista (u=0 es el eje).
    Tierra clara con manchas suaves, dos huellas de ruedas con dibujo y piedritas con volumen."""
    rs = np.random.RandomState(seed)
    base = np.array([.98, .88, .66], np.float32)
    x = np.arange(W)/float(W); dx = np.minimum(x, 1 - x)          # distancia al eje, en anchos de pista
    huella = np.exp(-((dx - .17)/.045)**2)                          # a unos 2,8 m del eje
    t = fbm(W, rs, 4, 4)
    img = base[None, None, :]*(1 - .10*grano + .20*grano*t)[..., None]*(1 - .05*grano + .10*grano*pn(W, 64, 64, rs))[..., None]
    img = img*(1 - .12*huella[None, :, None]*(.7 + .6*pn(W, 6, 6, rs))[..., None])
    for y0 in range(0, W, 22):                                      # dibujo del neumatico
        for cx in (.17, .83):
            for k in (-1, 1):
                ellipse(img, int(cx*W) + k*7, y0 + (k > 0)*9, 8, 3, (.70, .55, .36), .22)
    for _ in range(piedras):                                            # piedritas: sombra, cuerpo y brillo
        cx, cy = rs.randint(W), rs.randint(W); r = 2 + int(rs.rand()**3*5)
        tono = np.array([(.92, .80, .58), (.98, .93, .80), (.86, .72, .52)][rs.randint(3)])
        ellipse(img, cx + 1, cy + 2, r + 1, r, (.68, .52, .34), .45)
        ellipse(img, cx, cy, r, max(1, r - 1), tono, .95)
        ellipse(img, cx - 1, cy - 1, max(1, r//2), max(1, r//3), np.minimum(tono*1.15, 1), .8)
    return np.clip(img, 0, 1).astype(np.float32)

def verge_dirt(W=512, seed=3):
    rs = np.random.RandomState(seed)
    t = fbm(W, rs, 4, 4)
    img = mix((.88, .76, .56), (.97, .90, .70), np.clip((t - .3)*2.2, 0, 1)).astype(np.float32)
    img *= (.92 + .16*pn(W, 40, 40, rs))[..., None]
    for _ in range(700):
        cx, cy = rs.randint(W), rs.randint(W); r = rs.randint(1, 4)
        ellipse(img, cx, cy, r + 1, r, (.74, .60, .42) if rs.rand() < .6 else (.96, .88, .70), .5)
    for _ in range(40): disk(img, rs.randint(W), rs.randint(W), 2, (.4, .72, .25), .7)    # matitas
    return np.clip(img, 0, 1)

def strata(W=512, seed=4, pal=None, bands=6, crack=True):
    """roca en capas: v = altura (capas horizontales)"""
    rs = np.random.RandomState(seed)
    pal = pal or [(.88, .56, .34), (.80, .46, .30), (.93, .66, .42), (.84, .50, .33), (.95, .74, .48), (.76, .42, .30)]
    pal = np.asarray(pal, float)
    v = (np.arange(W)/W)[:, None].repeat(W, 1); u = (np.arange(W)/W)[None, :].repeat(W, 0)
    warp = fbm(W, rs, 3, 3)*.55 + .25*pn(W, 12, 2, rs)
    tt = v*bands + warp*1.6; bid = np.floor(tt).astype(int) % bands; fr = tt - np.floor(tt)
    perm = rs.permutation(len(pal)); col = pal[perm[bid % len(pal)]]
    img = col*(.86 + .22*fr[..., None]); img *= (.92 + .16*pn(W, 48, 48, rs))[..., None]
    line = np.exp(-(fr/.05)**2) + np.exp(-((1 - fr)/.05)**2)
    img *= (1 - .30*np.clip(line, 0, 1))[..., None]
    if crack:
        c = pn(W, 16, 3, rs); cr = np.exp(-((c - .5)/.018)**2); cr *= (pn(W, 8, 6, rs) > .45)
        img *= (1 - .55*cr)[..., None]
    for _ in range(300): disk(img, rs.randint(W), rs.randint(W), rs.randint(1, 3), (0, 0, 0), .16)
    return np.clip(img, 0, 1).astype(np.float32)

def planks(W=512, seed=5):
    rs = np.random.RandomState(seed)
    img = np.zeros((W, W, 3), np.float32); n = 4; pw = W//n
    for k in range(n):
        base = np.array([.66, .42, .21])*(.86 + .3*rs.rand())
        g = pn(W, 3, 24, rs)[:, :pw]; u = np.arange(pw)[None, :]/pw
        sh = .86 + .26*pn(W, 24, 2, rs)[:, :pw] + .10*np.sin(2*np.pi*(u*5 + 2*g))
        img[:, k*pw:(k + 1)*pw] = base[None, None]*sh[..., None]
        img[:, k*pw:k*pw + 3] *= .45
    for _ in range(6): ellipse(img, rs.randint(W), rs.randint(W), 9, 14, (.36, .21, .10), .8)
    return np.clip(img, 0, 1)

def bark(W=256, seed=6):
    rs = np.random.RandomState(seed)
    g = fbm(W, rs, 4, 3, 2, 1)*.6 + .4*pn(W, 28, 2, rs)
    img = mix((.30, .18, .09), (.62, .42, .22), np.clip(g*1.4 - .1, 0, 1)).astype(np.float32)
    for k in range(5):                           # cicatrices en rombo del tronco de cicada
        y = int((k + .5)*W/5); img[y - 2:y + 2] *= .6
    return np.clip(img, 0, 1)

def leaf(W=256, seed=7, a=(.12, .58, .18), b=(.40, .82, .24)):
    rs = np.random.RandomState(seed)
    u = (np.arange(W)/W)[None, :].repeat(W, 0)
    t = .55*fbm(W, rs, 3, 3) + .45*(.5 + .5*np.sin(2*np.pi*u*6 + 2*pn(W, 4, 4, rs)))
    img = mix(a, b, np.clip(t, 0, 1)).astype(np.float32)
    return np.clip(img*(.94 + .12*pn(W, 32, 32, rs))[..., None], 0, 1)

def egg(W=256, seed=8):
    rs = np.random.RandomState(seed)
    img = mix((1, .97, .86), (1, 1, .94), fbm(W, rs, 3, 3)).astype(np.float32)
    cols = [(.22, .72, .32), (.2, .6, .9), (.98, .55, .18), (.7, .35, .85)]
    for _ in range(26): disk(img, rs.randint(W), rs.randint(W), rs.randint(7, 15), cols[rs.randint(4)], 1.0)
    for _ in range(60): disk(img, rs.randint(W), rs.randint(W), rs.randint(2, 5), cols[rs.randint(4)], 1.0)
    return np.clip(img, 0, 1)

def bone(W=256, seed=9):
    rs = np.random.RandomState(seed)
    img = mix((.93, .88, .74), (1, .97, .88), fbm(W, rs, 3, 3)).astype(np.float32)
    img *= (.93 + .1*pn(W, 3, 40, rs))[..., None]
    for _ in range(40): ellipse(img, rs.randint(W), rs.randint(W), 1, rs.randint(4, 14), (.55, .45, .32), .5)
    return np.clip(img, 0, 1)

def blocks(W=512, seed=10):
    rs = np.random.RandomState(seed)
    img = np.zeros((W, W, 3), np.float32); rows = 4; h = W//rows
    for r in range(rows):
        nb = 2; bw = W//nb; off = (r % 2)*bw//2
        for k in range(nb):
            col = np.array([.80, .74, .64])*(.88 + .22*rs.rand())
            x0 = (k*bw + off) % W
            for xx in range(bw): img[r*h:(r + 1)*h, (x0 + xx) % W] = col
        for xx in range(-3, 3): img[r*h:(r + 1)*h, (off + xx) % W] *= .5
        img[r*h:r*h + 4] *= .5
    img *= (.9 + .2*fbm(W, rs, 8, 3))[..., None]
    return np.clip(img, 0, 1)

def soft(W=256, seed=11, a=(.7, .5, .8), b=(.8, .65, .9), bands=0):
    rs = np.random.RandomState(seed)
    t = fbm(W, rs, 3, 4); img = mix(a, b, np.clip(t*1.6 - .2, 0, 1)).astype(np.float32)
    if bands:
        v = (np.arange(W)/W)[:, None].repeat(W, 1); img *= (.93 + .07*np.sin(2*np.pi*(v*bands + t)))[..., None]
    return np.clip(img, 0, 1)

def lava(W=256, seed=12):
    rs = np.random.RandomState(seed)
    t = fbm(W, rs, 4, 4); return np.clip(mix((.95, .32, .06), (1, .85, .25), np.clip(t*1.8 - .3, 0, 1)), 0, 1).astype(np.float32)

if __name__ == '__main__':     # contacto: python3 _tex.py out.png
    import sys
    from PIL import Image
    T = [grass(), dirt_road(), verge_dirt(), strata(), planks(), bark(), leaf(), leaf(seed=13, a=(.45, .78, .2), b=(.8, .95, .35)), egg(), bone(), blocks(), strata(pal=[(.36, .24, .34), (.30, .2, .3), (.44, .3, .4)], seed=14), soft(), soft(a=(.4, .66, .36), b=(.55, .8, .45)), lava()]
    S = 256; sheet = Image.new('RGB', (S*5, S*3))
    for i, t in enumerate(T): sheet.paste(Image.fromarray((t*255).astype(np.uint8)).resize((S, S)), ((i % 5)*S, (i//5)*S))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else '/tmp/tex_sheet.png')

def grass2(W=512, seed=1):
    """pasto de dibujo animado: verde vivo y parejo, franjas de corte muy suaves, matitas claras y florecitas"""
    rs = np.random.RandomState(seed)
    t = fbm(W, rs, 2, 2); m = np.clip((t - .5)*2.2 + .5, 0, 1)
    img = mix((.30, .72, .13), (.46, .88, .20), m).astype(np.float32)
    gu = (np.arange(W)//(W//2))[None, :]; gv = (np.arange(W)//(W//2))[:, None]; img *= (1 + .0*(((gu + gv) % 2)*2 - 1))[..., None]
    for _ in range(520):
        cx, cy = rs.randint(W), rs.randint(W)
        for a in (-.55, 0, .55):
            for k in range(7):
                x = int(cx + np.sin(a)*k*1.5) % W; y = int(cy - k*1.7) % W
                img[y, x] = (.26, .66, .10) if k < 5 else (.62, .92, .30)
                img[y, (x + 1) % W] = img[y, x]
    for _ in range(45):
        cx, cy = rs.randint(W), rs.randint(W); col = [(1, .95, .4), (1, 1, 1), (1, .6, .75)][rs.randint(3)]
        disk(img, cx, cy, 3, col); disk(img, cx, cy, 1, (1, .75, .1))
    return np.clip(img, 0, 1)

def roca(kind, W=256, seed=31):
    """grano casi blanco para las rocas de cada mundo (el color va en los vertices)"""
    rs = np.random.RandomState(seed)
    g = .90 + .16*fbm(W, rs, 4, 5)
    img = np.repeat(g[..., None], 3, 2).astype(np.float32)
    grieta = np.clip(1 - np.abs(fbm(W, rs, 3, 4) - .5)*22, 0, 1)
    img *= (1 - {'hornitos': .12, 'tolar': .10, 'toqui': .28, 'loma': .12, 'guido': .22}[kind]*grieta)[..., None]
    if kind in ('tolar', 'guido'):   # vetas horizontales
        v = np.sin((np.arange(W)/W*(7 if kind == 'tolar' else 5))*2*np.pi)[:, None] + (fbm(W, rs, 3, 3) - .5)*3
        img *= (1 - .16*np.clip(v*2, 0, 1))[..., None]
    mota = {'hornitos': ((1.15, 1.15, 1.12), 220), 'loma': ((1.5, .95, .35), 90), 'guido': ((1.2, 1.2, 1.3), 120),
            'toqui': ((.8, 1.15, .6), 140), 'tolar': ((1.12, 1.05, .95), 100)}[kind]
    for _ in range(mota[1]):
        cx, cy = rs.randint(W), rs.randint(W); r = rs.randint(1, 4)
        ellipse(img, cx, cy, r, r, np.clip(np.array(mota[0])*.95, 0, 1.0), .7)
    return np.clip(img, 0, 1)
