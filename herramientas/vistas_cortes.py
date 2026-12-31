"""Vistas y cortes de casa_campito.dwg (ventana abierta de CADCraft, ./abrir_cad.sh).
Borra y vuelve a dibujar las capas V-* (vistas), C-* (cortes) y T-CORTES (marcas de corte en la planta).
Cada dibujo va en el recuadro de su lámina: la posición sale de hojas.py (ORIGEN). Alturas sobre el terreno (0,00).
    python3 herramientas/vistas_cortes.py [carpeta_para_imagenes_de_control]"""
import sys, json, base64, os, math
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
from hojas import ORIGEN, VENTANA
import cad

# ── medidas ──
E, T = 0.075, 5.775                       # medio muro; cara de afuera del fondo
NPT, DECK = 0.50, 0.33                    # piso interior y decks
P = 0.056                                 # pendiente del techo (sube hacia el fondo, norte)
zb = lambda y: NPT+2.60+P*(y+E)           # cara de abajo de los tirantes: 2,60 sobre el piso en la cara del frente
from geometria import DINTEL as _DINTEL, Z_COM
DIN = NPT+_DINTEL                         # dintel de puertas y ventanas (fondo del encadenado: +2,785 desde el 2026-12-29)
RAJ = (NPT+1.00, DIN)                # ventanas de la cocina: sobre la mesada (0,90 + 10) hasta el dintel; el 2026-12-13 se bajaron de 1,10 a 1,00
COM = NPT+0.90                            # antepecho de la ventana del comedor al norte
ANT = NPT+0.935                           # antepecho de la ventana del dormitorio al norte: la de 3 hojas comprada, 1,85 x 1,35, arriba en el dintel
BAN = NPT+1.285                           # antepecho de las ventanitas del baño (0,45 x 1,00, compradas): arriba en el dintel
BANO = [(0.15, 0.6), (0.9, 1.35)]         # ventanitas del baño en el muro este, fuera de la ducha (2026-12-28)
Y0, Y1 = -0.869, 6.925                    # largo de los tirantes: alero del fondo de 1,20 desde el muro (decidido con el estudio de sol; antes 7,403)
CUMB = zb(Y1+0.10)+0.277                  # punto más alto de la chapa
from geometria import ABERTURAS as _AB
VA = {k: (a, b) for k, _, _, a, b, *_ in _AB}            # vanos por código, de geometria.py
rajas = [VA["V1"], VA["V2"]]          # cocina: dos ventanas horizontales (pedido del 2026-12-13; antes 4 rajas verticales)
PZ = NPT+2.05                             # pérgola del oeste: cara de abajo de sus tirantes, a la altura de los dinteles
PX0, PX1 = -5.05, -0.125                  # del poste al muro: cubre todo el deck oeste
XA, XB, YC = 5.1, 11.0, 4.35               # cortes: A-A y B-B transversales (miran al este), C-C longitudinal (mira al norte)

CAPAS = {"00-GRILLA-VISTAS": "9", "C-SOL": "40", "V-MUROS": "7", "V-TECHO": "42", "V-CARPINTERIAS": "4", "V-DECKS": "52", "V-TERRENO": "8", "V-PERGOLA": "32", "V-NIVELES": "2", "V-TEXTO": "7",
         "C-CORTE": "7", "C-RELLENO": "8", "C-VISTO": "8", "C-TECHO": "42", "C-CARPINTERIAS": "4", "C-DECKS": "52", "C-MUEBLES": "30", "C-PERGOLA": "32",
         "C-TERRENO": "8", "C-NIVELES": "2", "C-TEXTO": "7", "T-CORTES": "1", "E-TIRANTES": "42"}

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

