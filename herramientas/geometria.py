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
# Columnas (eran 16, ahora 18, ver abajo): esquinas y encuentros de muros, como en el plano original, más una al medio del frente y del fondo sobre la viga central.
# El 2026-12-08 propuse 24 para que el pórtico trabajara sin muros y el usuario lo rechazó ("¿cómo vas a poner tantas columnas?"): no volver a multiplicarlas.
COL = [(0, 0), (7.2, 0), (9.6, 0), (12.6, 0), (0, 5.7), (7.2, 5.7), (9.6, 5.7), (12.6, 5.7),         # esquinas
       (3.6, 0), (3.6, 5.7),                                                                         # medio del frente y del fondo, sobre el cruce con la viga central y su pilotín
       # (2026-12-28: estaban corridas 7,5 cm a 3,525 y 3,675 para no tocar V2 y P4; el usuario: "los hierros salen desde los pilotines", así que se corrieron los vanos)
       (0, 1.8), (7.2, 1.8), (9.6, 1.8),                                                             # encuentros de muros y apoyos del IPN
       (12.6, 1.8)]                                                                                  # como se hizo en obra (usuario, 2026-12-28, a verificar en obra):
# 2026-12-30: el usuario sacó de nuevo C6-C9, la fila de y = 3,75 ((0; 3,75), (7,20; 3,75), (9,60; 3,75), (12,60; 3,75)): sus pilotines quedan, sin columna.
# los hierros salen de los pilotines, así que hay columna en cada pilotín de muro. Antes C6 (7,20; 3,00), C7 (9,60; 3,00) y C8 (12,60; 2,40) estaban en los
# encuentros de muros, lejos de todo pilotín; en obra se corrieron a P10, P11 y P18 y se agregaron columnas en P9 y P12 (18 en total).
COL_IPN = [(0, 1.8), (7.2, 1.8)]                     # siguen hasta el asiento del IPN
# ABERTURAS: una por vano, en un solo lugar (2026-12-28). La usan el cálculo (VANOS), la planta (huecos de los muros) y el replanteo para los albañiles.
# (código, eje, coordenada, desde, hasta, antepecho sobre el piso terminado, qué es, carpintería)   eje "y": muro paralelo al frente en y = coordenada; "x": muro hacia el fondo
# Todas terminan arriba a 2,285 sobre el piso (+2,785): el fondo del encadenado hace de dintel. Las ventanas compradas suben con el dintel (antepecho = 2,285 - alto).
DINTEL = 2.285                                       # 2026-12-29: encadenado subido en toda la casa (antes 2,05): la puerta de entrada mide 2,20
ABERTURAS = [
    ("V1", "y", 0, 1.2, 3.0, 1.00, "cocina, frente", "ventana 2 hojas (a definir)"),
    ("V2", "y", 0, 3.675, 5.475, 1.00, "cocina, frente", "ventana 2 hojas (a definir)"),
    ("P1", "y", 1.8, 7.275, 9.525, 0.0, "entrada", "puerta 2 hojas 1,20 x 2,20 COMPRADA + 2 panos fijos de 0,525 x 2,20"),
    ("F1", "y", 3.0, 7.5, 9.3, 0.0, "hall al patio", "pano fijo vidriado (a fabricar)"),     # 1,80 entre mochetas de 22,5: no va contra las columnas (pedido del 2026-12-28)
    ("P2", "x", 7.2, 3.935, 5.515, 0.185, "estar al patio", "mampara vidrio repartido 3 hojas 1,58 x 2,10 A RECUPERAR, sobre 1 hilada de hueco (escalon)"),   # 2026-12-30: centrada entre las columnas de 3,75 y 5,70 (antes puerta de 1,05)
    ("P3", "y", 5.7, 0.6, 1.8, 0.0, "estar al deck norte", "puerta 2 hojas (a definir)"),
    ("P4", "y", 5.7, 2.325, 3.525, 0.0, "estar al deck norte", "puerta 2 hojas (a definir)"),
    ("F2", "y", 5.7, 4.2, 6.6, 0.90, "comedor, fondo", "pano fijo 4 vidrios (a definir)"),
    ("P5", "x", 0, 1.875, 3.075, 0.0, "estar al deck oeste", "puerta 2 hojas (a definir)"),   # corrida 7,5 cm: la columna de (0; 1,80) se metía en el vano (2026-12-28)
    ("V3", "x", 12.6, 0.15, 0.6, 1.285, "bano, costado este", "raja 1 hoja 0,45 x 1,00 COMPRADA"),   # 2026-12-31: volvieron al baño; el muro del dormitorio al patio queda ciego (mueble con tele)
    ("V4", "x", 12.6, 0.9, 1.35, 1.285, "bano, costado este", "raja 1 hoja 0,45 x 1,00 COMPRADA"),
    ("V5", "y", 5.7, 10.175, 12.025, 0.935, "dormitorio, fondo", "ventana 3 hojas 1,85 x 1,35 COMPRADA"),
    ("PI1", "y", 1.8, 9.675, 10.425, 0.0, "pasillo al bano", "puerta placa 1 hoja (a comprar)"),
    ("PI2", "y", 3.0, 9.675, 10.425, 0.0, "pasillo al dormitorio", "puerta placa 1 hoja (a comprar)"),
    ("--", "x", 7.2, 1.875, 2.925, 0.0, "estar-comedor al hall", "paso sin carpinteria"),   # el usuario (2026-12-29): se entra directo al living-comedor, sin puerta
    ("--", "x", 9.6, 1.875, 2.925, 0.0, "paso hall - pasillo", "sin carpinteria")]
