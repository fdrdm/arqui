"""Propuesta de decks y cotas de nivel sobre la planta nueva de casa_campito.dwg (ventana abierta de CADCraft).
Borra y vuelve a dibujar las capas X-DECKS, X-PERGOLA y T-NIVELES (el detalle 5 se borró el 2026-12-13).
    python3 herramientas/planta_decks.py [imagen_planta.png] [imagen_detalle.png]"""
import sys, json, base64, os
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
OX, OY = 0.0, 0.0       # casa_campito.dwg: origen en el cruce de los ejes del muro oeste y del frente
NPT, DECK, VIGA, HIL = 0.50, 0.33, 0.30, 0.07          # niveles sobre el terreno (0,00): piso interior, deck, filo de viga, alto de una hilada
def lote(cmds):
    r = llamar([{"jsonrpc": "2.0", "id": i+1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}} for i, (c, p) in enumerate(cmds)])
    for i in range(len(cmds)):
        v = r[i+1]
        if 'error' in v or v.get('result', {}).get('isError'): print('ERR', cmds[i][0], json.dumps(v)[:160])
def q(L):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "query_entities", "arguments": {"layer": L, "limit": 900}}}])[1]
    try: return json.loads(r['result']['content'][0]['text'])['entities']
    except Exception: return []
def foto(ruta, x0, y0, x1, y1, ancho=2400):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "render", "arguments": {"window": [[OX+x0, OY+y0], [OX+x1, OY+y1]], "width": ancho}}}])[1]
    for k in r['result']['content']:
        if k.get('type') == 'image': open(ruta, 'wb').write(base64.b64decode(k['data']))
for n, c in (("X-DECKS", "52"), ("X-PERGOLA", "32"), ("T-NIVELES", "2")):
    llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": "layer.new", "params": {"name": n, "color": c}}}}])
viejos = [e['handle'] for L_ in ("X-DECKS", "X-PERGOLA", "T-NIVELES") for e in q(L_)]
if viejos: lote([("erase", {"handles": viejos})])
C = []
P = lambda x, y: [OX+x, OY+y]
def capa(n): C.append(("layer.current", {"name": n}))
def L(*p): C.append(("line", {"points": [P(*a) for a in p]}))
def PL(p, cerr=True): C.append(("pline", {"vertices": [P(*a) for a in p], "closed": cerr}))
def R(a, b, c, d): C.append(("rectang", {"p1": P(a, b), "p2": P(c, d)}))
def T(x, y, t, h=0.12, j="L", rot=0): C.append(("text", {"at": P(x, y), "text": t, "height": h, "justify": j, "rotation": rot}))
def nivel(x, y, z, nota=""):                           # marca de nivel en planta
    L((x-0.12, y), (x+0.12, y)); L((x, y-0.12), (x, y+0.12)); C.append(("circle", {"center": P(x, y), "radius": 0.08}))
    T(x+0.16, y+0.03, ("+" if z > 0 else "±" if z == 0 else "") + f"{z:.2f}".replace(".", ",") + (" " + nota if nota else ""))
# ── decks: borde al módulo de 60, bajo la línea del alero donde se puede ──
F = -0.075; N = 5.775                                   # caras de afuera del frente y del fondo
capa("X-DECKS")                                           # según el croquis del usuario en la capa fede (2026-12-07), llevado al módulo
PL([(-0.075, F), (-5.1, F), (-5.1, N), (-0.075, N)])        # deck oeste: termina en la línea del muro norte, no llega al voladizo (pedido del 2026-12-13)
PL([(-0.075, N), (-0.075, 6.9), (9.525, 6.9), (9.525, 3.075), (7.275, 3.075), (7.275, N)])  # deck norte + patio, bajo el alero
R(-3.15, 0.15, -1.95, 1.2); T(-2.55, 0.62, "parrilla", 0.1, "C")
R(7.275, F, 9.525, 1.725); R(6.0, -1.5, 10.8, F); L((5.7, F), (5.7, -2.7), (11.1, -2.7), (11.1, F)); T(8.4, -2.45, "ENTRADA: escalones grandes", 0.14, "C")   # medidas que dejó el usuario el 2026-12-07                                              # entrada: descanso y dos escalones
T(-2.55, 3.6, "DECK OESTE", 0.14, "C"); T(3.6, 6.3, "DECK NORTE", 0.14, "C"); T(8.4, 5.3, "PATIO", 0.14, "C")
capa("X-PERGOLA")                                       # pérgola baja al oeste: tirantes 2x6" cada 60 hacia afuera + listones 2x1" uno sí, uno no
PY = [0.6*k for k in range(10)]+[N-0.05]; PX0, PX1 = -5.05, -0.125      # cubre todo el deck oeste (pedido del 2026-12-07), hasta la línea del muro norte
for y in PY: R(PX0, y-0.025, PX1, y+0.025)
R(PX0-0.05, F, PX0, N); R(PX1, F, PX1+0.05, N)                                                               # carrera sobre postes y solera contra el muro
for px, py in [(PX0-0.10, y) for y in (0, 1.9, 3.8, N-0.05)]+[(PX1, N-0.05)]: R(px, py-0.05, px+0.10, py+0.05); L((px, py-0.05), (px+0.10, py+0.05)); L((px, py+0.05), (px+0.10, py-0.05))
for i in range(50): L((PX1-0.025-0.10*i, F), (PX1-0.025-0.10*i, N))
T(-2.55, 4.9, "PERGOLA +2,55", 0.12, "C")
capa("T-NIVELES")
nivel(3.6, 2.6, NPT, "piso interior"); nivel(10.9, 4.0, NPT); nivel(10.2, 1.1, NPT); nivel(8.2, 2.4, NPT)
import geometria as _G; _a, _b = [v for k, *_r in _G.ABERTURAS if k == "P2" for v in _r[2:4]]
R(7.275, _a-0.10, 7.575, _b+0.10); nivel(7.80, (_a+_b)/2, 0.51, "escalon")      # peldaño frente a la mampara P2 (umbral +0,685), 2026-12-31
nivel(-3.4, 4.4, DECK, "deck"); nivel(2.0, 6.25, DECK); nivel(8.0, 4.3, DECK)
nivel(7.7, 1.0, NPT, "descanso"); nivel(6.6, -0.8, DECK); nivel(6.6, -2.1, DECK/2)
nivel(-6.3, 6.4, 0, "terreno"); nivel(8.0, -3.3, 0); nivel(4.0, 7.6, 0)
C.append(("layer.current", {"name": "A-MUROS"}))
lote(C)
def ex(c, p): return llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}}])[1]
# la grilla de la planta es un arreglo del bloque GRILLA-30 en 00-GRILLA-30 y 00-GRILLA-15 (corrida 15 cm); ya no se redibuja acá
ex("layer.current", {"name": "A-MUROS"})
llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "save", "arguments": {}}}])
if len(sys.argv) > 1: foto(sys.argv[1], -6.5, -2.4, 14.0, 8.9, 2600)