C = []; RAYAR = []                        # comandos; índices de los contornos cortados que se rayan
def capa(n): C.append(("layer.current", {"name": n}))
class Dib:
    """Un dibujo: u horizontal (x de la planta o y de la planta), z vertical. su = -1 lo espeja (vistas norte y oeste)."""
    def __init__(s, X0, Y0, su=1): s.X0, s.Y0, s.su = X0, Y0, su
    def p(s, u, z): return [s.X0+s.su*u, s.Y0+z]
    def L(s, *pts): C.append(("line", {"points": [s.p(*a) for a in pts]}))
    def R(s, u0, z0, u1, z1): C.append(("rectang", {"p1": s.p(u0, z0), "p2": s.p(u1, z1)})); return len(C)-1
    def PL(s, pts): C.append(("pline", {"vertices": [s.p(*a) for a in pts], "closed": True})); return len(C)-1
    def T(s, u, z, t, h=0.10, j="L"): C.append(("text", {"at": s.p(u, z), "text": t, "height": h, "justify": j, "rotation": 0}))
    def circ(s, u, z, r): C.append(("circle", {"center": s.p(u, z), "radius": r}))
    def ab(s, u0, u1, z0, z1, pan, fil, c, rep=True):            # carpintería de vidrio repartido vista de frente
        capa(c); s.R(u0, z0, u1, z1); m = 0.04; s.R(u0+m, z0+m, u1-m, z1-m); w = (u1-u0)/pan
        for i in range(1, pan):
            for d in (-0.02, 0.02): s.L((u0+i*w+d, z0+m), (u0+i*w+d, z1-m))
        if rep and w >= 0.45:
            for i in range(pan): s.L((u0+(i+.5)*w, z0+m), (u0+(i+.5)*w, z1-m))
        for k in range(1, fil): zk = z0+(z1-z0)*k/fil; s.L((u0+m, zk), (u1-m, zk))
    def nivel(s, u, z, c, nota="", lado=1):            # marca de nivel: triángulo apoyado en la altura + texto
        capa(c); d = lado*s.su
        C.append(("line", {"points": [[s.X0+s.su*u, s.Y0+z], [s.X0+s.su*u+d*0.75, s.Y0+z]]}))
        x = s.X0+s.su*u+d*0.30
        C.append(("pline", {"vertices": [[x, s.Y0+z], [x-0.07, s.Y0+z+0.11], [x+0.07, s.Y0+z+0.11]], "closed": True}))
        t = ("±" if abs(z) < 1e-9 else "+")+f"{z:.2f}".replace(".", ",")+(" "+nota if nota else "")
        C.append(("text", {"at": [x+d*0.12 if d > 0 else x-0.12, s.Y0+z+0.03], "text": t, "height": 0.10, "justify": "L" if d > 0 else "R", "rotation": 0}))
    def incl(s, y0, y1, dz, alto):                     # pieza que sigue la pendiente (u = y de la planta)
        return s.PL([(y0, zb(y0)+dz), (y1, zb(y1)+dz), (y1, zb(y1)+dz+alto), (y0, zb(y0)+dz+alto)])
    def rayar(s, i): RAYAR.append(i)
    def arco(s, u, z, r, a0, a1):                      # arco en grados, antihorario; se espeja con el dibujo
        if s.su < 0: a0, a1 = 180-a1, 180-a0
        C.append(("arc", {"center": s.p(u, z), "radius": r, "start": a0 % 360, "end": a1 % 360}))
    def grilla(s, u0, u1, z0, z1):                     # grilla de 30 cm, la misma de la planta (en x o en y) y desde el terreno en altura
        capa("00-GRILLA-VISTAS"); n0, n1, m0, m1 = round(u0/0.3), round(u1/0.3), round(z0/0.3), round(z1/0.3)
        C.append(cad.grilla(s.p(0.3*n0, 0.3*m0), s.p(0.3*n1, 0.3*m1)))      # un arreglo del bloque GRILLA-30, el mismo de las plantas
    def titulo(s, u, t, sub=""):
        C.append(("text", {"at": [s.X0+s.su*u, s.Y0-0.75], "text": t, "height": 0.22, "justify": "C", "rotation": 0}))
        if sub: C.append(("text", {"at": [s.X0+s.su*u, s.Y0-1.05], "text": sub, "height": 0.10, "justify": "C", "rotation": 0}))

def pergola_x(d, c, corte=False):                      # pérgola vista de frente o de fondo (u = x), o cortada (corte C-C)
    capa(c); d.R(PX0, PZ, PX1, PZ+0.15); d.R(PX0-0.05, PZ, PX0, PZ+0.15); d.R(PX1, PZ, PX1+0.05, PZ+0.15)
    for i in range(50): d.R(PX1-0.05-0.10*i, PZ+0.15, PX1-0.10*i, PZ+0.175)
    d.R(PX0-0.10, -0.80 if corte else 0, PX0, PZ)
    if not corte: d.R(PX1, 0, PX1+0.10, PZ)            # poste del extremo norte, donde ya no hay muro
    if corte: d.T(PX0-0.2, -0.75, "poste enterrado 80 cm, con brea", 0.08, "R")
