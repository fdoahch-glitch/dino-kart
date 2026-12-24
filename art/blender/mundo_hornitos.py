"""Pista del Humedal de Hornitos: caliche claro, lagunas, cerro-tunel y vuelo en pterodactilo."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import _tex as TX
from _pista import construir

def suelo():
    """pasto suave: manchas pequenas y briznas, sin franjas que se repitan (el color lo pone el vertice)"""
    rs = np.random.RandomState(3)
    t = .80 + .28*TX.fbm(512, rs, 9, 3)
    img = np.repeat(t[..., None], 3, 2)
    for _ in range(2600):
        cx, cy = rs.randint(512), rs.randint(512)
        TX.ellipse(img, cx, cy, 2, 5, (1.05, 1.08, .9) if rs.rand() < .55 else (.68, .76, .62), .55)
    return np.clip(img*.92, 0, 1)

CFG = dict(
    id='hornitos', kit='hornitos', semilla=51, largo=2650, suelo=0.0, hondo=16,
    # (x, y, altura): salida junto a la laguna, subida al cerro, vuelo y vuelta por el humedal
    puntos=[(0, 0, 3), (150, 0, 3), (290, 30, 4), (350, 130, 6), (290, 220, 9), (170, 215, 12), (90, 290, 16),
            (130, 390, 22), (270, 420, 28), (350, 520, 34), (270, 620, 40), (110, 620, 44), (-30, 590, 44),
            (-130, 500, 42), (-170, 380, 14), (-150, 270, 10), (-250, 200, 8), (-320, 80, 6), (-240, -30, 4), (-120, -20, 3)],
    vuelos=[(.63, 105, 10)],                # (posicion 0..1, metros, altura del arco)
    saltos=[.11, .30, .80, .91], tunel=.20,
    lagunas=[(.02, 48, 30, 20), (.86, -55, 45, 32), (.40, 52, 26, 20)],
    orillas=[('arbol_1', 24, 17, 34, .8, 1.1, 8), ('arbol_2', 27, 17, 40, .7, 1.0, 8), ('arbusto', 11, 13, 24, .9, 1.6, 2.5),
             ('junco', 12, 13, 20, .9, 1.4, 1.5), ('roca_1', 33, 14, 30, .8, 1.5, 3), ('roca_2', 45, 14, 34, .8, 1.4, 3.5),
             ('roca_laja', 60, 13, 26, .8, 1.3, 3.5), ('pino_1', 30, 20, 45, .9, 1.4, 6), ('arackar', 420, 34, 45, 1, 1.2, 14)],
    lejos=[('pared_1', 6, 90, .9, 1.2), ('pared_3', 5, 160, 1.0, 1.3), ('volcan', 1, 260, 2.0, 2.0)],
    colores=dict(pista=(.92, .70, .40), suelo1=(.22, .66, .12), suelo2=(.48, .78, .14), arcen=(.82, .64, .36),
                 bordillo=(.92, .08, .06), piedra=(.72, .62, .52), madera=(.62, .39, .20),
                 estratos=[(.95, .82, .58), (.86, .66, .42), (.98, .90, .70), (.80, .58, .38), (.92, .74, .50)]),
    tex_suelo=suelo)

if __name__ == '__main__':
    construir(CFG)
