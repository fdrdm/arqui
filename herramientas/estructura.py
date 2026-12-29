"""Planos de estructura de casa_campito.dwg (ventana abierta de CADCraft): pilotines, vigas de fundación, columnas, encadenado superior,
techo de madera, secciones tipo, el detalle del pilotín al techo, el cómputo y las notas de obra. La geometría y las armaduras están en geometria.py.
Borra y vuelve a dibujar las capas S-*. Lo que se repite en varias láminas (vigas de fundación, tabiques, pilotines, columnas,
encadenado, cotas generales) es un BLOQUE (EST-*); la grilla es un arreglo del bloque GRILLA-30, el mismo de vistas y cortes, definido una sola vez e insertado en cada planta: lo de adentro está en la capa 0, así que cada
instancia toma el color de la capa donde se inserta (pedido del usuario del 2026-12-13: siempre el mismo dibujo, y se ve enseguida si algo no coincide). Las secciones y armaduras son las que verifica analisis_estructural.py (informe en estructura/).
Falta el estudio de suelos del lote y la revisión y firma de un profesional matriculado.
    python3 herramientas/estructura.py [carpeta_para_imagenes_de_control]"""
import sys, json, base64, os, math
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
import cad
from geometria import *
from hojas import ORIGEN, VENTANA                     # dónde va cada dibujo: un recuadro por lámina
CAPAS = {"00-GRILLA-ESTRUCTURA": "9", "S-REFERENCIA": "8", "S-VIGAS-FUND": "30", "S-PILOTINES": "1", "S-COLUMNAS": "150", "S-ENCADENADO": "3",
         "S-DINTELES": "6", "S-IPN": "4", "S-ACERO": "1", "S-MADERA": "32", "S-COTAS": "2", "S-TEXTO": "7"}
def una(herr, args):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": herr, "arguments": args}}])[1]
    return r['result']['content'] if 'result' in r else [{"text": json.dumps(r)}]
def lote(cmds):
    out = []
    for i0 in range(0, len(cmds), 150):
        tr = cmds[i0:i0+150]
        r = llamar([{"jsonrpc": "2.0", "id": i+1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}} for i, (c, p) in enumerate(tr)])
        for i in range(len(tr)):
            v = r[i+1]; t = v.get('result', {}).get('content', [{}])[0].get('text', '') if 'result' in v else json.dumps(v)
            if 'error' in v or v.get('result', {}).get('isError'): print('ERR', tr[i][0], t[:150])
            try: out.append(json.loads(t))
            except Exception: out.append(t)
    return out
C = []; SOLIDO = []                                   # SOLIDO: (índice en C, capa) de lo que se rellena
def sol(i, c_): SOLIDO.append((i, c_)); return i
EN_BLOQUE = False                                     # dibujando la definición de un bloque: todo va a la capa 0
def capa(n):
    if not EN_BLOQUE: C.append(("layer.current", {"name": n}))
class Dib:
    def __init__(s, X0, Y0): s.X0, s.Y0 = X0, Y0
    def p(s, x, y): return [s.X0+x, s.Y0+y]
    def L(s, *pts): C.append(("line", {"points": [s.p(*a) for a in pts]}))
    def R(s, a, b, c, d): C.append(("rectang", {"p1": s.p(a, b), "p2": s.p(c, d)})); return len(C)-1
    def T(s, x, y, t, h=0.10, j="L", rot=0): C.append(("text", {"at": s.p(x, y), "text": t, "height": h, "justify": j, "rotation": rot}))
    def circ(s, x, y, r): C.append(("circle", {"center": s.p(x, y), "radius": r})); return len(C)-1
    def grilla(s, x0, x1, y0, y1):                      # un arreglo del bloque GRILLA-30, el mismo de vistas y cortes
        capa("00-GRILLA-ESTRUCTURA"); C.append(cad.grilla(s.p(x0, y0), s.p(x1, y1)))
    def cota_x(s, xs, y, h=0.09):                       # cadena de cotas horizontal por los puntos xs, a la altura y
        capa("S-COTAS"); s.L((xs[0], y), (xs[-1], y))
        for x in xs: s.L((x-0.06, y-0.06), (x+0.06, y+0.06)); s.L((x, y-0.10), (x, y+0.10))
        for a, b in zip(xs, xs[1:]): s.T((a+b)/2, y+0.06, f"{b-a:.2f}".replace(".", ","), h, "C")
    def cota_y(s, ys, x, h=0.09):
        capa("S-COTAS"); s.L((x, ys[0]), (x, ys[-1]))
        for y in ys: s.L((x-0.06, y-0.06), (x+0.06, y+0.06)); s.L((x-0.10, y), (x+0.10, y))
        for a, b in zip(ys, ys[1:]): s.T(x-0.06, (a+b)/2, f"{b-a:.2f}".replace(".", ","), h, "C", 90)
    def titulo(s, x, y, t, sub=""):
        capa("S-TEXTO"); s.T(x, y, t, 0.22, "C")
        if sub: s.T(x, y-0.30, sub, 0.10, "C")

def banda(d, v, medio=E):                             # rectángulo de una viga o muro sobre su eje
    k, c, a, b = v[:4]
    return d.R(a-medio, c-medio, b+medio, c+medio) if k == "y" else d.R(c-medio, a-medio, c+medio, b+medio)
coma = lambda v, d=2: f"{v:.{d}f}".replace(".", ",")
fe = lambda a: f"{a[0]} de {a[1]}"                    # (2, 10) -> "2 de 10"
def notas(d, x, y, lineas, h=0.09, paso=0.16):        # renglones de texto; el primero es el título
    capa("S-TEXTO")
    for i, t in enumerate(lineas): d.T(x, y-paso*i, t, h*1.15 if i == 0 else h)
A_ = ARM; pb, vb, cb, eb, e3 = (A_[k] for k in ("pilotin", "viga_fund", "columna", "encadenado", "encadenado_30"))

# ══ bloques: se dibujan una vez, lejos del dibujo (ORIGEN_B), y se convierten en bloque ══
BLOQUES = []; ORIGEN_B = (1000.0, 1000.0)
def bloque(nombre, dibujar):
    global C, SOLIDO, EN_BLOQUE
    C0, S0 = C, SOLIDO; C, SOLIDO, EN_BLOQUE = [], [], True
    dibujar(Dib(*ORIGEN_B)); BLOQUES.append((nombre, C, [i for i, _ in SOLIDO]))
    C, SOLIDO, EN_BLOQUE = C0, S0, False
def poner(d, nombre, capa_):                          # una instancia del bloque en la planta d, en la capa que le da el color
    capa(capa_); C.append(("insert", {"name": nombre, "at": d.p(0, 0)}))