def arbol(d):                                          # YA NO SE USA: los árboles son bloques que bajó el usuario, en las capas V-ARBOL (vistas) y X-ARBOL (planta), que este script no toca
    # arce negundo del croquis: tronco en x = -6,16, copa de 4,5 de radio (altura supuesta: 10 m)
    capa("V-ARBOL"); cx = -6.16
    d.L((cx-0.34, 0), (cx-0.24, 0.5), (cx-0.21, 1.3), (cx-0.26, 1.9)); d.L((cx+0.36, 0), (cx+0.25, 0.5), (cx+0.22, 1.2), (cx+0.30, 1.75))
    ramas = [[(-0.26, 1.9), (-0.9, 2.9), (-1.9, 3.8), (-2.9, 4.6), (-3.5, 5.4)], [(-0.06, 2.3), (-0.75, 3.2), (-1.7, 4.2), (-2.65, 4.9)],
             [(-0.06, 2.3), (-0.25, 3.6), (-0.7, 5.2), (-0.9, 6.9), (-0.6, 8.3)], [(0.08, 2.25), (0.3, 3.5), (0.9, 5.0), (1.5, 6.6), (1.4, 7.9)],
             [(0.08, 2.25), (0.5, 3.1), (1.4, 4.1), (2.5, 5.0), (3.3, 5.3)], [(0.30, 1.75), (1.2, 2.7), (2.4, 3.6), (3.6, 4.2)],
             [(-1.9, 3.8), (-2.1, 5.0), (-2.6, 6.2)], [(-0.7, 5.2), (-1.6, 6.3), (-2.0, 7.4)], [(0.9, 5.0), (0.2, 6.3), (0.1, 7.6)], [(1.4, 4.1), (2.2, 5.6), (2.6, 6.9)],
             [(2.4, 3.6), (3.1, 3.7), (3.9, 3.5)], [(-2.9, 4.6), (-3.6, 4.5), (-4.1, 4.1)]]
    for r in ramas: d.L(*[(cx+a, b) for a, b in r])
    n = 17; rad = [1.25, 0.95, 1.4, 1.05, 1.3, 0.9, 1.2, 1.45, 1.0, 1.3, 0.95, 1.35, 1.1, 0.9, 1.3, 1.0, 1.2]
    for k in range(n):                                 # copa: lóbulos sobre una elipse de 4,5 x 3,9
        t = 360*k/n+7; r = rad[k]; a, b = 4.5-r*0.8, 3.9-r*0.8
        d.arco(cx+a*math.cos(math.radians(t)), 6.0+b*math.sin(math.radians(t)), r, t-80, t+80)
    for u, z, r, t in ((-1.6, 6.4, 1.0, 100), (1.3, 6.9, 0.9, 60), (0.2, 5.0, 1.1, 250), (-2.3, 4.9, 0.8, 200), (2.3, 4.9, 0.9, 330), (-0.3, 8.0, 0.8, 80)):
        d.arco(cx+u, z, r, t-55, t+55)                 # follaje interior
    d.T(cx, 6.0, "arce negundo", 0.12, "C")

# ══ VISTA SUR (frente): debajo de la planta, alineada en x ══
S = Dib(*ORIGEN['sur']); S.grilla(-11.1, 14.1, -0.9, 10.2)
zt = zb(Y0-0.05)
capa("V-TERRENO"); S.L((-11.5, 0), (15.5, 0)); S.L((-E, 0.30), (5.7, 0.30)); S.L((11.1, 0.30), (12.675, 0.30))
capa("V-MUROS"); S.R(-E, 0, 7.275, zt); S.R(9.525, 0, 12.675, zt); S.L((7.275, DIN), (9.525, DIN))
for a, b in rajas: S.ab(a, b, RAJ[0], RAJ[1], 2, 1, "V-CARPINTERIAS", False)
S.ab(7.275, 7.8, NPT, DIN, 1, 3, "V-CARPINTERIAS", False); S.ab(7.8, 9.0, NPT, DIN, 2, 3, "V-CARPINTERIAS"); S.ab(9.0, 9.525, NPT, DIN, 1, 3, "V-CARPINTERIAS", False)   # P1: 2 hojas compradas + 2 paños fijos
capa("V-TECHO"); S.R(-0.625, zt, 13.225, zt+0.15); S.R(-0.74, zt+0.15, 13.34, zt+0.26); S.R(-0.74, zt+0.26, 13.34, CUMB)
capa("V-DECKS"); S.R(-5.1, 0.03, -E, DECK); S.L((-5.1, DECK-0.025), (-E, DECK-0.025)); S.R(-3.15, DECK, -1.95, DECK+0.90); S.T(-2.55, DECK+0.4, "parrilla", 0.08, "C")
S.R(5.7, 0, 11.1, 0.17); S.R(6.0, 0.03, 10.8, DECK); S.L((6.0, DECK-0.025), (10.8, DECK-0.025)); S.R(7.275, DECK, 9.525, NPT)
pergola_x(S, "V-PERGOLA")
S.nivel(13.6, 0, "V-NIVELES", "terreno"); S.nivel(13.6, NPT, "V-NIVELES", "piso interior"); S.nivel(13.6, zt+0.26, "V-NIVELES", "borde de chapa"); S.nivel(13.6, CUMB, "V-NIVELES", "cumbrera")
S.nivel(-5.4, DECK, "V-NIVELES", "deck", -1); S.nivel(-5.5, PZ, "V-NIVELES", "pergola", -1)
capa("V-TEXTO"); S.titulo(6.3, "VISTA SUR (frente)")

