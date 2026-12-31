"""Pasa en limpio el interior de la planta nueva de casa_campito.dwg en la ventana abierta de CADCraft
(./abrir_cad.sh): muros por tramos entre aberturas, carpinterías con jambas en líneas de tirante (módulo de 60)
y muebles por capa. Borra y vuelve a dibujar A-MUROS, A-MUROS-RELLENO, A-CARPINTERIAS y M-*.
    python3 herramientas/planta_interior.py [imagen_de_control.png]"""
import sys, json, base64, os
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
OX, OY = 0.0, 0.0; E_ = 0.075       # casa_campito.dwg: origen en el cruce de los ejes del muro oeste y del frente
def lote(cmds):
    r = llamar([{"jsonrpc": "2.0", "id": i+1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}} for i, (c, p) in enumerate(cmds)])
    out = []
    for i in range(len(cmds)):
        v = r[i+1]; t = v.get('result', {}).get('content', [{}])[0].get('text', '') if 'result' in v else json.dumps(v)
        if 'error' in v or v.get('result', {}).get('isError'): print('ERR', cmds[i][0], t[:150])
        try: out.append(json.loads(t))
        except Exception: out.append(t)
    return out
def q(L):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "query_entities", "arguments": {"layer": L, "limit": 900}}}])[1]
    try: return json.loads(r['result']['content'][0]['text'])['entities']
    except Exception: return []
P = lambda x, y: [OX+x, OY+y]
MOB = ("M-COCINA", "M-ESTAR", "M-COMEDOR", "M-BANO", "M-DORMITORIO", "M-TEXTO")
viejos = [e['handle'] for e in q('A-MUROS') if e['type'] == 'Polyline']
for L_ in ("A-MUROS-RELLENO", "A-CARPINTERIAS") + MOB: viejos += [e['handle'] for e in q(L_)]
if viejos: print('borrados', lote([("erase", {"handles": viejos})]))
def tramos(a, b, huecos):
    cur = a; out = []
    for h0, h1 in sorted(huecos):
        if h0 > cur+1e-6: out.append((cur, h0))
        cur = h1
    if b > cur+1e-6: out.append((cur, b))
    return out
from geometria import MUROS_Y, MUROS_X, huecos, ABERTURAS          # muros y vanos salen de geometria.py
rajas = [(a, b) for k, _, _, a, b, *_ in ABERTURAS if k in ("V1", "V2")]     # cocina: dos ventanas horizontales
MY = {x: [(a, b, huecos("x", x, a, b)) for a, b in l] for x, l in MUROS_Y.items()}
MX = {y: [(a, b, huecos("y", y, a, b)) for a, b in l] for y, l in MUROS_X.items()}
rects = []
for x, l in MY.items():
    for a, b, h in l: rects += [(x-E_, y0, x+E_, y1) for y0, y1 in tramos(a, b, h)]
for y, l in MX.items():
    for a, b, h in l: rects += [(x0, y-E_, x1, y+E_) for x0, x1 in tramos(a, b, h)]
lote([("layer.current", {"name": "A-MUROS"})])
hs = [r['handle'] for r in lote([("rectang", {"p1": P(a, b), "p2": P(c, d)}) for a, b, c, d in rects])]
lote([("layer.current", {"name": "A-MUROS-RELLENO"})])
hh = []
for r in lote([("hatch", {"handles": [h], "pattern": "SOLID"}) for h in hs]): hh += r['handles']
lote([("draworder", {"handles": hh, "order": "back"})])
print('muros', len(hs))
C = [("layer.current", {"name": "A-CARPINTERIAS"})]; T = []
def L(*p): C.append(("line", {"points": [P(*a) for a in p]}))
def R(a, b, c, d): C.append(("rectang", {"p1": P(a, b), "p2": P(c, d)}))
def circ(x, y, r): C.append(("circle", {"center": P(x, y), "radius": r}))
def capa(n): C.append(("layer.current", {"name": n}))
def txt(x, y, t, rot=0): T.append(("text", {"at": P(x, y), "text": t, "height": 0.08, "justify": "C", "rotation": rot}))
import math
def hoja(hx, hy, cerrada, abierta, r=0.6):                    # hoja abierta + arco de barrido (ángulos en grados)
    a = math.radians(abierta); L((hx, hy), (hx+r*math.cos(a), hy+r*math.sin(a)))
    a0, a1 = sorted((cerrada, abierta)); C.append(("arc", {"center": P(hx, hy), "radius": r, "start": a0, "end": a1}))