# ══ plantas, una por etapa de obra ══
ORD = sorted(PIL, key=lambda p: (-p[1], p[0])); CORD = sorted(COL, key=lambda p: (-p[1], p[0]))
def cotas_gen(d):
    d.cota_x([0, 7.2, 9.6, 12.6], -1.35); d.cota_x([0, 12.6], -1.8); d.cota_y([0, 5.7], -1.4)
bloque("EST-VIGAS-FUND", lambda d: [banda(d, v) for v in VF+[VC]+VCORTAS])
bloque("EST-TABIQUES", lambda d: [d.R(*t) for t in TAB])
bloque("EST-PILOTINES", lambda d: [sol(d.circ(x, y, 0.125), "0") for x, y in PIL])
bloque("EST-COLUMNAS", lambda d: [sol(d.R(x-E, y-E, x+E, y+E), "0") for x, y in COL])
bloque("EST-ENCADENADO", lambda d: [banda(d, v) for v in ENC])
bloque("EST-COTAS", cotas_gen)
def base(clave, vigas="S-REFERENCIA", tabiques=True):
    d = Dib(*ORIGEN[clave]); d.grilla(-1.8, 14.4, -2.1, 7.5)
    if vigas: poner(d, "EST-VIGAS-FUND", vigas)
    if tabiques: poner(d, "EST-TABIQUES", "S-REFERENCIA")      # en E1 no: los tabiques del 8 van sobre el contrapiso y en gris se confunden con vigas (pedido del usuario, 2026-12-13)
    return d
XN = 9.0                                              # las notas de cada planta van arriba a la derecha, al lado de la tabla de materiales
# E1 pilotines
F = base("e1", tabiques=False); poner(F, "EST-PILOTINES", "S-PILOTINES")
for n, (x, y) in enumerate(ORD, 1): F.T(x+0.16, y+0.16, f"P{n}", 0.11)
F.cota_x(list(XF), -0.9); poner(F, "EST-COTAS", "S-COTAS"); F.cota_y([0, 1.8, 3.75, 5.7], -0.9); F.cota_y([0, 1.8, 3.75, 5.7], 8.4); F.cota_y([0, 1.8, 3.75, 5.7], 13.5); F.cota_y([0, 2.85, 5.7], 4.2, 0.07); F.cota_y([0, 2.4, 5.7], 11.7, 0.07)
F.titulo(6.3, -2.6, "E1 - PILOTINES", f"{len(PIL)} pilotines de 25 cm, en filas alineadas, nunca a menos de 1,50 m uno de otro. De -{coma(PROF)} a 0,00: {coma(PROF-FIRME)} m dentro del suelo firme. En gris, las vigas de fundacion.")
notas(F, XN, 7.52, ["PARA EL QUE PERFORA", "Primero 3 pozos de prueba hasta -4,00 (2 esquinas y el centro).", f"Pozo de 25 cm hasta -{coma(PROF)}: {coma(PROF-FIRME)} m dentro del suelo firme (tosca).",
                     f"Si el firme aparece mas abajo de -{coma(FIRME)}, el pozo se alarga lo mismo.", "Si a -2,50 no aparecio el firme, o hay agua: PARAR y avisar.",
                     f"De 0,00 a -{coma(FIRME)}: doble manga de polietileno contra la tierra.", f"{pb['barras'][0]} hierros de {pb['barras'][1]} en todo el largo, estribos de {pb['estribo'][0]} cada {pb['estribo'][1]}; sobresalen {round(pb['espera']*100)} cm."])
# E2 vigas de fundación
V = base("e2", "S-VIGAS-FUND"); TT = round(ANCHO_TORSION*100)
capa("S-ACERO")
for v in TORSION: banda(V, v, ANCHO_TORSION/2)        # tramos que sostienen un tabique en voladizo: 25 x 30 y estribos más juntos
poner(V, "EST-PILOTINES", "S-REFERENCIA")
V.cota_x([0, 3.6, 7.2, 9.6, 12.6], -0.9); poner(V, "EST-COTAS", "S-COTAS"); V.cota_y([0, 5.7], -0.9); V.cota_y([0, 1.8, 3.0, 5.7], 8.4); V.cota_y([0, 2.4, 5.7], 13.5)
capa("S-TEXTO"); V.T(3.95, 2.85, "viga central", 0.10, "C", 90); V.T(1.8, 2.85, "relleno + contrapiso", 0.10, "C"); V.T(5.4, 2.85, "relleno + contrapiso", 0.10, "C")
V.T(9.0, 4.35, "patio (deck)", 0.10, "C", 90); V.T(9.0, 0.9, "entrada (deck)", 0.10, "C", 90)
V.T(11.2, 1.2, "tabiques interiores del 8: sobre el contrapiso,", 0.07, "C"); V.T(11.2, 1.05, "sin viga (contrapiso armado, ver notas)", 0.07, "C"); V.T(6.1, 2.02, "tabique de la heladera: sobre el contrapiso", 0.07, "R")
V.T(8.4, 0.12, "la viga sigue bajo la entrada", 0.06, "C"); V.T(8.4, 5.82, "la viga sigue bajo el patio", 0.06, "C"); V.T(10.05, 2.53, "pasillo", 0.06, "C")
V.titulo(6.3, -2.6, "E2 - VIGAS DE FUNDACION", "Seccion 15 x 30, de 0,00 a +0,30, sobre 5 cm de telgopor, bajo todos los muros, mas la viga central. Frente y fondo de corrido. En gris, los pilotines.")
notas(V, XN, 7.52, ["PARA EL ARMADO", f"Seccion 15 x 30. Abajo {fe(vb['abajo'])}, arriba {fe(vb['arriba'])}.", f"Estribos de {vb['estribo'][0]} cada {vb['estribo'][1]} cm, cerrados con gancho.", "Tabiques interiores: sobre el contrapiso armado.",
                     "Debajo de las vigas, 5 cm de telgopor (no sobre los pilotines).", "Vigas que llegan a otra: hierros doblados 25 cm adentro.",
                     f"Dejar los arranques de las columnas: {fe(cb['barras'])} con pata de 25 cm.", "Empalmes: 55 cm el hierro de 8 y 70 cm el de 10."])