# ══ VISTA NORTE (fondo): arriba de la planta, espejada porque se mira desde el norte (el oeste queda a la derecha) ══
N = Dib(*ORIGEN['norte'], -1); N.grilla(-11.1, 14.1, -0.9, 10.2)
zn = zb(Y1+0.05)
capa("V-TERRENO"); N.L((-11.5, 0), (15.5, 0))
capa("V-MUROS"); N.R(-E, 0, 7.275, zn); N.R(9.525, 0, 12.675, zn); N.L((7.275, zb(3.075)+0.15), (9.525, zb(3.075)+0.15)); N.L((7.275, DIN), (9.525, DIN))
for k in ("P3", "P4"): N.ab(*VA[k], NPT, DIN, 2, 3, "V-CARPINTERIAS")
N.ab(4.2, 6.6, COM, DIN, 4, 1, "V-CARPINTERIAS", False); N.ab(*VA["F1"], NPT, DIN, 4, 3, "V-CARPINTERIAS", False); N.ab(10.175, 12.025, ANT, DIN, 3, 2, "V-CARPINTERIAS")   # dormitorio
capa("V-TECHO"); N.R(-0.625, zn, 13.225, zn+0.15); N.R(-0.74, zn+0.15, 13.34, zn+0.26)
capa("V-DECKS"); N.R(-5.1, 0.03, 9.525, DECK); N.L((-5.1, DECK-0.025), (9.525, DECK-0.025)); N.R(-3.15, DECK, -1.95, DECK+0.90)
capa("V-TERRENO"); N.L((9.525, 0.30), (12.675, 0.30))
pergola_x(N, "V-PERGOLA")
N.nivel(13.6, 0, "V-NIVELES", "terreno", 1); N.nivel(13.6, NPT, "V-NIVELES", "piso interior", 1); N.nivel(13.6, zn+0.26, "V-NIVELES", "borde de chapa", 1); N.nivel(-5.4, DECK, "V-NIVELES", "deck", -1)
capa("V-TEXTO"); N.titulo(6.3, "VISTA NORTE (fondo)", "mirando desde el norte: el oeste queda a la derecha")

# ══ VISTAS ESTE Y OESTE: a los costados de la planta (u = y de la planta) ══
def lado(d, oeste):
    capa("V-TERRENO"); d.L((-4.0, 0), (9.4, 0))
    capa("V-MUROS"); d.PL([(-E, 0), (T, 0), (T, zb(T)), (-E, zb(-E))])
    capa("V-TECHO"); d.incl(Y0, Y1, 0, 0.15); d.incl(Y0-0.05, Y0, 0, 0.15); d.incl(Y1, Y1+0.05, 0, 0.15)
    d.incl(Y0-0.095, Y1+0.095, 0.15, 0.11); d.incl(Y0-0.12, Y1+0.10, 0.257, 0.02)
    if oeste:
        d.ab(*VA["P5"], NPT, DIN, 2, 3, "V-CARPINTERIAS")
        capa("V-DECKS"); d.R(-E, 0.03, 5.775, DECK); d.L((-E, DECK-0.025), (5.775, DECK-0.025)); d.R(5.775, 0.03, 6.9, DECK);   # el deck oeste termina en la línea del muro norte; detrás asoma el deck norte
        d.R(0.15, DECK, 1.2, DECK+0.90); d.T(0.675, DECK+0.4, "parrilla", 0.08, "C"); d.R(-2.7, 0, -E, 0.17); d.R(-1.5, 0.03, -E, DECK)
        capa("V-PERGOLA"); d.R(-E, PZ, 5.775, PZ+0.15); d.R(-E, PZ+0.15, 5.775, PZ+0.175)
        for y in (0, 2.4, 4.8, 6.85): d.R(y-0.05, 0, y+0.05, PZ)
        d.nivel(7.3, DECK, "V-NIVELES", "deck", 1); d.nivel(7.3, PZ, "V-NIVELES", "pergola", 1)
    else:
        capa("V-TERRENO"); d.L((-E, 0.30), (T, 0.30))
        [d.ab(a, b, BAN, DIN, 1, 3, "V-CARPINTERIAS", False) for a, b in BANO]
        capa("V-DECKS"); d.R(T, 0.03, 6.9, DECK); d.L((T, DECK-0.025), (6.9, DECK-0.025)); d.R(-2.7, 0, -E, 0.17); d.R(-1.5, 0.03, -E, DECK)
        d.nivel(7.3, DECK, "V-NIVELES", "deck", 1)
    d.nivel(-3.1, 0, "V-NIVELES", "", -1); d.nivel(-1.3, zb(Y0)+0.277, "V-NIVELES", "", -1); d.nivel(7.9, CUMB, "V-NIVELES", "", 1)
ES = Dib(*ORIGEN['este']); ES.grilla(-3.6, 8.1, -0.9, 4.2); lado(ES, False); capa("V-TEXTO"); ES.titulo(2.85, "VISTA ESTE", "mirando desde el este: el frente (sur) queda a la izquierda")
OE = Dib(*ORIGEN['oeste'], -1); OE.grilla(-3.6, 8.1, -0.9, 4.2); lado(OE, True); capa("V-TEXTO"); OE.titulo(2.85, "VISTA OESTE", "mirando desde el oeste: el frente (sur) queda a la derecha")

# ══ piezas comunes de los cortes ══
def fundacion(d, u):                                   # viga de fundación 15x30 + 2 hiladas de ladrillo común
    capa("C-CORTE"); d.rayar(d.R(u-E, 0, u+E, 0.30))
    for k in range(2): d.R(u-E, 0.30+0.07*k, u+E, 0.37+0.07*k)
def piso(d, u0, u1):                                   # relleno, contrapiso, carpeta y piso
    capa("C-CORTE"); d.L((u0, NPT), (u1, NPT))
    capa("C-VISTO")
    for z in (NPT-0.02, NPT-0.05, NPT-0.15): d.L((u0, z), (u1, z))
