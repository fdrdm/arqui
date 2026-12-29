"""Geometría de la estructura de Casa Campito, en un solo lugar: la usan estructura.py (planos en CADCraft) y estructura_3d.py (Blender).
Metros. Origen: cruce del eje del muro oeste con el eje del frente; x hacia el este, y hacia el fondo (norte), z desde el terreno.
Criterio pedido por el usuario el 2026-12-08: columnas solo en esquinas, encuentros y medio de los lados largos; el encadenado reparte la carga del techo
con ayuda del muro, como en cualquier obra de mampostería encadenada. El encadenado es horizontal y va a la altura de la cabeza de puertas y ventanas: hace de dintel."""
E = 0.075                                            # medio muro
VF = [("y", 0, 0, 7.2), ("y", 0, 7.2, 9.6), ("y", 0, 9.6, 12.6), ("y", 5.7, 0, 7.2), ("y", 5.7, 7.2, 9.6), ("y", 5.7, 9.6, 12.6),   # ("y", y, x0, x1): viga paralela al frente
      ("x", 0, 0, 5.7), ("x", 7.2, 0, 5.7), ("x", 9.6, 0, 5.7), ("x", 12.6, 0, 5.7),                # ("x", x, y0, y1): viga hacia el fondo
      ("y", 1.8, 7.2, 9.6), ("y", 3.0, 7.2, 9.6),
      ("y", 2.4, 9.6, 12.6)]                         # entre baño y dormitorio, cruzando el pasillo hasta la viga x = 9,60 (marca del usuario del 2026-12-13)
# Pedido del usuario (2026-12-13, marcas en su capa): las vigas del frente y del fondo siguen de corrido por la entrada y el patio (x de 7,20 a 9,60),
# así el perímetro queda cerrado. Esos dos tramos no tienen pared encima (son decks): solo su peso.
VF_SIN_MURO = [("y", 0, 7.2, 9.6), ("y", 5.7, 7.2, 9.6)]
VC = ("x", 3.6, 0, 5.7)                              # viga de fundación central del sector público (sin muro encima)
# Tabiques interiores (heladera, fondo del pasillo, ducha) y umbrales de las puertas del baño y del dormitorio: ladrillo hueco del 8 sobre el contrapiso,
# sin viga (decisión del usuario del 2026-12-13; reemplaza el criterio del 2026-12-08 de poner todo sobre viga). El tabique del despensero se sacó.
# Ya no hay vigas cortas ni voladizos, y por lo tanto tampoco tramos a torsión.
VCORTAS = []
XF = (0, 1.8, 3.6, 5.4, 7.2, 9.6, 11.1, 12.6)        # pilotines del frente y del fondo
YP = (1.8, 3.75)                                     # filas intermedias de pilotines, las mismas en los cuatro muros norte-sur (tramos de 1,80 y 1,95)
# Pedido del usuario (2026-12-08): pilotines parejos, alineados en filas, y nunca a menos de 1,50 m uno de otro.
# (11,10; 2,40): agregado el 2026-12-07 por el análisis estructural (la viga entre baño y dormitorio recorría 3 m sin apoyo); queda a 1,62 m del más cercano.
PIL = [(x, 0) for x in XF]+[(x, 5.7) for x in XF]+[(x, y) for x in (0, 7.2, 9.6, 12.6) for y in YP]+[(3.6, 2.85), (11.1, 2.4)]
# 16 columnas: esquinas y encuentros de muros, como en el plano original, más una al medio del frente y del fondo sobre la viga central.
# El 2026-12-08 propuse 24 para que el pórtico trabajara sin muros y el usuario lo rechazó ("¿cómo vas a poner tantas columnas?"): no volver a multiplicarlas.
COL = [(0, 0), (7.2, 0), (9.6, 0), (12.6, 0), (0, 5.7), (7.2, 5.7), (9.6, 5.7), (12.6, 5.7),         # esquinas
       (3.525, 0), (3.675, 5.7),                                                                     # medio del frente y del fondo (en el paño lleno junto al eje 3,60)
       (0, 1.8), (7.2, 1.8), (7.2, 3.0), (9.6, 1.8), (9.6, 3.0), (12.6, 2.4)]                        # encuentros de muros y apoyos del IPN
COL_IPN = [(0, 1.8), (7.2, 1.8)]                     # siguen hasta el asiento del IPN
VANOS = [("y", 0, 1.2, 3.0), ("y", 0, 3.6, 5.4),      # cocina: dos ventanas horizontales (antes 4 rajas)
         ("y", 5.7, 0.6, 1.8), ("y", 5.7, 2.4, 3.6), ("y", 5.7, 4.2, 6.6),
         ("y", 1.8, 7.275, 9.525), ("y", 3.0, 7.275, 9.525), ("x", 0, 1.8, 3.0), ("x", 7.2, 1.875, 2.925), ("x", 7.2, 3.75, 4.95),
         ("x", 9.6, 1.875, 2.925), ("x", 9.6, 3.15, 3.75), ("x", 9.6, 4.95, 5.55), ("x", 12.6, 0.3, 2.1), ("x", 12.6, 3.45, 5.25),
         ("y", 1.8, 9.675, 10.425), ("y", 3.0, 9.675, 10.425)]      # puertas del baño y del dormitorio
TAB = [(6.225, 1.725, 7.125, 1.875), (6.225, 0.825, 6.375, 1.725),     # cubículo de heladera y calefón (2026-12-13)
       (10.425, 1.725, 10.575, 2.325), (11.325, 1.425, 11.475, 2.325)]   # tabiques