# E3 columnas
K = base("e3"); poner(K, "EST-COLUMNAS", "S-COLUMNAS")
for n, (x, y) in enumerate(CORD, 1): K.T(x+0.14, y+0.14, f"C{n}", 0.11)
K.cota_x([0, 3.6, 7.2, 9.6, 12.6], -0.9); poner(K, "EST-COTAS", "S-COTAS"); K.cota_y([0, 1.8, 3.75, 5.7], -0.9); K.cota_y([0, 1.8, 3.75, 5.7], 8.4); K.cota_y([0, 1.8, 3.75, 5.7], 13.5)
K.cota_x([0, 3.6, 7.2], 6.08, 0.07)
capa("S-TEXTO")
for i_, t_ in enumerate(("una columna sobre cada pilotin de muro", "(hierros desde el pilotin, como en obra)", "el encadenado reparte el techo;", "entre columnas colabora el muro")): K.T(1.8, 1.25-0.18*i_, t_, 0.08, "C")
K.titulo(6.3, -2.6, "E3 - COLUMNAS", f"{len(COL)} columnas de 15 x 15, de +0,30 (arriba de la viga de fundacion) a +2,785 (fondo del encadenado): 2,485 m. Las dos del IPN siguen hasta +2,985, arriba del encadenado, donde apoya el IPN.")
notas(K, XN, 7.52, ["PARA LEVANTAR", "Primero el muro, dejando el hueco de la columna; despues se llena.", f"{fe(cb['barras'])} y estribos de {cb['estribo'][0]} cada {cb['estribo'][1]} cm.", "Cada 3 hiladas, 2 hierros de 4,2 de 1 m: cruzan la columna",
                     "y entran 50 cm en la junta del muro de cada lado.", "Arriba, los 4 hierros doblan 20 cm dentro del encadenado."])
# E4 encadenado superior: sigue los muros (ENC), no las vigas de fundación
G = base("e4", None); poner(G, "EST-ENCADENADO", "S-ENCADENADO")
capa("S-ACERO")
for v in ENC_ALTO: banda(G, v, 0.11)                  # tramo de otra altura
for x, y, l, db in REF_ENC: G.L((x-l/2, y-0.13), (x+l/2, y-0.13)); G.T(x, y-0.30, f"refuerzo arriba: 1 de {db} de {coma(l)} m sobre la columna", 0.07, "C")
poner(G, "EST-COLUMNAS", "S-REFERENCIA")
capa("S-DINTELES")
PASOS = [("x", 7.2, 1.875, 2.925), ("x", 9.6, 1.875, 2.925)]      # pasos abiertos del pasillo: no llevan carpintería, no se marcan como abertura
for k, c, a, b in VANOS:
    if (k, c, a, b) in PASOS: continue
    if k == "y": G.R(a, c-0.03, b, c+0.03)
    else: G.R(c-0.03, a, c+0.03, b)
capa("S-IPN"); G.R(-E, 1.8-0.049, 7.275, 1.8+0.049); G.T(3.6, 1.95, "IPN 220 de 7,35 m: apoya arriba del encadenado (+2,985) sobre las dos columnas", 0.09, "C")
G.cota_x([0, 7.2, 9.6, 10.5, 12.6], -0.9); poner(G, "EST-COTAS", "S-COTAS"); G.cota_y([0, 1.8, 3.0, 5.7], -0.9); G.cota_y([0, 2.4, 5.7], 13.5)
capa("S-TEXTO"); G.T(3.6, 3.9, "encadenado 15 x 20 horizontal, de +2,785 a +2,985, sobre todos los muros", 0.10, "C"); G.T(3.6, 3.7, "hace de dintel: todas las puertas y ventanas (en magenta) llegan hasta el", 0.10, "C")
G.T(3.6, 3.5, "arriba, ladrillos hasta el techo: 12 cm al frente, 44 cm al fondo", 0.10, "C")
for (k, c, a, b), alto in ENC_ALTO.items(): G.T((a+b)/2, c+0.20, f"15 x {round(alto*100)} (de +2,785 a +{coma(Z_ENC[0]+alto, 3)}): {fe(e3['abajo'])} abajo y {fe(e3['arriba'])} arriba, estribos cada {e3['estribo'][1]}", 0.09, "C")
G.T(7.75, 2.35, "paso abierto", 0.07, "C"); G.T(9.05, 2.35, "paso abierto", 0.07, "C")
G.titulo(6.3, -2.6, "E4 - ENCADENADO SUPERIOR", "Un solo hormigonado a la altura de la cabeza de las aberturas (2,285 sobre el piso, +2,785). No hay dinteles aparte. En gris, las columnas; en rojo, el tramo de 15 x 30.")
notas(G, XN, 7.52, ["PARA EL ARMADO", f"15 x 20: abajo {fe(eb['abajo'])} ({eb['abajo_frente_fondo'][0]} en el frente y el fondo), arriba {fe(eb['arriba'])}.", f"Fondo del estar (en rojo): 15 x 30, {fe(e3['abajo'])} abajo y {fe(e3['arriba'])} arriba.",
                     f"Estribos de {eb['estribo'][0]} cada {eb['estribo'][1]}; cada {eb['estribo_apoyo'][1]} en los 50 cm junto a cada columna.", "En esquinas y encuentros los hierros doblan 40 cm en el otro tramo.",
                     "Antes de hormigonar: dejar un hierro de 6 por cada tirante (ver E7)."])
# E7 techo: tirantes y apoyos
def apoyos(x):                                        # líneas donde apoya el tirante que corre en x: muros paralelos al frente, IPN y vigas de madera
    ys = {c for k, c, a, b in ENC+VIGAS_MADERA if k == "y" and a-E <= x <= b+E}
    if IPN[1] <= x <= IPN[2]: ys.add(IPN[0])
    return sorted(ys)
TE = Dib(*ORIGEN["e7"]); TE.grilla(-1.8, 14.4, -2.1, 7.5); poner(TE, "EST-ENCADENADO", "S-REFERENCIA")
capa("S-IPN"); TE.R(IPN[1], IPN[0]-0.049, IPN[2], IPN[0]+0.049)
capa("S-MADERA")
for x in list(TIR_X)+list(TIR_BORDE): TE.R(x-0.025, TIR_Y[0], x+0.025, TIR_Y[1])
for x in TIR_COLAS: TE.R(x-0.025, TIR_Y[0], x+0.025, -0.025); TE.R(x-0.025, 5.725, x+0.025, TIR_Y[1])
for a, b in CANES_X:
    for y in CANES_Y: TE.R(a, y-0.025, b, y+0.025)
TE.R(TESTEROS[0], TIR_Y[0]-0.05, TESTEROS[1], TIR_Y[0]); TE.R(TESTEROS[0], TIR_Y[1], TESTEROS[1], TIR_Y[1]+0.05)
for k, y, a, b in VIGAS_MADERA: sol(TE.R(a+E-APOYO_VM, y-0.05, b-E+APOYO_VM, y+0.05), "S-MADERA")
capa("S-ACERO"); ATADURAS = 0
for x in TIR_X:
    for y in apoyos(x): sol(TE.circ(x, y, 0.035), "S-ACERO"); ATADURAS += abs(y-IPN[0]) > 1e-6 or not IPN[1] <= x <= IPN[2]