def deck_t(d, u0, u1):                                 # deck cortado a lo largo de sus tirantes
    capa("C-DECKS"); d.R(u0, DECK-0.025, u1, DECK); d.R(u0, DECK-0.15, u1, DECK-0.025)
    for u in (u0+0.25, u1-0.25): d.R(u-0.05, -0.60, u+0.05, DECK-0.15); d.R(u+0.05, DECK-0.30, u+0.10, DECK-0.15)   # poste enterrado con brea (sin hormigón) + viga 2x6" abulonada
def muro_t(d, c, z0):                                  # muro paralelo al frente cortado, de z0 hasta el techo
    capa("C-CORTE"); d.rayar(d.PL([(c-E, z0), (c+E, z0), (c+E, zb(c+E)+0.15), (c-E, zb(c-E)+0.15)]))
def techo_t(d):                                        # techo en un corte transversal: un tirante de costado y todo lo demás cortado
    capa("C-TECHO"); d.incl(Y0, Y1, 0, 0.15); d.incl(Y0-0.07, Y1+0.07, 0.15, 0.018)
    for i in range(11): d.incl(Y0+0.03+(Y1-Y0-0.105)/10*i, Y0+0.075+(Y1-Y0-0.105)/10*i, 0.187, 0.07)
    d.incl(Y0-0.05, Y0, 0, 0.15); d.incl(Y1, Y1+0.05, 0, 0.15); d.incl(Y0-0.095, Y0-0.07, 0.15, 0.11); d.incl(Y1+0.07, Y1+0.095, 0.15, 0.11)
    d.incl(Y0-0.12, Y1+0.10, 0.257, 0.02)
def cotas_t(d, ui=-1.3):
    d.nivel(ui, 0, "C-NIVELES", "", -1); d.nivel(8.3, CUMB, "C-NIVELES", "cumbrera", 1); d.nivel(-1.3, zb(Y0)+0.277, "C-NIVELES", "", -1)
    capa("C-TEXTO"); d.T(0.25, zb(0.2)-0.16, "2,60 bajo tirante", 0.08, "L" if d.su > 0 else "R"); d.T(5.45, zb(5.5)-0.16, "2,93 bajo tirante", 0.08, "R" if d.su > 0 else "L")

# ══ CORTE A-A: por el estar (x = 5,10), mirando al oeste (el norte queda a la derecha) ══
A = Dib(*ORIGEN['AA']); A.grilla(-3.6, 9.0, -0.9, 5.1)
capa("C-TERRENO"); A.L((-2.6, 0), (9.4, 0))
fundacion(A, 0); fundacion(A, 5.70); piso(A, E, 5.70-E)
capa("C-CORTE"); A.rayar(A.R(-E, Z_COM, E, RAJ[0])); muro_t(A, 0, RAJ[1]); A.rayar(A.R(5.70-E, Z_COM, 5.70+E, COM)); muro_t(A, 5.70, DIN)
capa("C-CARPINTERIAS"); A.R(-0.03, RAJ[0], 0.03, RAJ[1]); A.R(5.67, COM, 5.73, DIN)
capa("C-VISTO")                                        # al fondo: muro oeste con la salida al deck, los sillones y la salamandra
A.R(3.0, NPT, 5.25, NPT+0.75); A.L((3.0, NPT+0.45), (5.25, NPT+0.45)); A.R(5.025, NPT, 5.525, NPT+0.75); A.L((5.215, NPT+0.75), (5.215, zb(5.215))); A.L((5.335, NPT+0.75), (5.335, zb(5.335)))
A.ab(*VA["P5"], NPT, DIN, 2, 3, "C-CARPINTERIAS")
capa("C-MUEBLES"); A.R(0.825, NPT, 1.725, NPT+0.87); A.R(0.80, NPT+0.87, 1.75, NPT+0.90); A.T(1.275, NPT+0.4, "isla", 0.08, "C")
A.R(3.15, NPT+0.72, 4.80, NPT+0.75); A.L((3.25, NPT), (3.25, NPT+0.72)); A.L((4.70, NPT), (4.70, NPT+0.72)); A.T(3.975, NPT+0.85, "mesa", 0.08, "C")
capa("C-CORTE"); A.rayar(A.R(1.751, zb(1.80)-0.22, 1.849, zb(1.80)))
capa("C-TEXTO"); A.T(1.95, zb(1.80)-0.16, "IPN 220", 0.08)
techo_t(A); deck_t(A, T, 6.9); cotas_t(A)
A.nivel(2.05, NPT, "C-NIVELES", ""); A.nivel(7.1, DECK, "C-NIVELES", "deck")
capa("C-TEXTO"); A.titulo(2.85, "CORTE A-A", "por la cocina y el comedor, mirando al oeste")