def vx(y, x0, x1, parte=()):
    R(x0, y-E_, x1, y+E_); L((x0, y), (x1, y))
    for m in parte: L((m, y-E_), (m, y+E_))
def vy(x, y0, y1, parte=()):
    R(x-E_, y0, x+E_, y1); L((x, y0), (x, y1))
    for m in parte: L((x-E_, m), (x+E_, m))
VA = {k: (a, b) for k, _, _, a, b, *_ in ABERTURAS}
for a, b in rajas: vx(0, a, b, ((a+b)/2,))
vx(1.80, 7.275, 9.525, (7.8, 8.4, 9.0)); hoja(7.8, 1.80, 360, 270); hoja(9.0, 1.80, 180, 270)        # entrada
vx(3.00, *VA['F1'], (7.95, 8.4, 8.85))                                                            # paño fijo al patio, entre mochetas
a_, b_ = VA['P2']; t_ = (b_-a_)/3; vy(7.2, a_, b_, (a_+t_, b_-t_)); hoja(7.2, a_, 90, 0, t_); hoja(7.2, b_, 270, 360, t_)   # mampara de 3 hojas a recuperar (2026-12-30)   # centrada en el patio (eje 4,35), igual que las del dormitorio             # salida del estar al patio
for a, b in (VA['P3'], VA['P4']): vx(5.70, a, b, ((a+b)/2,)); hoja(a, 5.70, 0, 90); hoja(b, 5.70, 180, 90)          # salidas pequeñas al norte, dobles, una por sillón
vx(5.70, 4.2, 6.6, (4.8, 5.4, 6.0))                                                              # paño fijo al norte
vy(0, *VA['P5'], (sum(VA['P5'])/2,)); hoja(0, VA['P5'][0], 90, 180); hoja(0, VA['P5'][1], 270, 180)                           # salida al oeste
vy(12.6, *VA['V3']); vy(12.6, *VA['V4'])                       # baño: dos rajas de 0,45 x 1,00 de 1 hoja (compradas), fuera de la ducha
vx(5.70, 10.175, 12.025, (10.7917, 11.4083))          # dormitorio: la ventana de 3 hojas comprada, 1,85 x 1,35, al norte (al este quedaba detrás de la cabecera)                                       # ventanas alargadas al este
capa("M-COCINA")                                   # todo al módulo de 60: cada cosa ocupa un vano entre tirantes
R(1.2, 0.825, 5.4, 1.725)                             # de oeste a este: barra (2 vanos) - cocina - mesada - bacha - mesada (2 vanos) | paso 0,90 | heladera
for xm in (2.4, 3.0, 3.6, 4.2): L((xm, 0.825), (xm, 0.87)); L((xm, 1.68), (xm, 1.725))
R(4.85, 1.05, 5.35, 1.50); R(4.9, 1.10, 5.3, 1.45); txt(5.1, 0.92, "bacha")
R(3.61, 1.02, 4.19, 1.53); txt(3.9, 0.92, "cocina c/horno")
for cx, cy, r in ((3.77, 1.15, 0.09), (4.03, 1.15, 0.07), (3.77, 1.40, 0.07), (4.03, 1.40, 0.09)): circ(cx, cy, r)
for xt in (3.0, 4.5): txt(xt, 1.25, "mesada")                       # 2026-12-31: cocina y bacha corridas hacia la heladera
txt(1.8, 1.25, "barra (libre abajo)")
for cx, cy in ((1.5, 1.95), (2.1, 1.95), (1.5, 0.60), (2.1, 0.60)): circ(cx, cy, 0.18)
R(6.40, 1.025, 7.10, 1.725); L((6.40, 1.025), (7.10, 1.725)); txt(6.75, 1.40, "heladera")      # cubículo: la heladera (hasta 70 de ancho) contra el tabique norte, abre hacia el sur
C.append(("arc", {"center": P(7.10, 1.025), "radius": 0.70, "start": 180, "end": 270}))
R(6.55, 0.075, 6.95, 0.325); txt(6.75, 0.40, "calefon")                                          # calefón de tiro balanceado en el muro sur (exterior)
capa("M-ESTAR")
for x0 in (2.85,): R(x0, 3.00, x0+0.90, 5.25); R(x0+0.12, 3.12, x0+0.78, 5.13); txt(x0+0.45, 4.1, "sillon chester", 1.5708)
R(0.075, 3.15, 0.425, 5.55); R(0.425, 3.15, 0.525, 5.55)                                              # biblioteca de 35 + bajo de 45 en la pared oeste (2026-12-29: reemplaza al otro chester)
for yp in (3.75, 4.95): L((0.075, yp), (0.425, yp))
R(0.095, 3.745, 0.14, 4.975); txt(0.30, 4.36, "biblioteca y tele", 1.5708)
R(1.80, 3.75, 2.40, 4.50); txt(2.10, 4.10, "mesita")
R(1.80, 5.025, 2.40, 5.525); circ(2.10, 5.275, 0.075); txt(2.10, 4.90, "salamandra")
capa("M-COMEDOR")
R(4.65, 3.15, 6.15, 4.80); txt(5.40, 3.95, "mesa")
for cx, cy in ((5.025, 3.00), (5.775, 3.00), (5.025, 4.95), (5.775, 4.95), (4.50, 3.60), (4.50, 4.35), (6.30, 3.60), (6.30, 4.35)): R(cx-0.21, cy-0.21, cx+0.21, cy+0.21)
capa("M-BANO")                                     # pared norte: inodoro | mocheta | ducha escocesa. Pared sur: mueble con bacha y toallero
R(11.475, 1.425, 12.525, 2.325); L((11.475, 1.425), (12.525, 2.325)); L((11.475, 2.325), (12.525, 1.425)); txt(12.0, 1.60, "ducha escocesa")
L((11.475, 1.40), (11.925, 1.40)); L((11.475, 1.425), (11.925, 1.425)); hoja(12.525, 1.425, 180, 270)      # mampara: paño fijo + puerta de 60
circ(12.0, 1.875, 0.12)                                                                                  # lluvia
for yj in (1.65, 1.875, 2.10): circ(11.475, yj, 0.03); circ(12.525, yj, 0.03)                            # chorros laterales enfrentados
R(10.75, 1.625, 11.15, 2.325); R(10.78, 2.07, 11.12, 2.325); txt(10.95, 1.50, "inodoro intelig.")
R(9.675, 0.075, 11.475, 0.525); circ(10.575, 0.30, 0.17); txt(10.0, 0.30, "mueble")
R(11.70, 0.075, 12.30, 0.135); txt(12.0, 0.25, "toallero")
capa("M-DORMITORIO")
R(10.575, 2.475, 12.525, 3.075); L((10.60, 3.02), (11.60, 3.02)); L((11.50, 3.05), (12.50, 3.05)); txt(11.55, 2.75, "placard corredizo")
R(10.625, 3.675, 12.525, 5.025); L((12.05, 3.675), (12.05, 5.025)); txt(11.3, 4.35, "cama")
R(9.675, 3.85, 10.025, 5.55); R(10.025, 3.85, 10.075, 5.55); R(9.695, 3.875, 9.74, 4.875); txt(9.86, 4.70, "mueble y tele", 1.5708)   # 2026-12-31: muro ciego, mueble como el del living                                                   # tele de 49" entre las rajas V3 y V4, frente a la cama                     # centrada en el eje 4,35, cabecera al este
R(12.20, 3.30, 12.50, 3.60); R(12.20, 5.10, 12.50, 5.40)                                                          # mesas de luz
lote(C); lote([("layer.current", {"name": "M-TEXTO"})]+T+[("layer.current", {"name": "A-MUROS"})])
llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "save", "arguments": {}}}])
if len(sys.argv) > 1:
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "render", "arguments": {"window": [[OX-1.0, OY-1.0], [OX+13.6, OY+6.7]], "width": 2600}}}])[1]
    for k in r['result']['content']:
        if k.get('type') == 'image': open(sys.argv[1], 'wb').write(base64.b64decode(k['data']))
