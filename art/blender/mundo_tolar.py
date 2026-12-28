"""Pista de la Quebrada del Tolar (Atacama): arena, dunas, cactus y dos quebradas que se cruzan volando."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _pista import construir, suelo

CFG = dict(
    id='tolar', fosil='titan', kit='tolar', semilla=23, largo=2500, suelo=0.0, hondo=20,
    puntos=[(0, 0, 4), (170, -10, 4), (300, -60, 6), (420, 10, 10), (400, 140, 18), (280, 190, 26),
            (300, 300, 34), (410, 390, 40), (360, 500, 42), (220, 520, 40), (110, 430, 26), (0, 470, 20),
            (-60, 590, 30), (-200, 600, 38), (-290, 500, 36), (-270, 370, 24), (-170, 280, 14), (-230, 160, 8), (-200, 40, 5), (-100, 5, 4)],
    vuelos=[(.425, 100, 11), (.70, 90, 9)],
    saltos=[.09, .27, .84], tunel=.56,
    lagunas=[],
    orillas=[('matorral', 14, 13, 26, .9, 1.6, 2), ('mata_seca', 13, 13, 22, 1.0, 1.8, 1), ('flores_1', 40, 13, 18, 1.0, 1.6, 1),
             ('flores_2', 47, 13, 18, 1.0, 1.6, 1), ('roca_1', 24, 14, 34, .8, 1.7, 3), ('roca_2', 30, 14, 36, .8, 1.6, 3.5),
             ('roca_3', 39, 15, 34, .8, 1.5, 3.5), ('roca_laja', 55, 13, 28, .9, 1.4, 4.5)],
    lejos=[('cerro_1', 6, 100, .9, 1.3), ('cerro_2', 5, 180, 1.0, 1.4), ('cerro_3', 4, 250, 1.1, 1.5)],
    colores=dict(horizonte=(0.96, 0.66, 0.34), monte=(0.86, 0.36, 0.2), pista=(0.99, 0.82, 0.56), suelo1=(.97, .72, .38), suelo2=(1.0, .84, .50), arcen=(.90, .62, .32),
                 bordillo=(.10, .45, .90), piedra=(.78, .42, .22), madera=(.60, .34, .18),
                 estratos=[(.92, .48, .24), (.80, .34, .20), (.98, .66, .34), (.72, .28, .20), (.96, .56, .30)]),
    flores=.3, tex_suelo=suelo)

CFG['pinos'] = 0   # Atacama: sin pinos ni bosque
CFG['detalle'] = True   # camino, pianos, pasto, bosque, nidos y banderines, como Hornitos

# horizonte y bosque propios de este mundo
CFG.update(monte_forma='mesa', arbol='ninguno')

if __name__ == '__main__':
    construir(CFG)