# ══ ESTUDIO DE SOL: cara norte al mediodía, un rayo por mes (día 21), sobre el corte A-A (ventana) y sobre un corte por las puertas del estar ══
LAT = 34.95                                            # Arana, La Plata. Supone que el fondo mira al norte exacto
MESES = (("dic", 23.44), ("ene / nov", 20.0), ("feb / oct", 10.7), ("mar / sep", 0.0), ("abr / ago", -11.9), ("may / jul", -20.3), ("jun", -23.44))
alt = lambda dec: 90-LAT+dec                           # altura del sol al mediodía
YE = Y1+0.05; ZE = zb(YE); DA = YE-T                   # borde del alero: canto de abajo del testero del fondo
def rayos(d, v0, v1):                                  # v0, v1: antepecho y dintel del vano que corta el dibujo
    capa("C-SOL"); filas = []
    for k, (nom, dec) in enumerate(MESES):
        a = math.radians(alt(dec)); t = math.tan(a); zw = ZE-DA*t; Lr = (2.4, 2.1, 1.8, 1.5, 1.2, 0.95, 0.7)[k]/math.sin(a)     # los rótulos quedan escalonados en altura
        ini = (YE+Lr*math.cos(a), ZE+Lr*math.sin(a)); d.T(ini[0]+0.05, ini[1], f"{nom}  {alt(dec):.0f}", 0.08)
        if zw > v1:                                    # el alero no llega a tapar: manda el dintel
            d.L(ini, (YE, ZE)); d.L((T+0.9, v1+0.9*t), (T-(v1-NPT)/t, NPT)); zs = v1
        elif zw > v0: d.L(ini, (T-(zw-NPT)/t, NPT)); zs = zw
        elif zw > DECK: d.L(ini, (T, zw)); zs = None
        else: d.L(ini, (YE-(ZE-DECK)/t, DECK)); zs = None
        if zs is None: filas.append((nom, alt(dec), None, None))
        else:
            p1 = (zs-NPT)/t-0.15; p0 = max(0, (v0-NPT)/t-0.15); filas.append((nom, alt(dec), zs-NPT, (p0, p1)))
            if v0 > NPT: d.L((T+0.5, v0+0.5*t), (T-(v0-NPT)/t, NPT))
            d.R(T-0.15-p1, NPT, T-0.15-p0, NPT+0.03)
    return filas
FV = rayos(A, COM, DIN)
class Nada:                                            # para sacar los números sin dibujar
    def __getattr__(s, n): return lambda *a, **k: None
FP = rayos(Nada(), NPT, DIN)                           # rayos por las puertas del estar (x = 1,20): solo para la tabla. El corte dibujado se borró el 2026-12-13 (pedido del usuario: repetía al A-A)
TS = Dib(*ORIGEN['sol'])
capa("C-TEXTO"); TS.T(0, 1.9, "ESTUDIO DE SOL - cara norte al mediodia, mes por mes", 0.20)
TS.T(0, 1.55, f"Arana, 35 grados sur. Supone el fondo mirando al norte exacto. Alero del fondo: {DA:.2f} m desde el muro.".replace(".", ",", 1), 0.09)
COLS = (0, 1.7, 3.1, 8.3)
for cx_, tx in zip(COLS, ("dia 21 de", "altura del sol", "puertas del estar (0,00 a 2,285)", "ventana del comedor (0,90 a 2,285)")): TS.T(cx_, 1.2, tx, 0.10)
def celda(f):
    if f[2] is None: return "sombra total"
    if f[3][1] < 0.03: return f"sol hasta {f[2]:.2f} m de alto; no pasa del umbral".replace(".", ",")
    return (f"sol hasta {f[2]:.2f} m de alto; en el piso de {f[3][0]:.2f} a {f[3][1]:.2f} m del muro").replace(".", ",")
for k, (fp, fv) in enumerate(zip(FP, FV)):
    z = 0.95-0.22*k; TS.T(COLS[0], z, fp[0], 0.10); TS.T(COLS[1], z, f"{fp[1]:.0f} grados", 0.10); TS.T(COLS[2], z, celda(fp), 0.10); TS.T(COLS[3], z, celda(fv), 0.10)

# ══ CORTE B-B: por el baño y el dormitorio (x = 11,00), mirando al este (el sur queda a la derecha) ══
B = Dib(*ORIGEN['BB'], -1); B.grilla(-3.6, 8.1, -0.9, 4.2)      # corte por el baño y el dormitorio (antes pasaba por la entrada y el patio y no cortaba ninguna pared: pedido del 2026-12-07)
capa("C-TERRENO"); B.L((-3.6, 0), (8.6, 0))
for u in (0, 2.4, 5.7): fundacion(B, u)
muro_t(B, 0, Z_COM); muro_t(B, 2.4, Z_COM)
capa("C-CORTE"); B.rayar(B.R(5.7-E, Z_COM, 5.7+E, ANT)); muro_t(B, 5.7, DIN); capa("C-CARPINTERIAS"); B.R(5.67, ANT, 5.73, DIN)   # ventana del dormitorio al norte
piso(B, E, 2.4-E); piso(B, 2.4+E, 5.7-E)
capa("C-DECKS"); B.R(-2.7, 0, -E, 0.17); B.L((-2.7, 0.145), (-E, 0.145))
capa("C-VISTO"); B.R(1.425, NPT, 2.325, zb(1.425))             # al fondo: tabique de la ducha y muro este con sus ventanas
[B.ab(a, b, BAN, DIN, 1, 3, "C-CARPINTERIAS", False) for a, b in BANO]
capa("C-MUEBLES"); B.R(0.075, NPT, 0.525, NPT+0.85); B.R(2.475, NPT, 3.075, NPT+2.05); B.R(3.675, NPT, 5.025, NPT+0.50)
capa("C-TEXTO"); B.T(0.3, NPT+0.95, "mueble", 0.08, "C"); B.T(2.775, NPT+1.0, "placard", 0.07, "C"); B.T(4.35, NPT+0.25, "cama", 0.08, "C")
techo_t(B); cotas_t(B, -3.3)
B.nivel(-0.9, 0.17, "C-NIVELES", "", -1); B.nivel(1.0, NPT, "C-NIVELES", "", -1); B.nivel(4.4, NPT, "C-NIVELES", "", -1)
capa("C-TEXTO"); B.T(1.2, 2.68, "BANO", 0.10, "C"); B.T(4.4, 2.68, "DORMITORIO", 0.10, "C")
B.titulo(2.85, "CORTE B-B", "por el bano y el dormitorio, mirando al este")

