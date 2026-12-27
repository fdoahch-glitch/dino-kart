"""Pista del Valle del Toqui (Aysen): araucarias, helechos, cicadas y un volcan; vuelo sobre el rio."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _pista import construir, suelo

CFG = dict(
    id='toqui', fosil='chile', kit='toqui', semilla=82, largo=2500, suelo=0.0, hondo=20,
    puntos=[(0, 0, 5), (150, 40, 8), (220, 160, 16), (170, 270, 24), (260, 360, 32), (400, 340, 38),
            (470, 440, 44), (420, 560, 46), (290, 590, 44), (150, 540, 40), (40, 600, 38), (-100, 570, 34),
            (-120, 450, 22), (-30, 370, 16), (-90, 270, 20), (-220, 280, 26), (-300, 180, 20), (-250, 60, 10), (-130, -10, 6)],
    vuelos=[(.47, 120, 12)],
    saltos=[.09, .24, .70, .86], tunel=.33,
    lagunas=[(.04, -55, 45, 30), (.66, 58, 36, 26)],
    orillas=[('araucaria', 40, 18, 42, .9, 1.3, 7), ('araucaria_2', 34, 18, 40, .9, 1.3, 7), ('arau_joven', 26, 17, 36, .9, 1.4, 5),
             ('helecho_arb', 15, 15, 30, 1.0, 1.5, 4), ('cicada', 18, 14, 28, .9, 1.4, 3), ('arbusto', 9, 13, 24, 1.0, 1.8, 2),
             ('roca_1', 33, 14, 32, .9, 1.8, 3), ('roca_2', 41, 14, 34, .8, 1.6, 3), ('obst_tocon', 75, 14, 22, 1.0, 1.4, 3),
             ('hueso_chico', 110, 14, 20, 1.4, 2.0, 3)],
    lejos=[('volcan', 1, 260, 1.0, 1.1), ('cordon_1', 4, 230, 1.0, 1.4), ('cordon_2', 4, 210, 1.0, 1.4)],
    colores=dict(horizonte=(0.12, 0.46, 0.26), monte=(0.1, 0.52, 0.34), pista=(0.78, 0.56, 0.38), suelo1=(0.06, 0.5, 0.2), suelo2=(0.3, 0.7, 0.12), arcen=(0.52, 0.36, 0.2),
                 bordillo=(.05, .55, .50), piedra=(.58, .54, .46), madera=(.52, .32, .18),
                 estratos=[(.66, .50, .32), (.50, .38, .26), (.74, .60, .40), (.42, .34, .26), (.70, .48, .30)]),
    tex_suelo=suelo)
CFG['pinos'] = 1.0

CFG['detalle'] = True   # camino, pianos, pasto, bosque, nidos y banderines, como Hornitos

# horizonte y bosque propios de este mundo
CFG.update(monte_forma='karst', arbol='araucaria')

if __name__ == '__main__':
    construir(CFG)
