"""Propuesta de decks y cotas de nivel sobre la planta nueva de casa_campito.dwg (ventana abierta de CADCraft).
Borra y vuelve a dibujar las capas DECKS, NIVELES y D-NIVELES (detalle 5, corte de niveles).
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
for n, c in (("X-DECKS", "52"), ("X-PERGOLA", "32"), ("T-NIVELES", "2"), ("D-NIVELES", "7")):
    llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": "layer.new", "params": {"name": n, "color": c}}}}])
viejos = [e['handle'] for L_ in ("X-DECKS", "X-PERGOLA", "T-NIVELES", "D-NIVELES") for e in q(L_)]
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
PL([(-0.075, F), (-5.1, F), (-5.1, 6.9), (9.525, 6.9), (9.525, 3.075), (7.275, 3.075), (7.275, N), (-0.075, N)])       # deck oeste + norte + patio, una sola pieza
R(-3.15, 0.15, -1.95, 1.2); T(-2.55, 0.62, "parrilla", 0.1, "C")
R(9.15, 3.75, 9.525, 4.95); T(9.34, 4.35, "banco", 0.1, "C", 1.5708)
R(7.275, F, 9.525, 1.725); R(6.0, -1.5, 10.8, F); L((5.7, F), (5.7, -2.7), (11.1, -2.7), (11.1, F)); T(8.4, -2.45, "ENTRADA: escalones grandes", 0.14, "C")   # medidas que dejó el usuario el 2026-12-07                                              # entrada: descanso y dos escalones
T(-2.55, 3.6, "DECK OESTE", 0.14, "C"); T(3.6, 6.3, "DECK NORTE", 0.14, "C"); T(8.4, 5.3, "PATIO", 0.14, "C")
capa("X-PERGOLA")                                       # pérgola baja al oeste: tirantes 2x6" cada 60 hacia afuera + listones 2x1" uno sí, uno no
PY = [0.6*k for k in range(12)]+[6.85]; PX0, PX1 = -5.05, -0.125        # cubre todo el deck oeste (pedido del 2026-12-07)
for y in PY: R(PX0, y-0.025, PX1, y+0.025)
R(PX0-0.05, F, PX0, 6.9); R(PX1, F, PX1+0.05, 6.9)                                                               # carrera sobre postes y solera contra el muro
for px, py in [(PX0-0.10, y) for y in (0, 2.4, 4.8, 6.85)]+[(PX1, 6.85)]: R(px, py-0.05, px+0.10, py+0.05); L((px, py-0.05), (px+0.10, py+0.05)); L((px, py+0.05), (px+0.10, py-0.05))
for i in range(50): L((PX1-0.025-0.10*i, F), (PX1-0.025-0.10*i, 6.9))
T(-2.55, 5.4, "PERGOLA +2,55", 0.12, "C")
capa("T-NIVELES")
nivel(3.6, 2.6, NPT, "piso interior"); nivel(10.9, 4.0, NPT); nivel(10.2, 1.1, NPT); nivel(8.2, 2.4, NPT)
nivel(-3.4, 4.4, DECK, "deck"); nivel(2.0, 6.25, DECK); nivel(8.0, 4.3, DECK)
nivel(7.7, 1.0, NPT, "descanso"); nivel(6.6, -0.8, DECK); nivel(6.6, -2.1, DECK/2)
nivel(-6.3, 6.4, 0, "terreno"); nivel(8.0, -3.3, 0); nivel(4.0, 7.6, 0)
# ── detalle 5: corte de niveles por un muro exterior con deck (1:1; u = 0 en el eje del muro, afuera a la izquierda) ──
DX, DY = 33.6, -10.3
D = lambda u, z: (DX+u, DY+z)
capa("D-NIVELES")
def r2(u0, z0, u1, z1): R(*D(u0, z0), *D(u1, z1))
def l2(*p): L(*[D(*a) for a in p])
def ray(u, z, pat, esc=1): C.append(("hatch", {"points": [P(*D(u, z))], "pattern": pat, "scale": esc}))
def t2(u, z, t, h=0.035, j="L"): T(*D(u, z), t, h, j)
def nota(u, z, tu, tz, t, j="L"): l2((u, z), (tu, tz)); t2(tu+(0.02 if j == "L" else -0.02), tz-0.012, t, 0.03, j)
r2(-0.075, 0, 0.075, VIGA); ray(0, 0.15, "SOLID")                              # viga de fundación 15 x 30
z3 = VIGA+3*HIL
for k in range(3): r2(-0.075, VIGA+k*HIL, 0.075, VIGA+(k+1)*HIL)               # 3 hiladas de ladrillo común
r2(-0.075, z3, 0.075, 1.15); ray(0, 0.9, "ANSI31", 0.012); l2((-0.12, 1.15), (0.12, 1.15))
l2((-2.1, 0), (-0.075, 0)); l2((0.075, 0), (1.5, 0))                           # terreno
piso = [(NPT-0.15, "relleno compactado + film"), (NPT-0.05, "contrapiso 10 cm"), (NPT-0.02, "carpeta 3 cm"), (NPT, "piso de madera 2 cm")]
for z, _ in piso: l2((0.075, z), (1.5, z))
l2((1.5, 0), (1.5, NPT))
r2(-1.9, DECK-0.025, -0.10, DECK)                                              # tablas del deck
for u in (-0.4, -1.0, -1.6): r2(u-0.025, DECK-0.15, u+0.025, DECK-0.025); l2((u-0.025, DECK-0.15), (u+0.025, DECK-0.025))   # tirantes 2x5"
r2(-1.9, DECK-0.30, -0.3, DECK-0.15)                                           # viga del deck 2x6" (corre hacia afuera)
for u in (-0.5, -1.7): r2(u-0.05, -0.60, u+0.05, DECK-0.30); l2((u-0.05, -0.60), (u+0.05, DECK-0.30))                         # postes enterrados pintados con brea, sin hormigón
r2(-2.2, DECK/2-0.025, -1.9, DECK/2); r2(-2.2, 0, -2.15, DECK/2-0.025)         # escalón
nota(0, 0.15, 0.35, -0.22, "Viga de fundacion 15x30: de 0,00 a +0,30")
nota(0.05, VIGA+0.10, 0.9, 0.22, "3 hiladas de ladrillo comun (21 cm): cajon que contiene el piso")
nota(0.075, z3, 0.35, 0.78, "+0,51 capa aisladora y arranque del muro del 12")
nota(1.0, NPT, 1.1, 0.66, "+0,50 PISO INTERIOR")
for (z, t), tz in zip(piso, (0.30, 0.38, 0.46, 0.54)): nota(1.3, z-0.012, 1.6, tz, t)
nota(-1.2, DECK, -1.3, 0.62, "+0,33 DECK: un escalon (17 cm) bajo el piso interior", "R")
nota(-1.0, DECK-0.09, -1.3, 0.52, 'Tirantes 2x5" cada 60 cm, en las lineas de los tirantes del techo', "R")
nota(-1.2, DECK-0.22, -1.3, -0.20, 'Viga 2x6" sobre postes de madera enterrados 60 cm, pintados con brea (sin hormigon)', "R")
nota(-2.05, DECK/2, -2.3, 0.30, "+0,165 escalon", "R")
nota(-1.95, 0, -2.3, -0.10, "0,00 terreno natural", "R")
t2(-2.9, -0.50, "DETALLE 5 - CORTE DE NIVELES: fundacion, piso interior y deck (propuesta a confirmar con el maestro mayor de obra)", 0.045)
C.append(("layer.current", {"name": "A-MUROS"}))
lote(C)
# ── grilla de la planta: pasa 5 módulos de los decks ──
GX0, GX1, GY0, GY1 = -6.6, 15.6, -4.2, 8.7
def ex(c, p): return llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}}])[1]
for capa_g, d0 in (("00-GRILLA-30", 0.0), ("00-GRILLA-15", 0.15)):
    ex("layer.set", {"name": capa_g, "locked": False})
    v = [e['handle'] for e in q(capa_g)]
    if v: ex("erase", {"handles": v})
    G = [("layer.current", {"name": capa_g})]
    nx, ny = round((GX1-GX0)/0.3), round((GY1-GY0)/0.3)
    G += [("line", {"points": [P(GX0+d0+0.3*i, GY0), P(GX0+d0+0.3*i, GY1)]}) for i in range(nx+(0 if d0 else 1))]
    G += [("line", {"points": [P(GX0, GY0+d0+0.3*j), P(GX1, GY0+d0+0.3*j)]}) for j in range(ny+(0 if d0 else 1))]
    lote(G); ex("draworder", {"handles": [e['handle'] for e in q(capa_g)], "order": "back"}); ex("layer.set", {"name": capa_g, "locked": True})
ex("layer.current", {"name": "A-MUROS"})
llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "save", "arguments": {}}}])
if len(sys.argv) > 1: foto(sys.argv[1], -6.5, -2.4, 14.0, 8.9, 2600)
if len(sys.argv) > 2: foto(sys.argv[2], DX-3.1, DY-0.7, DX+3.6, DY+1.4, 2400)