# ══ CORTE C-C: longitudinal por el estar, el patio y el dormitorio (y = 4,35), mirando al norte; alineado en x con la planta ══
K = Dib(*ORIGEN['CC']); K.grilla(-6.6, 14.1, -0.9, 4.2)
zc = zb(YC); top = zc+0.15
capa("C-TERRENO"); K.L((-7.0, 0), (15.0, 0))
for x in (0, 7.2, 9.6, 12.6): fundacion(K, x)
piso(K, E, 7.125); piso(K, 9.675, 12.525)
capa("C-CORTE"); K.rayar(K.R(-E, Z_COM, E, top)); K.rayar(K.R(9.525, Z_COM, 9.675, top))
K.rayar(K.R(7.125, DIN, 7.275, top)); K.rayar(K.R(12.525, Z_COM, 12.675, top))
capa("C-CARPINTERIAS"); K.R(7.17, NPT, 7.23, DIN)
capa("C-TECHO")
for k in range(-1, 23):
    x = 0.6*k
    if min(abs(x-m) for m in (0, 7.2, 9.6, 12.6)) > 1e-6: K.R(x-0.025, zc, x+0.025, top)
K.R(-0.70, top, 13.30, top+0.018); K.R(-0.70, zc+0.187, 13.30, zc+0.257); K.R(-0.74, zc+0.257, 13.34, zc+0.277)
K.R(-0.725, top, -0.70, top+0.11); K.R(13.30, top, 13.325, top+0.11)
K.R(-0.575, zb(4.8), -E, zb(4.8)+0.15); K.R(12.675, zb(4.8), 13.175, zb(4.8)+0.15)       # canes, vistos
capa("C-VISTO"); K.L((-0.74, zc+0.277), (-0.74, CUMB), (13.34, CUMB), (13.34, zc+0.277))  # el techo sigue subiendo hacia el fondo
K.L((E, zb(5.625)), (7.125, zb(5.625))); K.L((9.675, zb(5.625)), (12.525, zb(5.625)))
K.R(1.85, NPT, 2.35, NPT+0.75); K.L((2.04, NPT+0.75), (2.04, zc)); K.L((2.16, NPT+0.75), (2.16, zc))               # salamandra y caño
for k in ("P3", "P4"): K.ab(*VA[k], NPT, DIN, 2, 3, "C-CARPINTERIAS")
K.ab(4.2, 6.6, COM, DIN, 4, 1, "C-CARPINTERIAS", False); K.ab(10.175, 12.025, ANT, DIN, 3, 2, "C-CARPINTERIAS")   # dormitorio, al fondo
capa("C-MUEBLES")
K.R(0.45, NPT, 1.35, NPT+0.45); K.R(0.45, NPT+0.45, 0.60, NPT+0.75); K.R(2.85, NPT, 3.75, NPT+0.45); K.R(3.60, NPT+0.45, 3.75, NPT+0.75)   # sillones enfrentados
K.R(4.65, NPT+0.72, 6.15, NPT+0.75); K.L((4.75, NPT), (4.75, NPT+0.72)); K.L((6.05, NPT), (6.05, NPT+0.72))                              # mesa
K.R(10.625, NPT, 12.525, NPT+0.50); K.R(12.45, NPT+0.50, 12.525, NPT+1.00)                                                              # cama
capa("C-DECKS")
for u0, u1 in ((-5.1, -E), (7.275, 9.525)):
    K.R(u0, DECK-0.025, u1, DECK); K.R(u0, DECK-0.30, u1, DECK-0.15)
    n = int(round((u1-u0)/0.6))
    for i in range(n+1):
        u = min(max(u0+0.025, round((u0+i*(u1-u0)/n)/0.6)*0.6), u1-0.025); K.R(u-0.025, DECK-0.15, u+0.025, DECK-0.025)
