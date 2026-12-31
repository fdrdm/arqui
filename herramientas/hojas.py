"""Dónde va cada dibujo en el modelo de casa_campito.dwg: un recuadro por lámina, con sus dibujos adentro (pedido del usuario del 2026-12-13).
Lo leen vistas_cortes.py y estructura.py (para saber dónde dibujar) y laminas.py (ventanas de las láminas y recuadros del modelo).
La planta queda en el origen: todas las medidas del proyecto se toman desde ahí.

Cada dibujo tiene un ORIGEN (el punto que su programa toma como 0,0) y una VENTANA relativa a ese origen (lo que entra en la lámina).
Los recuadros se arman solos: los dibujos de una lámina se apilan de arriba abajo, centrados, y los recuadros se ordenan en filas."""

# clave: (origen de antes, ventana absoluta de antes). Medidas de cuando todo estaba suelto alrededor de la planta; de acá sale la ventana relativa.
_ANTES = {"planta": ((0, 0), (-6.4, -4.6, 13.6, 8.3)),
          "sur": ((0, -15.0), (-11.1, -15.9, 16.8, -4.8)), "norte": ((12.6, 12.0), (-4.2, 11.1, 23.7, 22.2)),
          "este": ((19.0, 0.0), (13.9, -0.9, 28.6, 4.2)), "oeste": ((-13.0, 0.0), (-22.8, -0.9, -8.1, 4.2)),
          "AA": ((19.0, -15.0), (15.4, -15.9, 29.6, -9.9)), "BB": ((27.0, -22.0), (18.9, -22.9, 29.7, -17.8)),
          "CC": ((0, -22.0), (-8.4, -22.9, 15.6, -17.8)), "sol": ((16.5, -4.4), (16.3, -5.0, 29.0, -2.1)),
          "e1": ((0, -39.0), (-2.0, -42.2, 14.6, -31.3)), "e2": ((0, -52.0), (-2.0, -55.2, 14.6, -44.3)), "e3": ((0, -65.0), (-2.0, -68.2, 14.6, -57.3)),
          "e4": ((0, -78.0), (-2.0, -81.2, 14.6, -70.3)), "e7": ((0, -91.0), (-2.0, -94.2, 14.6, -82.3)),
          "sec": ((20.0, -39.0), (19.75, -40.35, 23.3, -38.45)), "comp": ((20.0, -43.5), (19.9, -44.5, 34.6, -41.7)),
          "det": ((38.0, -44.0), (36.3, -48.25, 43.6, -40.6)), "notas": ((20.0, -52.0), (19.8, -60.15, 33.6, -51.2))}
VREL = {k: (w[0]-o[0], w[1]-o[1], w[2]-o[0], w[3]-o[1]) for k, (o, w) in _ANTES.items()}
# dibujos nuevos, ya en coordenadas relativas a su origen: plano para los albañiles (replanteo.py, 2026-12-28)
VREL.update({"replanteo": (-1.9, -3.05, 14.3, 7.95), "vanos": (-0.2, -8.3, 17.2, 0.4), "niveles": (-0.7, -0.5, 5.8, 3.45)})
# alzados de mampostería (mamposteria.py, 2026-12-29): u desde la punta izquierda del muro, z = nivel real
VREL.update({"m_sur": (-3.3, -1.8, 13.4, 4.2), "m_norte": (-3.3, -1.8, 13.4, 4.5), "m_ns1": (-3.3, -1.8, 16.0, 4.5), "m_ns2": (-3.3, -1.8, 16.0, 4.5),
             "m_int": (-1.0, -1.8, 16.0, 4.4), "m_notas": (-0.2, -3.3, 17.0, 0.3)})

