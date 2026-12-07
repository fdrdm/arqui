"""Geometría de la estructura de Casa Campito, en un solo lugar: la usan estructura.py (planos en CADCraft) y estructura_3d.py (Blender).
Metros. Origen: cruce del eje del muro oeste con el eje del frente; x hacia el este, y hacia el fondo (norte), z desde el terreno.
Criterio pedido por el usuario el 2026-12-08: columnas solo en esquinas, encuentros y medio de los lados largos; el encadenado reparte la carga del techo
con ayuda del muro, como en cualquier obra de mampostería encadenada. El encadenado es horizontal y va a la altura de la cabeza de puertas y ventanas: hace de dintel."""
E = 0.075                                            # medio muro
VF = [("y", 0, 0, 7.2), ("y", 0, 9.6, 12.6), ("y", 5.7, 0, 7.2), ("y", 5.7, 9.6, 12.6),           # ("y", y, x0, x1): viga paralela al frente
      ("x", 0, 0, 5.7), ("x", 7.2, 0, 5.7), ("x", 9.6, 0, 5.7), ("x", 12.6, 0, 5.7),                # ("x", x, y0, y1): viga hacia el fondo
      ("y", 1.8, 7.2, 9.6), ("y", 3.0, 7.2, 9.6), ("y", 2.4, 9.6, 12.6)]
VC = ("x", 3.6, 0, 5.7)                              # viga de fundación central del sector público (sin muro encima)
VOL = ("y", 1.8, 6.3, 7.2)                           # voladizo de la viga de la entrada: pared de la heladera
XF = (0, 1.8, 3.6, 5.4, 7.2, 9.6, 11.1, 12.6)        # pilotines del frente y del fondo
PIL = [(x, 0) for x in XF]+[(x, 5.7) for x in XF]+[(0, 1.8), (0, 3.0), (3.6, 3.0), (7.2, 1.8), (7.2, 3.0), (9.6, 3.0), (12.6, 2.4)]
# 16 columnas: esquinas y encuentros de muros, como en el plano original, más una al medio del frente y del fondo sobre la viga central.
# El 2026-12-08 propuse 24 para que el pórtico trabajara sin muros y el usuario lo rechazó ("¿cómo vas a poner tantas columnas?"): no volver a multiplicarlas.
COL = [(0, 0), (7.2, 0), (9.6, 0), (12.6, 0), (0, 5.7), (7.2, 5.7), (9.6, 5.7), (12.6, 5.7),         # esquinas
       (3.525, 0), (3.675, 5.7),                                                                     # medio del frente y del fondo (en el paño lleno junto al eje 3,60)
       (0, 1.8), (7.2, 1.8), (7.2, 3.0), (9.6, 1.8), (9.6, 3.0), (12.6, 2.4)]                        # encuentros de muros y apoyos del IPN
COL_IPN = [(0, 1.8), (7.2, 1.8)]                     # siguen hasta el asiento del IPN
VANOS = [("y", 0, 1.2, 1.8), ("y", 0, 2.4, 3.0), ("y", 0, 3.6, 4.2), ("y", 0, 4.8, 5.4), ("y", 5.7, 0.6, 1.8), ("y", 5.7, 2.4, 3.6), ("y", 5.7, 4.2, 6.6),
         ("y", 1.8, 7.275, 9.525), ("y", 3.0, 7.275, 9.525), ("x", 0, 1.8, 3.0), ("x", 7.2, 1.875, 2.925), ("x", 7.2, 3.75, 4.95),
         ("x", 9.6, 1.875, 2.925), ("x", 9.6, 3.15, 3.75), ("x", 9.6, 4.95, 5.55), ("x", 12.6, 0.3, 2.1), ("x", 12.6, 3.45, 5.25)]
TAB = [(6.3, 1.725, 7.125, 1.875), (6.3, 0.375, 7.125, 0.525), (10.425, 1.725, 10.575, 2.325), (11.325, 1.425, 11.475, 2.325)]   # tabiques
PROF = 1.50                                          # profundidad supuesta de los pilotines
Z_VF = (0.00, 0.30)                                  # viga de fundación: apoyada a nivel de terreno
NPT = 0.50                                           # piso interior
Z_ENC = (2.55, 2.75)                                 # encadenado: su fondo es la cabeza de puertas y ventanas (2,05 sobre el piso)
Z_IPN = (2.985, 3.205)                               # IPN 220 bajo los tirantes en y = 1,80
Z_TIR = 3.10                                         # bajo tirante sobre el muro del frente; sube 5,6 % hacia el fondo
IPN = (1.8, -0.075, 7.275)                           # y, x0, x1