pass   # (el banco del patio se sacó el 2026-12-28)
for u in (-4.85, -2.5, -0.35, 7.5, 9.3): K.R(u-0.05, -0.60, u+0.05, DECK-0.30)                    # postes del deck, enterrados con brea
pergola_x(K, "C-PERGOLA", True); K.nivel(-5.5, PZ, "C-NIVELES", "pergola", -1)
K.nivel(-6.0, 0, "C-NIVELES", "terreno", -1); K.nivel(-2.6, DECK, "C-NIVELES", "deck"); K.nivel(3.9, NPT, "C-NIVELES", "piso interior"); K.nivel(8.2, DECK, "C-NIVELES", "patio"); K.nivel(10.0, NPT, "C-NIVELES", "")
K.nivel(13.7, zc, "C-NIVELES", "bajo tirante", 1); K.nivel(13.7, CUMB, "C-NIVELES", "cumbrera", 1)
capa("C-TEXTO"); K.T(3.6, 1.9, "ESTAR - COMEDOR", 0.10, "C"); K.T(8.4, 1.9, "PATIO", 0.10, "C"); K.T(11.1, 1.9, "DORMITORIO", 0.10, "C"); K.T(-2.6, 1.0, "DECK OESTE", 0.10, "C")
K.titulo(6.3, "CORTE C-C", "por el estar, el patio y el dormitorio, mirando al norte")

# ══ marcas de corte en la planta ══
PLN = Dib(0, 0)
capa("T-CORTES")
for n, x, m in (("A", XA, -1), ("B", XB, 1)):                # m: hacia dónde mira el corte
    for y0, y1, yt in ((-4.0, -3.2, -4.3), (7.9, 8.7, 8.8)):
        PLN.L((x, y0), (x, y1)); PLN.L((x, y0 if yt < 0 else y1), (x+0.35*m, y0 if yt < 0 else y1)); PLN.T(x+0.12, yt, n, 0.22)
for x0, x1, xt in ((-6.3, -5.5, -6.7), (13.6, 14.4, 14.5)):
    PLN.L((x0, YC), (x1, YC)); PLN.L((x0 if xt < 0 else x1, YC), (x0 if xt < 0 else x1, YC+0.35)); PLN.T(xt, YC+0.1, "C", 0.22)

capa("E-TIRANTES")                                     # tirantes del techo en la planta (sin tirante sobre las paredes: solo colas en los aleros)
for k in range(-1, 23):
    x = 0.6*k
    if min(abs(x-m) for m in (0, 7.2, 9.6, 12.6)) < 1e-6: PLN.R(x-0.025, Y0, x+0.025, -0.025); PLN.R(x-0.025, 5.725, x+0.025, Y1)
    else: PLN.R(x-0.025, Y0, x+0.025, Y1)
PLN.R(-0.625, Y0-0.05, 13.225, Y0); PLN.R(-0.625, Y1, 13.225, Y1+0.05)

# ── ejecutar ──
for n, c in CAPAS.items(): una("execute", {"command": "layer.new", "params": {"name": n, "color": c}})
una("execute", {"command": "layer.set", "params": {"name": "E-TIRANTES", "linetype": "DASHED"}})          # layer.new la deja en trazo continuo
una("execute", {"command": "layer.set", "params": {"name": "00-GRILLA-VISTAS", "locked": False}})
viejos = []
for n in CAPAS:
    try: viejos += [e['handle'] for e in json.loads(una("query_entities", {"layer": n, "limit": 2000})[0]['text'])['entities']]
    except Exception: pass
for i in range(0, len(viejos), 400): lote([("erase", {"handles": viejos[i:i+400]})])
cad.asegurar_grilla()
res = lote(C)
hs = [res[i]['handle'] for i in RAYAR if isinstance(res[i], dict) and 'handle' in res[i]]
hh = []
for r in lote([("layer.current", {"name": "C-RELLENO"})]+[("hatch", {"handles": [h], "pattern": "ANSI31", "scale": 0.012}) for h in hs])[1:]:
    if isinstance(r, dict): hh += r.get('handles', [])
if hh: lote([("draworder", {"handles": hh, "order": "back"})])
ht = [e['handle'] for e in json.loads(una("query_entities", {"layer": "E-TIRANTES", "limit": 200})[0]['text'])['entities']]
lote([("properties.set", {"handles": ht, "ltscale": 0.03}), ("draworder", {"handles": ht, "order": "back"})])     # punteados y al fondo, como estaban
lote([("layer.current", {"name": "A-MUROS"})])
print(una("execute", {"command": "layer.set", "params": {"name": "00-GRILLA-VISTAS", "locked": True, "transparency": 45}})[0]["text"][:80])
una("save", {})
print('entidades', len(C), 'rayados', len(hh), 'de', len(RAYAR))
for fp, fv in zip(FP, FV): print(fp[0], round(fp[1]), '| puertas:', celda(fp), '| ventana:', celda(fv))
if len(sys.argv) > 1:
    for n, (x0, y0, x1, y1) in VENTANA.items():
        for k in una("render", {"window": [[x0, y0], [x1, y1]], "width": 2400}):
            if k.get('type') == 'image': open(os.path.join(sys.argv[1], f"_v_{n}.png"), 'wb').write(base64.b64decode(k['data']))