TE.cota_x([0, 7.2, 9.6, 12.6], -1.35); TE.cota_x([-0.6, 0, 0.6, 1.2, 1.8], -1.8); TE.cota_y([TIR_Y[0], 0, 1.8, 5.7, TIR_Y[1]], -1.4); TE.cota_y([0, 1.8, 3.0, 5.7], 8.1, 0.07); TE.cota_y([0, 2.4, 5.7], 13.9)
capa("S-TEXTO"); TE.T(3.6, 1.93, "IPN 220: apoyo de los tirantes del estar", 0.09, "C"); TE.T(3.6, 0.13, "apoyo: muro del frente", 0.09, "C"); TE.T(3.6, 5.45, "apoyo: muro del fondo", 0.09, "C")
TE.T(8.4, -0.28, "viga de madera: 2 tirantes de 2x6 juntos", 0.07, "C"); TE.T(8.4, 5.86, "viga de madera: 2 tirantes de 2x6 juntos", 0.07, "C"); TE.T(11.55, 2.53, "apoyo: muro", 0.07, "C")
LT = (TIR_Y[1]-TIR_Y[0])*math.sqrt(1+PEND**2)          # largo real del tirante, sobre la pendiente
MADERA = [("tirantes", '2x6"', f"{len(TIR_X)+len(TIR_BORDE)}", f"{coma(LT)} m, de una pieza"), ("colas de alero (sobre los muros)", '2x6"', f"{len(TIR_COLAS)} + {len(TIR_COLAS)}", f"{coma(-0.025-TIR_Y[0])} m al frente y {coma(TIR_Y[1]-5.725)} m al fondo"),
          ("canes", '2x6"', f"{len(CANES_X)*len(CANES_Y)}", f"{coma(CANES_X[0][1]-CANES_X[0][0])} m"), ("vigas de entrada y de patio", '2x6"', f"{2*len(VIGAS_MADERA)}", f"{coma(VIGAS_MADERA[0][3]-VIGAS_MADERA[0][2]-2*E+2*APOYO_VM)} m (2 por viga)"),
          ("testeros", '2x6"', "2", f"{coma(TESTEROS[1]-TESTEROS[0])} m (en tramos)"), ("clavaderas, de canto", '2x3"', "11", f"{coma(14.0)} m (en tramos)")]
TE.T(0, 8.42, "MADERA DEL TECHO: eucalipto grandis clase 2, seca", 0.11)
for i, fila in enumerate([("pieza", "seccion", "cantidad", "largo")]+MADERA):
    for x, t in zip((0, 3.4, 4.6, 5.8), fila): TE.T(x, 8.24-0.16*i, t.replace('"', ''), 0.09)
notas(TE, XN, 8.42, ["PARA EL TECHO", "Punto rojo: el tirante se ata al hierro de 6 que sale del encadenado", "y sube por la junta de los ladrillos (uno por tirante y por apoyo).", "Sobre el IPN, cada tirante va fijado al ala de arriba.",
                      "Vigas de entrada y patio: 2 tirantes juntos, clavados cada 30 cm,", f"debajo de los tirantes, apoyados {round(APOYO_VM*100)} cm en cada muro.", "IPN 220: placa de apoyo y 2 bulones en cada punta."])
TE.titulo(6.3, -2.6, "E7 - TECHO: TIRANTES Y APOYOS", "Tirantes de 2x6 cada 60 cm sobre el muro del frente, el IPN, los muros interiores y el muro del fondo; en la entrada y el patio, sobre las vigas de madera.")

# ══ secciones tipo, en tamaño real (se muestran 1:10 en la lámina) ══
def seccion(x0, ancho, alto, abajo, arriba, titulo, notas, y0=-39.0):     # x0, y0: posición de cuando el grupo empezaba en (20; -39)
    d = Dib(ORIGEN["sec"][0]+x0-20.0, ORIGEN["sec"][1]+y0+39.0); capa("S-VIGAS-FUND"); d.R(0, 0, ancho, alto)
    capa("S-ACERO"); r = 0.028; d.R(r, r, ancho-r, alto-r)
    for i, diam in enumerate(abajo):
        x = r+0.012+(ancho-2*r-0.024)*i/max(1, len(abajo)-1); sol(d.circ(x, r+0.012, diam/2000), "S-ACERO")
    for i, diam in enumerate(arriba):
        x = r+0.012+(ancho-2*r-0.024)*i/max(1, len(arriba)-1); sol(d.circ(x, alto-r-0.012, diam/2000), "S-ACERO")
    capa("S-COTAS"); d.L((0, -0.04), (ancho, -0.04)); d.T(ancho/2, -0.075, f"{ancho*100:.0f}", 0.022, "C"); d.L((-0.04, 0), (-0.04, alto)); d.T(-0.05, alto/2, f"{alto*100:.0f}", 0.022, "C", 90)
    capa("S-TEXTO"); d.T(ancho/2, alto+0.16, titulo, 0.035, "C")
    for i, n in enumerate(notas): d.T(ancho+0.05, alto-0.03-0.045*i, n, 0.022)
    return d
hierros = lambda a: (a[1],)*a[0]
s1 = seccion(20.0, 0.15, 0.30, hierros(vb["abajo"]), hierros(vb["arriba"]), "VIGA DE FUNDACION", ["15 cm de ancho x 30 de alto", f"abajo: {vb['abajo'][0]} hierros de {vb['abajo'][1]}", f"arriba: {vb['arriba'][0]} hierros de {vb['arriba'][1]}",
     f"estribos de {vb['estribo'][0]} cada {vb['estribo'][1]} cm", "entre pilotines: 5 cm de telgopor debajo", "de 0,00 a +0,30"])
capa("S-PILOTINES"); s1.L((-0.05, 0), (-0.05, -0.55)); s1.L((0.20, 0), (0.20, -0.55)); s1.L((-0.05, -0.55), (0.02, -0.52), (0.08, -0.58), (0.20, -0.55))
capa("S-ACERO"); s1.L((-0.01, 0.22), (-0.01, -0.50)); s1.L((0.16, 0.22), (0.16, -0.50))
capa("S-TEXTO"); s1.T(0.25, -0.20, "pilotin de 25 cm de diametro", 0.022); s1.T(0.25, -0.245, f"{pb['barras'][0]} hierros de {pb['barras'][1]} + estribos de {pb['estribo'][0]} cada {pb['estribo'][1]} cm", 0.022); s1.T(0.25, -0.29, f"de -{coma(PROF)} a 0,00", 0.022)
seccion(21.8, 0.15, 0.15, hierros((2, cb["barras"][1])), hierros((2, cb["barras"][1])), "COLUMNA", ["15 x 15, dentro del muro", f"{cb['barras'][0]} hierros de {cb['barras'][1]}", f"estribos de {cb['estribo'][0]} cada {cb['estribo'][1]} cm", "de +0,30 a +2,785 (2,485 m)"])
seccion(20.0, 0.15, 0.20, hierros(eb["abajo"]), hierros(eb["arriba"]), "ENCADENADO SUPERIOR", y0=-40.2, notas=["15 cm de ancho x 20 de alto", f"abajo: {fe(eb['abajo'])} ({eb['abajo_frente_fondo'][0]} en frente y fondo)", f"arriba: {eb['arriba'][0]} hierros de {eb['arriba'][1]}",
     f"estribos de {eb['estribo'][0]} cada {eb['estribo'][1]} cm", f"(cada {eb['estribo_apoyo'][1]} junto a las columnas)", "de +2,785 a +2,985, horizontal"])
