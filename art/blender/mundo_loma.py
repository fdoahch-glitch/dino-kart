"""Pista de Loma Koken (Magallanes): costa, araucarias, helechos y un gran vuelo sobre el agua."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _pista import construir, suelo

CFG = dict(
    id='loma', fosil='gonk', kit='loma', semilla=37, largo=2500, suelo=-2.0, hondo=18,
    puntos=[(0, 0, 3), (0, 160, 4), (-70, 280, 10), (-10, 400, 18), (130, 420, 26), (210, 320, 30),
            (330, 290, 34), (440, 370, 40), (560, 330, 42), (590, 200, 40), (500, 110, 22), (540, -10, 16),
            (480, -130, 24), (350, -150, 32), (270, -60, 26), (190, -110, 14), (170, -220, 8), (50, -230, 5), (-20, -130, 3)],
    vuelos=[(.50, 120, 13)],
    saltos=[.07, .22, .68, .88], tunel=.34,
    lagunas=[(.02, -55, 40, 60), (.93, 60, 45, 30)],
    orillas=[('araucaria', 30, 17, 40, .9, 1.3, 7), ('arbol_1', 33, 17, 36, .8, 1.1, 7), ('arbol_2', 37, 17, 36, .8, 1.1, 7),
             ('helecho', 11, 13, 22, 1.0, 1.7, 2), ('arbusto', 17, 13, 26, .9, 1.5, 2), ('pasto', 9, 13, 24, .9, 1.5, 1.5),
             ('roca_1', 35, 14, 32, .8, 1.5, 3), ('roca_amonite', 90, 14, 24, 1.0, 1.4, 3), ('madero', 120, 14, 22, 1.0, 1.3, 4),
             ('gonkoken', 450, 32, 45, 1.1, 1.3, 14)],
    lejos=[('islote', 5, 130, 1.5, 2.6), ('arco', 2, 200, 1.6, 2.2), ('cabo', 3, 280, 1.0, 1.4)],
    colores=dict(horizonte=(0.08, 0.48, 0.8), monte=(0.24, 0.44, 0.62), pista=(0.86, 0.8, 0.72), suelo1=(0.22, 0.6, 0.46), suelo2=(0.52, 0.74, 0.44), arcen=(.72, .56, .34),
                 bordillo=(.96, .55, .05), piedra=(.52, .58, .66), madera=(.55, .32, .18),
                 estratos=[(.62, .66, .72), (.48, .52, .60), (.72, .74, .78), (.42, .46, .54), (.66, .62, .60)]),
    nieve=True, tex_suelo=suelo)

CFG['detalle'] = True   # camino, pianos, pasto, bosque, nidos y banderines, como Hornitos

# horizonte y bosque propios de este mundo
CFG.update(monte_forma='costa', arbol='viento')

if __name__ == '__main__':
    construir(CFG)