PROF = 3.50                                          # profundidad de los pilotines: 1,50 m dentro del suelo firme, que según el estudio de suelos vecino empieza a -2,00.
# Antes 1,50 (dentro de la arcilla expansiva) y después 3,00: la verificación geotécnica independiente del 2026-12-07 dio que con 1 m en el firme la punta + el fuste
# quedan justos si el firme es un Pampeano común (5,6 t contra 4,4 t) y que ese metro es poco para anclar el tirón de la arcilla; con 1,50 m son 7,2 t.
FIRME = 2.00                                         # profundidad a la que el estudio vecino encuentra el suelo firme (a verificar en cada pozo)
Z_VF = (0.00, 0.30)                                  # viga de fundación: apoyada a nivel de terreno
NPT = 0.50                                           # piso interior
Z_ENC = (2.55, 2.75)                                 # encadenado: su fondo es la cabeza de puertas y ventanas (2,05 sobre el piso)
Z_IPN = (2.985, 3.205)                               # IPN 220 bajo los tirantes en y = 1,80
Z_TIR = 3.10                                         # bajo tirante sobre el muro del frente; sube 5,6 % hacia el fondo
IPN = (1.8, -0.075, 7.275)                           # y, x0, x1

# ── Cambios del análisis estructural (estructura/analisis_estructural.md), aplicados el 2026-12-07 a pedido del usuario ──
# Encadenado superior: sigue los muros, no las vigas de fundación. Pasa sobre las puertas del baño y del dormitorio y sobre el fondo del pasillo; no cruza el pasillo en el aire.
ENC = [("y", 0, 0, 7.2), ("y", 0, 9.6, 12.6), ("y", 5.7, 0, 7.2), ("y", 5.7, 9.6, 12.6), ("x", 0, 0, 5.7), ("x", 7.2, 0, 5.7), ("x", 9.6, 0, 5.7), ("x", 12.6, 0, 5.7),
       ("y", 1.8, 7.2, 10.5), ("y", 3.0, 7.2, 10.5), ("y", 2.4, 10.5, 12.6), ("x", 10.5, 1.8, 3.0)]
ENC_ALTO = {("y", 5.7, 0, 7.2): 0.30}                # fondo del estar: 15 x 30 (crece hacia arriba); el resto, 15 x 20
# Vigas de madera que cierran la entrada y el patio en la línea del frente y en la del fondo: dos tirantes de 2x6" juntos, por debajo de los tirantes del techo,
# apoyados 25 cm en cada muro (APOYO_VM). Sin ellas los tirantes de ese tramo volaban 2,67 y 3,93 m. (Elegí madera por debajo; hormigón era la otra opción: decide el usuario.)
VIGAS_MADERA = [("y", 0, 7.2, 9.6), ("y", 5.7, 7.2, 9.6)]         # de eje a eje de los muros donde apoyan
APOYO_VM = 0.25                                      # cuánto entra cada punta en el muro, desde la cara del vano (CIRSOC 501-E pide 20 cm o más)
PEND = 0.056                                         # pendiente del techo: sube hacia el fondo
TIR_X = [round(0.6*k, 1) for k in range(1, 21) if k not in (12, 16)]      # tirantes de 2x6" cada 60 cm; sobre los muros no hay tirante
TIR_Y = (-0.869, 6.925)                              # puntas de los tirantes (aleros del frente y del fondo)
TIR_BORDE = (-0.6, 13.2)                             # tirantes de borde, fuera de los muros del este y del oeste: los sostienen los canes
TIR_COLAS = (0, 7.2, 9.6, 12.6)                      # sobre los muros norte-sur no hay tirante entero: solo colas en los aleros, de la pared (y = -0,025 y 5,725) al testero
CANES_X = ((-0.575, 0.065), (12.535, 13.175))        # canes de 2x6" en los aleros del oeste y del este: entran 14 cm en el muro, no pasan a la casa
CANES_Y = (0, 1.2, 2.4, 3.6, 4.8, 5.7)
TESTEROS = (-0.625, 13.225)                          # testeros de 2x6" (5 cm) que cierran las puntas de los tirantes al frente y al fondo: x0, x1
# Armaduras: (cantidad, diámetro en mm); estribos: (diámetro, separación en cm). Las usan los planos, el cómputo y el análisis.
ARM = {"pilotin": {"barras": (4, 8), "estribo": (6, 20), "espera": 0.40},      # 2026-12-13: el usuario fijó hierros del 8 (antes 4 Ø10)
       "viga_fund": {"abajo": (3, 10), "arriba": (2, 8), "estribo": (6, 20), "estribo_torsion": (6, 8), "piel_torsion": (2, 8)},      # 2026-12-13: lo que se usó en obra según el usuario: 3 Ø10 abajo, 2 Ø8 arriba, estribos Ø6 cada 20 cm aprox.
       "columna": {"barras": (4, 8), "estribo": (6, 12)},      # 2026-12-13: el usuario confirmó hierros del 8
       "encadenado": {"abajo": (2, 10), "abajo_frente_fondo": (3, 10), "arriba": (3, 8), "estribo": (6, 15), "estribo_apoyo": (6, 8)},
       "encadenado_30": {"abajo": (3, 10), "arriba": (3, 10), "estribo": (6, 12)}}
TORSION = []      # antes ("x", 7.2, 0, 1.8) y ("y", 2.4, 10.5, 12.6): tramos de viga de fundación que sostienen un tabique en voladizo: estribos cerrados cada 8 cm
ANCHO_TORSION = 0.25                                 # esos tramos van de 25 x 30 (centrados en el eje), con 2 Ø8 más a media altura: la revisión independiente del 2026-12-07
                                                     # mostró que en 15 x 30 la sección no resiste la torsión (bielas) aunque se agreguen estribos
REF_ENC = [(3.525, 0, 2.0, 10)]                       # refuerzo arriba del encadenado sobre la columna del medio del frente: (x, y, largo, diámetro)