seccion(21.8, 0.15, 0.30, hierros(e3["abajo"]), hierros(e3["arriba"]), "ENCADENADO DEL FONDO DEL ESTAR", y0=-40.2, notas=["15 cm de ancho x 30 de alto", f"abajo: {e3['abajo'][0]} hierros de {e3['abajo'][1]}", f"arriba: {e3['arriba'][0]} hierros de {e3['arriba'][1]}",
     f"estribos de {e3['estribo'][0]} cada {e3['estribo'][1]} cm", "de +2,785 a +3,085"])

# ══ detalle: del pilotín al techo (se muestra 1:30) ══
D = Dib(*ORIGEN["det"]); h = 0.06
capa("S-REFERENCIA"); D.L((-1.6, 0), (1.9, 0)); D.R(-1.0, 0.30, -E, 0.51); D.R(E, 0.30, 1.0, 0.51)
for z in (0.37, 0.44): D.L((-1.0, z), (-E, z)); D.L((E, z), (1.0, z))
D.L((-1.0, NPT), (-E, NPT)); D.R(-1.0, Z_ENC[1], 1.0, Z_TIR); D.R(-1.0, Z_TIR, 1.0, Z_TIR+0.15)
D.R(-1.0, -0.05, -0.125, 0); D.R(0.125, -0.05, 1.0, 0)                                                     # telgopor bajo la viga, a los lados del pilotín
D.L((-1.25, -FIRME), (-0.125, -FIRME)); D.L((0.125, -FIRME), (1.0, -FIRME))                                 # techo del suelo firme
capa("S-PILOTINES"); D.R(-0.125, -PROF, 0.125, 0)
capa("S-VIGAS-FUND"); D.R(-1.0, 0, 1.0, 0.30)
capa("S-COLUMNAS"); D.R(-E, 0.30, E, Z_ENC[0])
capa("S-ENCADENADO"); D.R(-1.0, Z_ENC[0], 1.0, Z_ENC[1])
capa("S-ACERO")
for x in (-0.085, 0.085): D.L((x, -PROF+0.05), (x, 0.25), (x+(0.15 if x > 0 else -0.15), 0.25))          # hierros del pilotín: entran 25 cm en la viga y doblan 15
for i in range(1, round(PROF/(pb["estribo"][1]/100))+1): D.L((-0.085, -PROF+pb["estribo"][1]/100*i-0.1), (0.085, -PROF+pb["estribo"][1]/100*i-0.1))
D.L((-1.0, 0.04), (1.0, 0.04)); D.L((-1.0, 0.26), (1.0, 0.26))                                             # hierros de la viga de fundación
for x in (-0.045, 0.045): D.L((x+(0.25 if x > 0 else -0.25), 0.07), (x, 0.07), (x, Z_ENC[1]-0.04), (x+(0.20 if x > 0 else -0.20), Z_ENC[1]-0.04))   # columna: pata abajo, gancho arriba
z = 0.40
while z < Z_ENC[0]: D.L((-0.045, z), (0.045, z)); z += cb["estribo"][1]/100
D.L((-1.0, Z_ENC[0]+0.04), (1.0, Z_ENC[0]+0.04)); D.L((-1.0, Z_ENC[1]-0.04), (1.0, Z_ENC[1]-0.04))
capa("S-COTAS"); D.cota_y([-PROF, -FIRME, 0, 0.30, Z_ENC[0], Z_ENC[1], Z_TIR], -1.45, h)
for z, t in ((-PROF, f"-{coma(PROF)}  fondo del pilotin: {coma(PROF-FIRME)} m dentro del suelo firme"), (-FIRME, f"-{coma(FIRME)}  suelo firme en el lote vecino (verificar en cada pozo)"),
             (0, "0,00  TERRENO = fondo de la viga de fundacion = cabeza del pilotin"), (0.30, "+0,30  arriba de la viga de fundacion = ARRANQUE DE LA COLUMNA"),
             (NPT, "+0,50  piso interior terminado"), (Z_ENC[0], "+2,785  fondo del encadenado = cabeza de las aberturas = FIN DE LA COLUMNA"), (Z_ENC[1], "+2,985  arriba del encadenado (asiento del IPN)"), (Z_TIR, "+3,10  bajo tirante al frente (al fondo, +3,43)")):
    D.L((1.05, z), (1.35, z)); D.T(1.40, z-0.02, t, h)
capa("S-TEXTO")
D.T(0.20, -0.75, "PILOTIN: 25 cm de diametro", h); D.T(0.20, -0.85, f"{pb['barras'][0]} hierros de {pb['barras'][1]} + estribos de {pb['estribo'][0]} cada {pb['estribo'][1]}", h); D.T(0.20, -0.95, "los hierros entran 25 cm en la viga y doblan 15", h)
D.T(-1.2, -1.0, "arcilla que se hincha", h); D.T(-1.2, -1.1, f"(de 0,00 a -{coma(FIRME)})", h); D.T(-1.2, -1.3, "doble manga de", h); D.T(-1.2, -1.4, "polietileno contra", h); D.T(-1.2, -1.5, "la tierra", h); D.T(-1.2, -FIRME-0.5, "suelo firme (tosca)", h); D.T(0.20, -0.16, "telgopor de 5 cm bajo la viga", h)
D.T(-1.0, -0.16, "VIGA DE FUNDACION", h); D.T(0.20, 1.45, "COLUMNA 15 x 15: mide 2,485 m", h); D.T(0.20, 1.35, f"{fe(cb['barras'])} + estribos de {cb['estribo'][0]} cada {cb['estribo'][1]}", h); D.T(0.20, 1.25, "arranca con pata de 25 cm dentro de la viga", h)
D.T(0.20, 1.15, "y termina con gancho de 20 dentro del encadenado", h); D.T(-0.95, 1.45, "ladrillo hueco", h); D.T(-0.95, 1.35, "de 12 (cierra)", h); D.T(-0.95, 0.36, "3 hiladas de comun", h*0.8)
D.T(-0.95, Z_ENC[1]+0.03, "2 hiladas de comun hasta el tirante", h*0.8); D.T(-0.95, Z_TIR+0.05, "tirante 2x6", h); D.T(-1.0, Z_ENC[0]-0.10, "ENCADENADO 15 x 20", h)
D.T(0.2, -PROF-0.35, "DETALLE: DEL PILOTIN AL TECHO", 0.11, "C"); D.T(0.2, -PROF-0.52, "todas las alturas se miden desde el terreno natural (0,00)", h, "C")