# láminas A3, en el orden en que se imprimen: (nombre, título, dibujos de arriba abajo)
LAMINAS = [("A1", "PLANTA", ["planta"]), ("A2", "VISTAS SUR Y NORTE", ["norte", "sur"]), ("A3", "VISTAS ESTE Y OESTE", ["este", "oeste"]),
           ("A4", "CORTES A-A Y B-B", ["AA", "BB"]), ("A5", "CORTE C-C Y ESTUDIO DE SOL", ["CC", "sol"]),
           ("E1", "PILOTINES", ["e1"]), ("E2", "VIGAS DE FUNDACION", ["e2"]), ("E3", "COLUMNAS", ["e3"]), ("E4", "ENCADENADO SUPERIOR", ["e4"]),
           ("E5", "SECCIONES TIPO Y COMPUTO", ["sec", "comp"]), ("E6", "DETALLE DEL PILOTIN AL TECHO", ["det"]),
           ("E7", "TECHO: TIRANTES Y APOYOS", ["e7"]), ("E8", "NOTAS DE OBRA", ["notas"]),
           ("A6", "REPLANTEO DE MUROS Y VANOS", ["replanteo"]), ("A7", "PLANILLA DE VANOS Y NIVELES", ["vanos", "niveles"]),
           ("A8", "MAMPOSTERIA: MUROS SUR Y NORTE", ["m_sur", "m_norte"]), ("A9", "MAMPOSTERIA: MUROS HACIA EL FONDO", ["m_ns1", "m_ns2"]),
           ("A10", "MAMPOSTERIA: MUROS INTERIORES Y NOTAS", ["m_int", "m_notas"])]   # al final: no cambia el número de las otras
FILAS = [["A1", "A2", "A3", "A4", "A5", "A6", "A7"], ["E1", "E2", "E3", "E4"], ["E5", "E6", "E7", "E8"], ["A8", "A9", "A10"]]
MARGEN, ENTRE_DIB, ENTRE_REC, ENTRE_FILAS = 0.6, 1.0, 3.0, 4.0     # metros de modelo

def _armar():
    dim = {}                                                       # lámina -> (ancho, alto) del recuadro y posición de cada dibujo dentro (desde arriba al centro)
    for n, t, ks in LAMINAS:
        an = max(VREL[k][2]-VREL[k][0] for k in ks); al = sum(VREL[k][3]-VREL[k][1] for k in ks)+ENTRE_DIB*(len(ks)-1)
        dim[n] = (max(an+2*MARGEN, len(f"{n} - {t}")*0.40*0.85), al+2*MARGEN)       # que entre el título del recuadro (letra de 0,40)
    rec, origen = {}, {}
    p = VREL["planta"]; x0 = p[0]-MARGEN; ytop = p[3]+MARGEN               # la fila 1 arranca con el recuadro de la planta, que no se mueve
    for fila in FILAS:
        x = x0; alto_fila = max(dim[n][1] for n in fila)
        for n in fila:
            an, al = dim[n]; rec[n] = (x, ytop-al, x+an, ytop); x += an+ENTRE_REC
        ytop -= alto_fila+ENTRE_FILAS+0.6                               # 0,6 m más para el título del recuadro de abajo
    for n, _, ks in LAMINAS:
        X0, Y0, X1, Y1 = rec[n]; y = Y1-MARGEN; xc = (X0+X1)/2
        for k in ks:
            w = VREL[k]; origen[k] = (round(xc-(w[0]+w[2])/2, 3), round(y-w[3], 3)); y -= (w[3]-w[1])+ENTRE_DIB
    if origen["planta"] != (0, 0):                                          # la planta tiene que quedar donde estaba
        dx, dy = -origen["planta"][0], -origen["planta"][1]
        rec = {n: (a+dx, b+dy, c+dx, d+dy) for n, (a, b, c, d) in rec.items()}; origen = {k: (round(a+dx, 3), round(b+dy, 3)) for k, (a, b) in origen.items()}
    return rec, origen
RECUADRO, ORIGEN = _armar()
VENTANA = {k: (ORIGEN[k][0]+w[0], ORIGEN[k][1]+w[1], ORIGEN[k][0]+w[2], ORIGEN[k][1]+w[3]) for k, w in VREL.items()}

if __name__ == "__main__":
    for n, _, ks in LAMINAS: print(n, [round(v, 2) for v in RECUADRO[n]], {k: ORIGEN[k] for k in ks})
