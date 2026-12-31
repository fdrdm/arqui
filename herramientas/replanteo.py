"""Plano para los albañiles (pedido del usuario del 2026-12-28): dónde van los muros y qué vanos dejar.
Dibuja en casa_campito.dwg (ventana abierta de CADCraft), en los lugares que da hojas.py:
  - "replanteo": planta de muros sin muebles, cada vano con su código y cadenas de cotas desde las caras exteriores;
  - "vanos": planilla de vanos (ancho, antepecho y alto de cada uno) y notas;
  - "niveles": esquema de alturas de la mampostería, del terreno al encadenado.
Todo sale de geometria.py (ABERTURAS, MUROS_Y, MUROS_X, TAB). Borra y vuelve a dibujar las capas R-*.
    python3 herramientas/replanteo.py"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
from hojas import ORIGEN
from geometria import Z_COM, ALTO_VANO, ABERTURAS, MUROS_Y, MUROS_X, TAB, DINTEL, NPT, Z_VF, Z_ENC, COL, huecos, E

def lote(cmds):
    out = []
    for k in range(0, len(cmds), 400):
        parte = cmds[k:k+400]
        r = llamar([{"jsonrpc": "2.0", "id": i+1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}} for i, (c, p) in enumerate(parte)])
        for i in range(len(parte)):
            v = r[i+1]; t = v.get('result', {}).get('content', [{}])[0].get('text', '') if 'result' in v else json.dumps(v)
            if 'error' in v or v.get('result', {}).get('isError'): print('ERR', parte[i][0], t[:150])
            try: out.append(json.loads(t))
            except Exception: out.append(t)
    return out
def q(L):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "query_entities", "arguments": {"layer": L, "limit": 2000}}}])[1]
    try: return json.loads(r['result']['content'][0]['text'])['entities']
    except Exception: return []

CAPAS = {"R-MUROS": "8", "R-TABIQUES": "9", "R-COLUMNAS": "5", "R-VANOS": "1", "R-COTAS": "7", "R-TEXTO": "7"}
_hay = [l["name"] for l in json.loads(llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "inspect_drawing", "arguments": {}}}])[1]["result"]["content"][0]["text"])["layers"]]
lote([("layer.new", {"name": n, "color": c}) for n, c in CAPAS.items() if n not in _hay])
viejos = [e['handle'] for n in CAPAS for e in q(n)]
if viejos: lote([("erase", {"handles": viejos})])
coma = lambda v, d=2: f"{v:.{d}f}".replace(".", ",")
c3 = lambda v: coma(v, 3) if round(v*1000) % 10 else coma(v)
cm = lambda v: coma(v, 2 if abs(round(v*100)-v*100) < 1e-6 else 3)      # medidas exactas: 0,675 y no 0,67

class Dib:
    def __init__(s, clave): s.X0, s.Y0 = ORIGEN[clave]; s.C = []
    def p(s, x, y): return [s.X0+x, s.Y0+y]
    def capa(s, n): s.C.append(("layer.current", {"name": n}))
    def L(s, *pts): s.C.append(("line", {"points": [s.p(*a) for a in pts]}))
    def R(s, a, b, c, d): s.C.append(("rectang", {"p1": s.p(a, b), "p2": s.p(c, d)}))
    def T(s, x, y, t, h=0.10, j="L", rot=0): s.C.append(("text", {"at": s.p(x, y), "text": t, "height": h, "justify": j, "rotation": rot}))
    def circ(s, x, y, r): s.C.append(("circle", {"center": s.p(x, y), "radius": r}))
    def cota_x(s, xs, y, h=0.10):                      # cadena horizontal; el texto va del lado de afuera (arriba si y > 0)
        s.capa("R-COTAS"); s.L((xs[0], y), (xs[-1], y)); dy = 0.07 if y > 2.85 else -0.17
        for x in xs: s.L((x-0.06, y-0.06), (x+0.06, y+0.06)); s.L((x, y-0.10), (x, y+0.10))
        chicas = 0
        for a, b in zip(xs, xs[1:]):                   # las cotas chicas se escalonan hacia afuera para que no se pisen
            off = 0
            if b-a < 0.5: chicas += 1; off = (chicas % 2)*0.16*(1 if dy > 0 else -1)
            s.T((a+b)/2, y+dy+off, cm(b-a), h, "C")
    def cota_y(s, ys, x, h=0.10, lado=-1):
        s.capa("R-COTAS"); s.L((x, ys[0]), (x, ys[-1]))
        for y in ys: s.L((x-0.06, y-0.06), (x+0.06, y+0.06)); s.L((x-0.10, y), (x+0.10, y))
        chicas = 0
        for a, b in zip(ys, ys[1:]):
            off = 0
            if b-a < 0.5: chicas += 1; off = (chicas % 2)*0.17*lado
            s.T(x+lado*0.08+(0.07 if lado > 0 else 0)+off, (a+b)/2, cm(b-a), h, "C", 90)

# ══ PLANTA DE MUROS Y VANOS ══
D = Dib("replanteo")
rects = []
for x, l in MUROS_Y.items():
    for a, b in l:
        cur = a
        for h0, h1 in huecos("x", x, a, b)+[(b, b)]:
            if h0 > cur+1e-6: rects.append((x-E, cur, x+E, h0))
            cur = h1
for y, l in MUROS_X.items():
    for a, b in l:
        cur = a
        for h0, h1 in huecos("y", y, a, b)+[(b, b)]:
            if h0 > cur+1e-6: rects.append((cur, y-E, h0, y+E))
            cur = h1
# tabique del 8 (sobre el contrapiso) si toca alguno de los de TAB; el resto es muro de hueco del 12
es_tab = lambda r: any(r[0] < t[2]-1e-6 and t[0] < r[2]-1e-6 and r[1] < t[3]-1e-6 and t[1] < r[3]-1e-6 for t in TAB)
muros = [r for r in rects if not es_tab(r)]; tabs = [r for r in rects if es_tab(r)]
for capa_, rs in (("R-MUROS", muros), ("R-TABIQUES", tabs)):
    hs = [x['handle'] for x in lote([("layer.current", {"name": capa_})]+[("rectang", {"p1": D.p(a, b), "p2": D.p(c, d)}) for a, b, c, d in rs])[1:]]
    lote([("hatch", {"handles": [h], "pattern": "SOLID"}) for h in hs])
D.capa("R-COLUMNAS")
for x, y in COL: D.R(x-E, y-E, x+E, y+E); D.L((x-E, y-E), (x+E, y+E)); D.L((x-E, y+E), (x+E, y-E))
# vanos: línea por el eje del hueco y el código del lado de afuera (o hacia el patio)
D.capa("R-VANOS")
afuera = {("y", 0): -1, ("y", 5.7): 1, ("x", 0): -1, ("x", 12.6): -1, ("y", 1.8): -1, ("y", 3.0): -1, ("x", 7.2): 1, ("x", 9.6): -1}   # V6 adentro del baño, F1 en el hall: afuera no entran
for k, e, c, a, b, ant, donde, carp in ABERTURAS:
    if e == "y": D.L((a, c-E), (a, c+E)); D.L((b, c-E), (b, c+E)); D.L((a, c), (b, c))
    else: D.L((c-E, a), (c+E, a)); D.L((c-E, b), (c+E, b)); D.L((c, a), (c, b))
    if k == "--": continue
    sg = afuera.get((e, c), 1); m = (a+b)/2
    if k in ("PI1", "PI2"): sg = -1 if k == "PI1" else 1
    cx, cy = (m, c+sg*0.42) if e == "y" else (c+sg*0.42, m)
    D.circ(cx, cy, 0.17); D.T(cx, cy-0.055, k, 0.12, "C")
# cadenas de cotas desde las caras exteriores (lo que mide el albañil con la cinta)
F, N, O, ES = -E, 5.7+E, -E, 12.6+E
VA = {k: (a, b) for k, _, _, a, b, *_ in ABERTURAS}
xs_sur = sorted({F, *VA['V1'], *VA['V2'], 7.2+E, 9.6-E, ES})
D.cota_x(xs_sur, -0.75); D.cota_x([O, 7.2, 9.6, ES], -1.25); D.cota_x([O, ES], -1.65)
xs_norte = sorted({O, *VA['P3'], *VA['P4'], *VA['F2'], 7.2+E, 9.6-E, *VA['V5'], ES})
D.cota_x(xs_norte, 6.45); D.cota_x([O, ES], 6.9)
D.cota_y([F, *VA['P5'], N], -0.75); D.cota_y([F, N], -1.25)
D.cota_y([F, 0.15, 0.6, 0.9, 1.35, N], 13.35, lado=1); D.cota_y([F, N], 13.8, lado=1)
D.cota_y([2.925, *VA['P2'], 5.625], 6.7, 0.08, -1)                  # muro estar-patio, del lado del estar: desde la cara del hall hasta la cara interior del fondo
D.cota_y(sorted({2.925, 3.075, *VA['V3'], *VA['V4'], 5.625}), 10.45, 0.08, 1)       # muro dormitorio-patio, del lado del dormitorio
# tabiques y muros interiores, medidos desde las caras interiores (lo que se mide adentro con la cinta)
D.cota_x([7.275, *VA['F1'], 9.525], 3.80, 0.08)                                                   # F1 entre mochetas, desde las caras de las columnas
D.cota_x([6.225, 6.375, 7.125], 2.15, 0.08); D.cota_y([0.075, 0.825, 1.725, 1.875], 5.95, 0.08)            # cubículo de la heladera
D.cota_x([9.675, 10.425, 10.575, 11.325, 11.475, 12.525], 0.80, 0.08)                                      # baño: pasillo y mocheta de la ducha
D.cota_y([0.075, 1.425, 2.325, 2.475, 3.0-E], 11.75, 0.08, -1)                                             # baño: ducha y muro con el dormitorio
D.capa("R-TEXTO")
for x, y, t in ((3.6, 3.0, "ESTAR - COMEDOR - COCINA"), (11.5, 4.35, "DORMITORIO"), (10.55, 1.2, "BANO"), (8.4, 5.35, "PATIO"), (8.4, 2.1, "HALL")):
    D.T(x, y, t, 0.14, "C")
D.T(8.4, 0.9, "ENTRADA", 0.12, "C"); D.T(6.75, 1.25, "heladera", 0.08, "C")
D.T(-1.6, -2.35, "Cotas en metros, a las caras exteriores de los muros terminados sin revoque grueso: muros de ladrillo hueco de 12 + revoques = 15 cm.", 0.11)
D.T(-1.6, -2.6, "Gris oscuro: muros de ladrillo hueco de 12.  Gris claro: tabiques de hueco del 8, sobre el contrapiso.  Cuadrados cruzados: columnas 15 x 15 (ya tienen los hierros).", 0.11)
D.T(-1.6, -2.85, "En rojo, los vanos: cada codigo esta en la planilla con su ancho, antepecho y alto.  Cotas de adentro (cubiculo y bano): desde las caras interiores.", 0.11)
D.T(6.3, 7.6, "REPLANTEO DE MUROS Y VANOS", 0.25, "C")

# ══ PLANILLA DE VANOS ══
V = Dib("vanos")
COLS = [(0.0, "codigo"), (1.0, "donde"), (4.3, "ancho"), (5.5, "antepecho"), (7.0, "alto del vano"), (8.6, "llega a (encad.)"), (10.3, "carpinteria")]
fila = 0.28; y = -0.5
V.capa("R-TEXTO"); V.T(0, 0, "PLANILLA DE VANOS PARA LA MAMPOSTERIA  (medidas del hueco en el muro, en metros)", 0.20)
for xc, t in COLS: V.T(xc, y, t, 0.12)
V.capa("R-COTAS"); V.L((0, y-0.10), (17.0, y-0.10))
for k, e, c, a, b, ant, donde, carp in ABERTURAS:
    y -= fila
    V.capa("R-VANOS" if k != "--" else "R-TEXTO"); V.T(0, y, k if k != "--" else "paso", 0.12)
    V.capa("R-TEXTO")
    for xc, t in ((1.0, donde), (4.3, coma(b-a)), (5.5, c3(ant) if ant else "piso"), (7.0, c3(ALTO_VANO.get(k, DINTEL)-ant)), (8.6, c3(ALTO_VANO.get(k, DINTEL))), (10.3, carp)):
        V.T(xc, y, t, 0.11)
V.capa("R-COTAS"); V.L((0, y-0.12), (17.0, y-0.12))
y -= 0.55
notas = ["NOTAS",
         "1. Todas las alturas se miden desde el PISO TERMINADO (+0,50 sobre el terreno). Marcar en cada columna una linea de nivel a +1,00 del piso y medir desde ahi.",
         "2. Los vanos terminan arriba a 2,285 del piso (+2,785, 12 hiladas de hueco sobre el comun): es el fondo del encadenado, que hace de dintel. No llevan dintel aparte.",
         "   P2 (mampara a recuperar de 2,10) tambien llega arriba: abajo lleva 1 hilada de hueco de 18,5 cm (escalon).",
         "3. Ancho y alto son los del hueco. Las carpinterias COMPRADAS (P1, V3, V4, V5) y la mampara P2: presentarlas antes de levantar y dejar 1 cm de holgura por lado para amurarlas.",
         "4. P1: la puerta comprada mide 2,20 de alto y el vano 2,285: los 8 cm de arriba se cierran con un travesano o tapa del marco.",
         "   Los panos fijos de los costados se hacen a medida, de 2,20. Las puertas placa interiores (PI1, PI2) de 2,00 llevan banderola o tapa arriba.",
         "5. Antepechos: terminar con una hilada de ladrillo comun de canto y pendiente hacia afuera; abajo de la carpinteria, alfeizar con goteron.",
         "6. Los pasos sin carpinteria (estar-hall y hall-pasillo) tambien llegan a 2,285.",
         "7. Muros de ladrillo hueco 12 x 18 x 33 sobre las 2 hiladas de comun; tabiques interiores de hueco del 8 sobre el contrapiso armado."]
for i, t in enumerate(notas): V.T(0, y-0.24*i, t, 0.13 if i == 0 else 0.11)

# ══ NIVELES DE LA MAMPOSTERIA (esquema de un muro, sin escala horizontal) ══
K = Dib("niveles")
z0 = 0.0; zv = Z_VF[1]; zc = Z_COM; zp = NPT; zd = NPT+DINTEL; ze = Z_ENC[1]
K.capa("R-MUROS"); K.R(0, -0.40, 0.15, zv); K.R(0, zv, 0.15, zc)        # viga y 2 hiladas de comun
for k in range(1, 3): K.L((0, zv+0.07*k), (0.15, zv+0.07*k))
K.R(0, zc, 0.15, zp+0.935); K.R(0, zd, 0.15, ze)                       # muro hasta el antepecho de V5 y encadenado
K.capa("R-VANOS"); K.R(0.02, zp+0.935, 0.13, zd)
K.capa("R-COTAS"); K.L((-0.6, 0), (2.6, 0))
niv = [(0, "0,00  terreno natural"), (zv, "+0,30  arriba de la viga de fundacion"), (zc, "+0,44  arriba de las 2 hiladas de comun: capa aisladora"),
       (zp, "+0,50  PISO TERMINADO (nivel de referencia de la planilla)"), (zp+0.935, "piso + 0,935  antepecho V5 (dormitorio)"), (zp+0.90, "piso + 0,90  antepecho F2 (comedor)"),
       (zp+1.00, "piso + 1,00  antepecho V1 y V2 (cocina)"), (zp+1.285, "piso + 1,285  antepecho V3, V4 (dormitorio) y V6 (bano)"), (zd, "piso + 2,285 = +2,785  fondo del encadenado (cabeza de vanos)"),
       (ze, "+2,985  arriba del encadenado (asiento del IPN)")]
ult = -9
for z, t in sorted(niv):                                   # textos escalonados para que no se pisen, con una línea hasta su altura
    zt = max(z, ult+0.16); ult = zt
    K.L((0.15, z), (0.40, z), (0.55, zt)); K.T(0.62, zt-0.04, t, 0.09)
K.capa("R-TEXTO"); K.T(-0.6, ze+0.22, "NIVELES DE LA MAMPOSTERIA", 0.18)

lote(D.C+V.C+K.C+[("layer.current", {"name": "A-MUROS"})])
llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "save", "arguments": {}}}])
print("replanteo: muros", len(muros), "vanos", len(ABERTURAS))