ALTO_VANO = {}                               # vanos más bajos que el encadenado (alto sobre el piso). 2026-12-31: P2 subió a la línea de cabezas, con un escalón abajo
VANOS = [(e, c, a, b) for _, e, c, a, b, *_ in ABERTURAS]
# Muros por tramo, a eje (medio muro E a cada lado); los huecos salen de ABERTURAS. Antes estaban en planta_interior.py.
MUROS_Y = {0: [(-E, 5.775)], 12.6: [(-E, 5.775)], 7.2: [(-E, 1.875), (2.925, 5.775)], 9.6: [(-E, 1.875), (2.925, 5.775)],
           10.5: [(1.725, 3.075)], 11.4: [(1.425, 2.325)], 6.3: [(0.825, 1.725)]}      # 6,30: cubículo de heladera y calefón (2026-12-13)
MUROS_X = {0: [(E, 7.125), (9.675, 12.525)], 5.7: [(E, 7.125), (9.675, 12.525)], 1.8: [(6.225, 7.125)], 2.4: [(10.575, 12.525)],
           3.0: [(7.275, 9.525)]}       # hall al patio: dos mochetas a los lados de F1 (2026-12-28)
def huecos(eje, c, a, b):
    return sorted((v0, v1) for _, e, cc, v0, v1, *_ in ABERTURAS if e == eje and abs(cc-c) < 1e-6 and v0 >= a-1e-6 and v1 <= b+1e-6)
TAB = [(6.225, 1.725, 7.125, 1.875), (6.225, 0.825, 6.375, 1.725),     # cubículo de heladera y calefón (2026-12-13)
       (10.425, 1.725, 10.575, 2.325), (11.325, 1.425, 11.475, 2.325)]   # tabiques
PROF = 3.50                                          # profundidad de los pilotines: 1,50 m dentro del suelo firme, que según el estudio de suelos vecino empieza a -2,00.
# Antes 1,50 (dentro de la arcilla expansiva) y después 3,00: la verificación geotécnica independiente del 2026-12-07 dio que con 1 m en el firme la punta + el fuste
# quedan justos si el firme es un Pampeano común (5,6 t contra 4,4 t) y que ese metro es poco para anclar el tirón de la arcilla; con 1,50 m son 7,2 t.
FIRME = 2.00                                         # profundidad a la que el estudio vecino encuentra el suelo firme (a verificar en cada pozo)
Z_VF = (0.00, 0.30)                                  # viga de fundación: apoyada a nivel de terreno
Z_COM = 0.44                                         # 2 hiladas de común sobre la viga: capa aisladora (usuario, 2026-12-30; antes 3 hasta +0,51)
NPT = 0.50                                           # piso interior
Z_ENC = (2.785, 2.985)                               # encadenado: su fondo es la cabeza de puertas y ventanas (2,285 sobre el piso = 12 hiladas de hueco sobre el comun);
                                                     # arriba, a +2,985, apoya el IPN (2026-12-29: subido 23,5 cm, antes 2,55-2,75)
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
REF_ENC = [(3.6, 0, 2.0, 10)]                       # refuerzo arriba del encadenado sobre la columna del medio del frente: (x, y, largo, diámetro)