# ══ cómputo ══
largo = sum(b-a for _, _, a, b in ENC); l30 = sum(b-a for _, _, a, b in ENC_ALTO); lff = sum(b-a for k, c, a, b in ENC if k == "y" and c in (0, 5.7))-l30     # encadenado: total, tramo de 15 x 30, frente y fondo de 15 x 20
lcort = sum(b-a for _, _, a, b in VCORTAS); lfund = sum(b-a for _, _, a, b in VF)+VC[3]-VC[2]+lcort; ltor = sum(b-a for _, _, a, b in TORSION)
alt_col = Z_ENC[0]-Z_VF[1]; hc = len(COL)*alt_col+len(COL_IPN)*(Z_IPN[0]-Z_ENC[0])                          # de la viga de fundación al fondo del encadenado
barras = lambda m: math.ceil(m*1.10/12)                # barras de 12 m con 10 % de empalmes y recortes
def acero(*partes):                                    # (diámetro, metros), ... -> {diámetro: barras}
    m = {}
    for d, l in partes: m[d] = m.get(d, 0)+l
    return {d: barras(l) for d, l in sorted(m.items(), reverse=True) if l > 0}
def lados(v):                                          # arranques de encadenado junto a una columna en este tramo (ahí los estribos van más juntos)
    k, c, a, b = v; n = 0
    for x, y in COL:
        t, cc = (x, y) if k == "y" else (y, x)
        if abs(cc-c) < 0.01 and a-0.2 <= t <= b+0.2: n += 1 if min(abs(t-a), abs(t-b)) < 0.2 else 2
    return n
npil = len(PIL); nvf = len(VF)+1+len(VCORTAS); extra_enc = sum(lados(v) for v in ENC)*0.5*(1/(eb["estribo_apoyo"][1]/100)-1/(eb["estribo"][1]/100))
MAT = {"Pilotines": (npil*0.0491*PROF, acero((pb["barras"][1], npil*pb["barras"][0]*(PROF+pb["espera"])), (pb["estribo"][0], npil*PROF/(pb["estribo"][1]/100)*0.60))),
       "Vigas de fundacion": (lfund*0.045+ltor*0.30*(ANCHO_TORSION-0.15), acero((vb["abajo"][1], vb["abajo"][0]*(lfund+nvf*0.6)), (vb["arriba"][1], vb["arriba"][0]*(lfund+nvf*0.6)),
                                                 (vb["piel_torsion"][1], vb["piel_torsion"][0]*(ltor+len(TORSION)*0.8)),
                                                 (vb["estribo"][0], (lfund-ltor)/(vb["estribo"][1]/100)*0.80+ltor/(vb["estribo_torsion"][1]/100)*(0.80+2*(ANCHO_TORSION-0.15))))),
       "Columnas": (hc*0.0225, acero((cb["barras"][1], cb["barras"][0]*(hc+len(COL)*0.45)), (cb["estribo"][0], hc/(cb["estribo"][1]/100)*0.50), (4.2, len(COL)*4*3*1.0))),
       "Encadenado superior": (largo*0.03+l30*0.015, acero((eb["abajo"][1], eb["abajo"][0]*(largo-l30+len(ENC)*0.8)+(eb["abajo_frente_fondo"][0]-eb["abajo"][0])*lff), (e3["abajo"][1], (e3["abajo"][0]+e3["arriba"][0])*(l30+0.8)),
                                                           (eb["arriba"][1], eb["arriba"][0]*(largo-l30+len(ENC)*0.8)), *[(db, l) for _, _, l, db in REF_ENC],
                                                           (eb["estribo"][0], ((largo-l30)/(eb["estribo"][1]/100)+extra_enc)*0.62), (e3["estribo"][0], l30/(e3["estribo"][1]/100)*0.82), (6, (ATADURAS+2*len(TIR_COLAS)+4)*1.8)))}
DESC = {"Pilotines": f"{npil} de {coma(PROF)} m, con manga hasta -{coma(FIRME)}", "Vigas de fundacion": f"{lfund:.1f} m", "Columnas": f"{len(COL)}, {hc:.1f} m en total", "Encadenado superior": f"{largo:.1f} m, con las ataduras del techo"}
dn = lambda d: coma(d, 1) if d != int(d) else str(int(d))
filas = [(n, DESC[n], f"{m3:.2f} m3", " + ".join(f"{q} barras de {dn(d)}" if i == 0 else f"{q} de {dn(d)}" for i, (d, q) in enumerate(ac.items()))) for n, (m3, ac) in MAT.items()]
BOLSAS = 14                                            # bolsas de cemento de 25 kg por m3: 350 kg
Q = Dib(*ORIGEN["comp"]); capa("S-TEXTO"); Q.T(0, 1.6, "COMPUTO (barras de 12 m, 10 % de empalmes y recortes)", 0.16)
for i, f in enumerate(filas):
    for x, t in zip((0, 3.2, 7.4, 9.4), f): Q.T(x, 1.2-0.24*i, t.replace(".", ","), 0.10)
m3t = sum(m3 for m3, _ in MAT.values())
Q.T(0, 0.10, f"Hormigon: {coma(m3t)} m3 en total, H-20 como minimo. Hecho en obra: {BOLSAS} bolsas de cemento de 25 kg ({BOLSAS*25} kg), 0,7 t de arena y 1 t de piedra por m3.", 0.10)
Q.T(0, -0.14, f"Telgopor de 5 cm bajo las vigas de fundacion: {coma(lfund*0.15, 1)} m2 ({math.ceil(lfund/6)} planchas de 1 x 1 m cortadas en tiras de 15 cm).", 0.10)
Q.T(0, -0.38, "Secciones y armaduras: las del calculo de estructura/analisis_estructural.pdf.", 0.10)
Q.T(0, -0.62, "Falta el estudio de suelos del lote y la revision y firma de un profesional matriculado.", 0.10)

