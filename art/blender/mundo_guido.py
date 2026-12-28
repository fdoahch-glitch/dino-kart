"""Pista de Cerro Guido (Magallanes): lengas rojas de otono, torres de roca y vuelo desde la montana."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _pista import construir, suelo

CFG = dict(
    id='guido', fosil='stego', kit='guido', semilla=64, largo=2500, suelo=0.0, hondo=22,
    puntos=[(0, 0, 4), (-180, 0, 5), (-300, 70, 12), (-290, 200, 22), (-160, 230, 30), (-110, 340, 38),
            (-180, 450, 46), (-90, 550, 52), (60, 540, 54), (160, 450, 52), (170, 320, 24), (270, 250, 16),
            (400, 300, 22), (500, 220, 18), (470, 90, 10), (330, 80, 14), (240, -20, 8), (130, -10, 5)],
    vuelos=[(.52, 130, 12)],
    saltos=[.08, .21, .73, .87], tunel=.29,
    lagunas=[(.68, -55, 40, 28)],
    orillas=[('lenga_roja', 24, 17, 38, .9, 1.3, 6), ('lenga_naranja', 27, 17, 40, .9, 1.3, 6), ('lenga_amarilla', 31, 17, 40, .9, 1.2, 6),
             ('lenga_seca', 80, 16, 30, 1.0, 1.3, 4), ('calafate', 14, 13, 24, .9, 1.5, 2), ('coiron', 9, 13, 24, .9, 1.6, 1.4),
             ('roca_bloque', 40, 14, 34, .8, 1.6, 3), ('roca_bolas', 47, 14, 30, .8, 1.5, 3), ('roca_lajas', 55, 14, 30, .8, 1.5, 3),
             ('stegouros', 420, 30, 42, 1.2, 1.5, 14)],
    lejos=[('torres', 3, 200, 1.2, 1.6), ('cerro_guido', 4, 130, 1.2, 1.6), ('loma_1', 6, 70, .9, 1.3)],
    colores=dict(horizonte=(0.62, 0.5, 0.3), monte=(0.4, 0.36, 0.52), pista=(0.82, 0.7, 0.66), suelo1=(0.9, 0.66, 0.2), suelo2=(0.68, 0.52, 0.16), arcen=(0.54, 0.42, 0.38),
                 bordillo=(.55, .14, .70), piedra=(.56, .50, .50), madera=(.50, .28, .16),
                 estratos=[(.66, .52, .46), (.50, .40, .40), (.76, .62, .50), (.44, .36, .38), (.70, .50, .40)]),
    nieve=True, tex_suelo=suelo)

CFG['detalle'] = True   # camino, pianos, pasto, bosque, nidos y banderines, como Hornitos

# horizonte y bosque propios de este mundo
CFG.update(monte_forma='torres', arbol='lenga')

if __name__ == '__main__':
    construir(CFG)