# ══ materiales por etapa contra lo comprado (factura del 2/12/2026 + presupuesto 53006) ══
stock = {"cemento (bolsas de 25 kg)": 55, "arena (t)": 6.0, "piedra (t)": 6.0, "hierro de 10 (barras)": 12, "hierro de 8 (barras)": 70, "hierro de 6 (barras)": 15, "hierro de 4,2 (barras)": 30}
def etapa(m3, ac): return {"cemento (bolsas de 25 kg)": math.ceil(m3*BOLSAS), "arena (t)": round(m3*0.7, 1), "piedra (t)": round(m3*1.0, 1), **{f"hierro de {dn(d)} (barras)": q for d, q in ac.items()}}
ETAPAS = [(d, n.upper(), etapa(*MAT[n])) for d, n in ((F, "Pilotines"), (V, "Vigas de fundacion"), (K, "Columnas"), (G, "Encadenado superior"))]
num = lambda v: (f"{v:.1f}".replace(".", ",") if isinstance(v, float) else str(v))
RESUMEN = []; FALTA = {}
for d, nombre, nec in ETAPAS:
    capa("S-TEXTO"); d.T(0, 7.52, f"MATERIALES PARA {nombre}  (hay = comprado menos lo usado en las etapas anteriores)", 0.11)
    for x, t in zip((0, 3.6, 5.4, 7.2), ("material", "necesita", "hay", "resultado")): d.T(x, 7.34, t, 0.09)
    i = 0
    for mat, n in nec.items():
        if not n: continue
        hay = stock[mat]; dif = round(hay-n, 1) if isinstance(hay, float) else hay-n; i += 1
        res = f"alcanza, quedan {num(dif)}" if dif >= 0 else f"FALTAN {num(-dif)}"
        for x, t in zip((0, 3.6, 5.4, 7.2), (mat, num(n), num(hay), res)): d.T(x, 7.34-0.16*i, t, 0.09)
        RESUMEN.append((nombre, mat, num(n), num(hay), res)); stock[mat] = max(dif, 0.0 if isinstance(hay, float) else 0)
        if dif < 0: FALTA[mat] = round(FALTA.get(mat, 0)-dif, 1)

# ══ notas de obra (lámina E8) ══
NOTAS = [("ANTES DE EMPEZAR", ["Secciones y armaduras salen del calculo de estructura/analisis_estructural.pdf.", "El dato de suelo es de un lote vecino: falta el estudio de suelos de este lote.",
                               "Estos planos los tiene que revisar y firmar un profesional matriculado."]),
         ("PENDIENTE DE DECIDIR CON QUIEN FIRME", ["Ladrillo de los muros: el reglamento de mamposteria (CIRSOC 501-E) no admite el ladrillo hueco comun como muro resistente. Definir si los muros van de bloque ceramico portante de 12.",
                                                   "Encadenado: el reglamento lo pide pegado al techo. Desde el 29/12 va lo mas alto posible (+2,985, donde apoya el IPN): quedan 12 cm de ladrillo al frente y 44 al fondo. Confirmar que alcanza.",
                                                   "Vanos de mas de 1,80 m (ventanal del fondo del estar y pasos del pasillo) y tramos de muro de menos de 60 cm entre una ventana y una columna: ajustarlos o justificarlos por calculo.",
                                                   "Suelo: la fundacion esta calculada con el dato del lote vecino. Los 3 pozos de prueba dicen si vale.",
                                                   "Viento: el techo tiene que trabajar como diafragma para llevar el empuje a los muros transversales. Clavado del cielorraso y bulones del IPN: los define quien firme.",
                                                   "Hormigon: el reglamento pide H-20 como minimo (H-25 en fundaciones; la edicion 2025, H-30 en pilotines)."]),
         ("PILOTINES (E1)", ["Antes que nada, 3 pozos de prueba hasta -4,00 (dos esquinas y el centro). Cada 50 cm anotar color, dureza y humedad, y a que profundidad aparece la tosca (marron claro, con piedritas blancas).",
                             "El firme sirve si el pulgar no lo hunde: apenas se raya.",
                             f"Pozo de 25 cm de diametro hasta -{coma(PROF)} m: {coma(PROF-FIRME)} m dentro del firme. Si el firme aparece mas abajo de -{coma(FIRME)}, el pozo se alarga lo mismo.",
                             "PARAR y avisar si a -2,50 no aparecio el firme, si hay agua o barro en el pozo, o si el firme cambia mas de 50 cm entre pozos vecinos.",
                             f"De 0,00 a -{coma(FIRME)}, doble manga de polietileno contra la tierra: la arcilla no tiene que agarrar el pilotin.",
                             f"{pb['barras'][0]} hierros de {pb['barras'][1]} en todo el largo y estribos de {pb['estribo'][0]} cada {pb['estribo'][1]} cm, con 6 cm de recubrimiento. Sobresalen {round(pb['espera']*100)} cm: entran 25 en la viga y doblan 15.",
                             "Hormigonar el mismo dia que se perfora, con el pozo seco y el fondo limpio, de una sola vez. Anotar cuanto hormigon entra en cada uno."]),
         ("VIGAS DE FUNDACION (E2)", [f"15 x 30. Abajo {fe(vb['abajo'])}, arriba {fe(vb['arriba'])}. Estribos de {vb['estribo'][0]} cada {vb['estribo'][1]} cm, cerrados con gancho.", "Las vigas del frente y del fondo van de corrido, tambien bajo la entrada y el patio.",
                                      "Debajo de todas las vigas, 5 cm de telgopor: la arcilla se hincha y no tiene que empujar la viga.", "Tabiques interiores de ladrillo del 8 (heladera, fondo del pasillo, ducha): sobre el contrapiso, sin viga. Bajo cada uno, franja de 60 cm de contrapiso de 10 cm con malla de 6 cada 15. Junta (buna o sellador) donde tocan un muro; el del pasillo no toca el encadenado: 2 cm de telgopor arriba.",
                                      "Empalmes: 55 cm el hierro de 8 y 70 cm el de 10. Abajo se empalma sobre un pilotin; arriba, al medio del tramo.", f"Antes de hormigonar, dejar los arranques de las {len(COL)} columnas: {fe(cb['barras'])} con pata de 25 cm."]),
         ("COLUMNAS (E3)", [f"15 x 15, {fe(cb['barras'])}, estribos de {cb['estribo'][0]} cada {cb['estribo'][1]} cm. De +0,30 a +2,785; las 2 del IPN, hasta +2,985 (arriba del encadenado).", "Primero se levanta el muro, dejando el hueco de la columna; despues se llena.",
                            "Cada 3 hiladas, 2 hierros de 4,2 de 1 m que cruzan la columna y entran 50 cm en la junta de cada lado.", "Arriba, los 4 hierros doblan 20 cm dentro del encadenado."]),
         ("ENCADENADO (E4)", [f"15 x 20, de +2,785 a +2,985, sobre todos los muros. Abajo {fe(eb['abajo'])} ({eb['abajo_frente_fondo'][0]} en el frente y el fondo), arriba {fe(eb['arriba'])}.", f"Fondo del estar: 15 x 30 (de +2,785 a +3,085), {fe(e3['abajo'])} abajo y {fe(e3['arriba'])} arriba, estribos cada {e3['estribo'][1]}.",
                              f"Estribos de {eb['estribo'][0]} cada {eb['estribo'][1]} cm; cada {eb['estribo_apoyo'][1]} cm en los 50 cm de cada lado de cada columna.", "Refuerzo arriba: 1 hierro de 10 de 2 m centrado sobre la columna del medio del frente.",
                              "En esquinas y encuentros, los hierros doblan 40 cm dentro del otro tramo.", "Antes de hormigonar, dejar un hierro de 6 por cada tirante y por cada apoyo (E7): ata el techo contra el viento."]),
         ("TECHO (E7)", ["Madera: eucalipto grandis clase 2, seca. Tirantes de 2x6 de una sola pieza, cada 60 cm.", "Cada tirante se ata al hierro que sale del encadenado, en cada muro donde apoya.",
                         f"Vigas de entrada y de patio: 2 tirantes de 2x6 juntos, clavados cada 30 cm, apoyados {round(APOYO_VM*100)} cm en cada muro.", "IPN 220: placa de apoyo y 2 bulones en cada punta. Cada tirante va fijado al ala de arriba del IPN.",
                        "La atadura de hierro de 6 pasa sobre una planchuela de 3 x 25 mm: no aprieta directo la madera.", "El cielorraso de fenolico de 18 va clavado a cada tirante, cada 15 cm en los bordes de cada placa: hace de diafragma y lleva el viento a los muros."]),
         ("HORMIGON", ["Resistencia H-20 como minimo: el reglamento no admite menos para hormigon armado. El calculo cuenta solo 15 MPa, del lado seguro.",
                       f"Hecho en obra: {BOLSAS} bolsas de cemento de 25 kg por m3 ({BOLSAS*25} kg), 0,7 t de arena y 1 t de piedra. Poca agua: que no chorree.", "Compactar con varilla o vibrador. Mantenerlo mojado 7 dias.",
                       "Recubrimiento de los hierros: 6 cm en pilotines, 5 cm abajo en las vigas de fundacion, 3 cm en el resto."]),
         ("ALREDEDOR DE LA CASA", ["Vereda perimetral con pendiente hacia afuera y desagues lejos de los muros: la arcilla no se tiene que mojar."])]
import textwrap
NO = Dib(*ORIGEN["notas"]); capa("S-TEXTO"); NO.T(0, 0.45, "NOTAS DE OBRA", 0.22)
ANCHO_N = 57                                           # letras por renglón: a 9 cm de alto, una letra ocupa unos 7,3 cm. Tres columnas de 4,5 m
BLOQ = [(tit, [r for t in lineas for r in textwrap.wrap("- "+t, ANCHO_N, subsequent_indent="  ")]) for tit, lineas in NOTAS]
ITEMS = [it for tit, rs in BLOQ for it in [("t", tit)]+[("r", r) for r in rs]+[("g", "")]]      # título, renglones y un espacio; el texto corre de una columna a la otra
PASO = {"t": 0.22, "r": 0.18, "g": 0.11}; lim = sum(PASO[k] for k, _ in ITEMS)/3+0.1; y = 0.0; ncol = 0; ALTO_N = 0.0
for k, t_ in ITEMS:
    if ncol < 2 and k != "g" and (k == "t" or t_.startswith("- ")) and (-y > lim or (k == "t" and -y > lim-0.6)): ncol += 1; y = 0.0     # columna siguiente, solo al empezar un punto (un título no queda solo al pie)
    if k == "g":
        y -= PASO[k] if y else 0.0; continue
    NO.T(4.5*ncol, y, t_, 0.12 if k == "t" else 0.09); y -= PASO[k]; ALTO_N = max(ALTO_N, -y)
if ALTO_N > 7.9: print(f"OJO: las notas de obra miden {ALTO_N:.2f} m de alto y la ventana de la lamina E8 admite 7,90")

# ── ejecutar ──
for n, c in CAPAS.items(): una("execute", {"command": "layer.new", "params": {"name": n, "color": c}})
una("execute", {"command": "layer.set", "params": {"name": "00-GRILLA-ESTRUCTURA", "locked": False}})
viejos = []
for n in CAPAS:
    try: viejos += [e['handle'] for e in json.loads(una("query_entities", {"layer": n, "limit": 5000})[0]['text'])['entities']]
    except Exception: pass
for i in range(0, len(viejos), 400): lote([("erase", {"handles": viejos[i:i+400]})])
lote([("purge", {"type": "blocks", "names": "EST-*"})]); cad.asegurar_grilla()            # las definiciones viejas, ya sin instancias
for nombre, cmds, solidos in BLOQUES:                                 # definir los bloques antes de insertarlos
    lote([("layer.current", {"name": "0"})]); rb = lote(cmds)
    hs = [h for x in rb if isinstance(x, dict) for h in (x.get('handles') or [x['handle']] if 'handle' in x or 'handles' in x else [])]      # line devuelve 'handles'
    hs += [x['handle'] for x in lote([("hatch", {"handles": [rb[i]['handle']], "pattern": "SOLID"}) for i in solidos]) if isinstance(x, dict) and 'handle' in x]
    lote([("block", {"name": nombre, "base": list(ORIGEN_B), "handles": hs, "keep": "delete"})])
    print('bloque', nombre, len(hs), 'piezas')
res = lote(C)
for capa_ in sorted({c_ for _, c_ in SOLIDO}):
    hs = [res[i]['handle'] for i, c_ in SOLIDO if c_ == capa_ and isinstance(res[i], dict) and 'handle' in res[i]]
    if hs: lote([("layer.current", {"name": capa_})]+[("hatch", {"handles": [h], "pattern": "SOLID"}) for h in hs])
lote([("layer.current", {"name": "A-MUROS"})])
una("execute", {"command": "layer.set", "params": {"name": "00-GRILLA-ESTRUCTURA", "locked": True}})
una("save", {})
print('entidades', len(C)); print('vigas de fundacion', round(lfund, 1), 'm; encadenado', round(largo, 1), 'm; hormigon', round(m3t, 2), 'm3; ataduras', ATADURAS)
for f in filas: print(' | '.join(f))
for r in RESUMEN: print(' | '.join(r))
print('FALTA COMPRAR', FALTA)
if len(sys.argv) > 1:
    for n, (x0, y0, x1, y1) in VENTANA.items():
        for k in una("render", {"window": [[x0, y0], [x1, y1]], "width": 2200}):
            if k.get('type') == 'image': open(os.path.join(sys.argv[1], f"_e_{n}.png"), 'wb').write(base64.b64decode(k['data']))
