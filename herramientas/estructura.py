"""Planos de estructura de casa_campito.dwg (ventana abierta de CADCraft): fundaciones (pilotines + vigas de fundación),
columnas, encadenado superior, secciones tipo y el detalle del pilotin al techo. La geometria esta en geometria.py. Borra y vuelve a dibujar las capas S-*.
Es un PREDIMENSIONADO para conversar con el maestro mayor de obra: las armaduras de columnas, encadenado y dinteles son supuestos.
    python3 herramientas/estructura.py [carpeta_para_imagenes_de_control]"""
import sys, json, base64, os, math
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
from geometria import *
CAPAS = {"00-GRILLA-ESTRUCTURA": "9", "S-MUROS": "8", "S-REFERENCIA": "8", "S-EJES": "8", "S-VIGAS-FUND": "30", "S-PILOTINES": "1", "S-COLUMNAS": "150", "S-ENCADENADO": "3",
         "S-DINTELES": "6", "S-IPN": "4", "S-ACERO": "1", "S-COTAS": "2", "S-TEXTO": "7"}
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
C = []; SOLIDO = []
def capa(n): C.append(("layer.current", {"name": n}))
class Dib:
    def __init__(s, X0, Y0): s.X0, s.Y0 = X0, Y0
    def p(s, x, y): return [s.X0+x, s.Y0+y]
    def L(s, *pts): C.append(("line", {"points": [s.p(*a) for a in pts]}))
    def R(s, a, b, c, d): C.append(("rectang", {"p1": s.p(a, b), "p2": s.p(c, d)})); return len(C)-1
    def T(s, x, y, t, h=0.10, j="L", rot=0): C.append(("text", {"at": s.p(x, y), "text": t, "height": h, "justify": j, "rotation": rot}))
    def circ(s, x, y, r): C.append(("circle", {"center": s.p(x, y), "radius": r})); return len(C)-1
    def grilla(s, x0, x1, y0, y1):
        capa("00-GRILLA-ESTRUCTURA"); n0, n1, m0, m1 = round(x0/0.3), round(x1/0.3), round(y0/0.3), round(y1/0.3)
        for i in range(n0, n1+1): s.L((0.3*i, 0.3*m0), (0.3*i, 0.3*m1))
        for j in range(m0, m1+1): s.L((0.3*n0, 0.3*j), (0.3*n1, 0.3*j))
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

# ══ cuatro plantas, una por etapa de obra ══
ORD = sorted(PIL, key=lambda p: (-p[1], p[0])); CORD = sorted(COL, key=lambda p: (-p[1], p[0]))
def base(y0, vigas=True):
    d = Dib(0, y0); d.grilla(-1.8, 14.4, -2.1, 7.5); capa("S-REFERENCIA")
    if vigas:
        for v in VF: banda(d, v)
    for t in TAB: d.R(*t)
    return d
def cotas_gen(d):
    d.cota_x([0, 7.2, 9.6, 12.6], -1.35); d.cota_x([0, 12.6], -1.8); d.cota_y([0, 5.7], -1.4)
# E1 pilotines
F = base(-39.0); banda(F, VC); capa("S-PILOTINES")
for n, (x, y) in enumerate(ORD, 1): SOLIDO.append(F.circ(x, y, 0.125)); F.T(x+0.16, y+0.16, f"P{n}", 0.11)
F.cota_x(list(XF), -0.9); cotas_gen(F); F.cota_y([0, 1.8, 3.0, 5.7], -0.9); F.cota_y([0, 1.8, 3.0, 5.7], 8.4); F.cota_y([0, 2.4, 5.7], 13.5); F.cota_x([9.6, 10.5, 12.6], 2.75, 0.07)
F.titulo(6.3, -2.6, "E1 - PILOTINES", f"{len(PIL)} pilotines de 25 cm, uno bajo cada columna o a menos de 10 cm. De -1,50 (supuesto) a 0,00. En gris, las vigas de fundacion.")
# E2 vigas de fundación
V = base(-52.0, False); capa("S-VIGAS-FUND")
for v in VF+[VC]: banda(V, v)
V.R(6.3, 1.725, 7.125, 1.875)
capa("S-REFERENCIA")
for x, y in PIL: V.circ(x, y, 0.125)
V.cota_x([0, 3.6, 7.2, 9.6, 12.6], -0.9); cotas_gen(V); V.cota_y([0, 5.7], -0.9); V.cota_y([0, 1.8, 3.0, 5.7], 8.4); V.cota_y([0, 2.4, 5.7], 13.5)
capa("S-TEXTO"); V.T(3.95, 2.85, "viga central", 0.10, "C", 90); V.T(1.8, 2.85, "relleno + contrapiso", 0.10, "C"); V.T(5.4, 2.85, "relleno + contrapiso", 0.10, "C")
V.T(9.0, 4.35, "patio (deck)", 0.10, "C", 90); V.T(9.0, 0.9, "entrada (deck)", 0.10, "C", 90)
V.T(6.1, 2.02, "voladizo 0,90: pared de la heladera", 0.07, "R"); V.T(6.1, 0.62, "refuerzo de contrapiso (2 hierros de 8)", 0.07, "R"); V.T(11.0, 1.2, "tabiques del bano: refuerzo de contrapiso", 0.07, "C")
V.titulo(6.3, -2.6, "E2 - VIGAS DE FUNDACION", "Seccion 15 x 30, de 0,00 a +0,30, bajo todos los muros, mas la viga central y el voladizo de la heladera. En gris, los pilotines.")
# E3 columnas
K = base(-65.0); capa("S-COLUMNAS")
for n, (x, y) in enumerate(CORD, 1): SOLIDO.append(K.R(x-E, y-E, x+E, y+E)); K.T(x+0.14, y+0.14, f"C{n}", 0.11)
K.cota_x([0, 1.875, 3.525, 5.475, 7.2, 9.6, 11.1, 12.6], -0.9); cotas_gen(K); K.cota_y([0, 1.8, 3.075, 5.7], -0.9); K.cota_y([0, 1.8, 3.0, 5.7], 8.4); K.cota_y([0, 2.4, 5.7], 13.5)
K.cota_x([0, 1.875, 3.675, 6.675, 7.2], 6.08, 0.07); K.cota_x([9.6, 10.5, 12.6], 2.75, 0.07)
capa("S-TEXTO"); K.T(3.6, 3.9, "la estructura se sostiene sola: el techo baja por el encadenado a las columnas", 0.10, "C"); K.T(3.6, 3.7, "el ladrillo hueco de 12 solo cierra y arriostra", 0.10, "C")
K.titulo(6.3, -2.6, "E3 - COLUMNAS", f"{len(COL)} columnas de 15 x 15, de +0,30 (arriba de la viga de fundacion) a +2,55 (fondo del encadenado): 2,25 m. Las dos del IPN siguen hasta +2,98.")
# E4 encadenado superior
G = base(-78.0, False); capa("S-ENCADENADO")
for v in VF: banda(G, v)
capa("S-REFERENCIA")
for x, y in COL: G.R(x-E, y-E, x+E, y+E)
capa("S-DINTELES")
for k, c, a, b in VANOS:
    if k == "y": G.R(a, c-0.03, b, c+0.03)
    else: G.R(c-0.03, a, c+0.03, b)
capa("S-IPN"); G.R(-E, 1.8-0.049, 7.275, 1.8+0.049); G.T(3.6, 1.95, "IPN 220 de 7,35 m: apoya en las dos columnas que siguen hasta +2,98", 0.09, "C")
G.cota_x([0, 7.2, 9.6, 12.6], -0.9); cotas_gen(G); G.cota_y([0, 1.8, 3.0, 5.7], -0.9); G.cota_y([0, 2.4, 5.7], 13.5)
capa("S-TEXTO"); G.T(3.6, 3.9, "encadenado 15 x 20 horizontal, de +2,55 a +2,75 en toda la casa", 0.10, "C"); G.T(3.6, 3.7, "hace de dintel: todas las puertas y ventanas (en magenta) llegan hasta el", 0.10, "C")
G.T(3.6, 3.5, "arriba, ladrillos hasta el techo: 35 cm al frente, 68 cm al fondo", 0.10, "C")
G.titulo(6.3, -2.6, "E4 - ENCADENADO SUPERIOR", "Un solo hormigonado a la altura de la cabeza de las aberturas (2,05 sobre el piso). No hay dinteles aparte. En gris, las columnas.")

# ══ secciones tipo, en tamaño real (se muestran 1:10 en la lámina) ══
def seccion(x0, ancho, alto, abajo, arriba, titulo, notas, y0=-39.0):
    d = Dib(x0, y0); capa("S-VIGAS-FUND"); d.R(0, 0, ancho, alto)
    capa("S-ACERO"); r = 0.028; d.R(r, r, ancho-r, alto-r)
    for i, diam in enumerate(abajo):
        x = r+0.012+(ancho-2*r-0.024)*i/max(1, len(abajo)-1); SOLIDO.append(d.circ(x, r+0.012, diam/2000))
    for i, diam in enumerate(arriba):
        x = r+0.012+(ancho-2*r-0.024)*i/max(1, len(arriba)-1); SOLIDO.append(d.circ(x, alto-r-0.012, diam/2000))
    capa("S-COTAS"); d.L((0, -0.04), (ancho, -0.04)); d.T(ancho/2, -0.075, f"{ancho*100:.0f}", 0.022, "C"); d.L((-0.04, 0), (-0.04, alto)); d.T(-0.05, alto/2, f"{alto*100:.0f}", 0.022, "C", 90)
    capa("S-TEXTO"); d.T(ancho/2, alto+0.16, titulo, 0.035, "C")
    for i, n in enumerate(notas): d.T(ancho+0.05, alto-0.03-0.045*i, n, 0.022)
    return d
s1 = seccion(20.0, 0.15, 0.30, (10, 10), (8, 8), "VIGA DE FUNDACION", ["15 cm de ancho x 30 de alto", "abajo: 2 hierros de 10", "arriba: 2 de 8 (2 de 10 en las vigas norte-sur)", "estribos de 6 cada 20 cm", "de 0,00 a +0,30"])
capa("S-PILOTINES"); s1.L((-0.05, 0), (-0.05, -0.55)); s1.L((0.20, 0), (0.20, -0.55)); s1.L((-0.05, -0.55), (0.02, -0.52), (0.08, -0.58), (0.20, -0.55))
capa("S-ACERO"); s1.L((-0.01, 0.22), (-0.01, -0.50)); s1.L((0.16, 0.22), (0.16, -0.50))
capa("S-TEXTO"); s1.T(0.25, -0.20, "pilotin de 25 cm de diametro", 0.022); s1.T(0.25, -0.245, "4 hierros de 8 + estribos de 6 cada 20 cm", 0.022); s1.T(0.25, -0.29, "de -1,50 (supuesto) a 0,00", 0.022)
seccion(21.8, 0.15, 0.15, (8, 8), (8, 8), "COLUMNA", ["15 x 15, dentro del muro", "4 hierros de 8 (supuesto)", "estribos de 6 cada 15 cm", "de +0,30 a +2,55 (2,25 m)"])
seccion(20.0, 0.15, 0.20, (10, 10), (8, 8), "ENCADENADO SUPERIOR", y0=-40.2, notas=["15 cm de ancho x 20 de alto", "abajo: 2 hierros de 10 (hace de dintel)", "arriba: 2 hierros de 8", "estribos de 6 cada 15 cm", "de +2,55 a +2,75, horizontal"])

# ══ detalle: del pilotín al techo (se muestra 1:20) ══
D = Dib(38.0, -44.0); h = 0.05
capa("S-REFERENCIA"); D.L((-1.6, 0), (1.9, 0)); D.R(-1.0, 0.30, -E, 0.51); D.R(E, 0.30, 1.0, 0.51)
for z in (0.37, 0.44): D.L((-1.0, z), (-E, z)); D.L((E, z), (1.0, z))
D.L((-1.0, NPT), (-E, NPT)); D.R(-1.0, Z_ENC[1], 1.0, Z_TIR); D.R(-1.0, Z_TIR, 1.0, Z_TIR+0.15)
capa("S-PILOTINES"); D.R(-0.125, -PROF, 0.125, 0)
capa("S-VIGAS-FUND"); D.R(-1.0, 0, 1.0, 0.30)
capa("S-COLUMNAS"); D.R(-E, 0.30, E, Z_ENC[0])
capa("S-ENCADENADO"); D.R(-1.0, Z_ENC[0], 1.0, Z_ENC[1])
capa("S-ACERO")
for x in (-0.085, 0.085): D.L((x, -PROF+0.05), (x, 0.25), (x+(0.15 if x > 0 else -0.15), 0.25))          # hierros del pilotín: entran 25 cm en la viga y doblan
for i in range(1, 8): D.L((-0.085, -PROF+0.2*i-0.1), (0.085, -PROF+0.2*i-0.1))
D.L((-1.0, 0.04), (1.0, 0.04)); D.L((-1.0, 0.26), (1.0, 0.26))                                             # hierros de la viga de fundación
for x in (-0.045, 0.045): D.L((x+(0.25 if x > 0 else -0.25), 0.07), (x, 0.07), (x, Z_ENC[1]-0.04), (x+(0.20 if x > 0 else -0.20), Z_ENC[1]-0.04))   # columna: pata abajo, gancho arriba
for i in range(15): D.L((-0.045, 0.40+0.15*i), (0.045, 0.40+0.15*i))
D.L((-1.0, Z_ENC[0]+0.04), (1.0, Z_ENC[0]+0.04)); D.L((-1.0, Z_ENC[1]-0.04), (1.0, Z_ENC[1]-0.04))
capa("S-COTAS"); D.cota_y([-PROF, 0, 0.30, Z_ENC[0], Z_ENC[1], Z_TIR], -1.35, h)
for z, t in ((-PROF, "-1,50  fondo del pilotin (supuesto: hasta suelo firme)"), (0, "0,00  TERRENO = fondo de la viga de fundacion = cabeza del pilotin"), (0.30, "+0,30  arriba de la viga de fundacion = ARRANQUE DE LA COLUMNA"),
             (NPT, "+0,50  piso interior terminado"), (Z_ENC[0], "+2,55  fondo del encadenado = cabeza de puertas y ventanas = FIN DE LA COLUMNA"), (Z_ENC[1], "+2,75  arriba del encadenado"), (Z_TIR, "+3,10  bajo tirante al frente (al fondo, +3,43)")):
    D.L((1.05, z), (1.35, z)); D.T(1.40, z-0.02, t, h)
capa("S-TEXTO")
D.T(0.20, -0.75, "PILOTIN: 25 cm de diametro", h); D.T(0.20, -0.83, "4 hierros de 8 + estribos de 6 cada 20", h); D.T(0.20, -0.91, "los hierros entran 25 cm en la viga y doblan 15", h)
D.T(-1.0, -0.12, "VIGA DE FUNDACION 15 x 30", h); D.T(0.20, 1.45, "COLUMNA 15 x 15: mide 2,25 m", h); D.T(0.20, 1.37, "4 hierros de 8 + estribos de 6 cada 15", h); D.T(0.20, 1.29, "arranca con pata de 25 cm dentro de la viga", h)
D.T(0.20, 1.21, "y termina con gancho de 20 dentro del encadenado", h); D.T(-0.95, 1.45, "ladrillo hueco", h); D.T(-0.95, 1.37, "de 12 (cierra)", h); D.T(-0.95, 0.36, "3 hiladas de comun", h*0.8)
D.T(-0.95, Z_ENC[1]+0.14, "ladrillos hasta el techo", h); D.T(-0.95, Z_TIR+0.05, "tirante 2x6", h); D.T(-1.0, Z_ENC[0]-0.10, "ENCADENADO 15 x 20", h)
D.T(0.2, -1.85, "DETALLE: DEL PILOTIN AL TECHO", 0.11, "C"); D.T(0.2, -2.0, "todas las alturas se miden desde el terreno natural (0,00)", h, "C")

# ══ cómputo ══
largo = sum(b-a for _, _, a, b in VF); lfund = largo+VC[3]-VC[2]+VOL[3]-VOL[2]; lns = sum(b-a for k, _, a, b in VF if k == "x")
alt_col = Z_ENC[0]-Z_VF[1]                             # de la viga de fundación al fondo del encadenado
barras = lambda m: math.ceil(m*1.10/12)                # barras de 12 m con 10 % de empalmes y recortes
est = lambda m, paso, per: m/paso*per
hc = len(COL)*alt_col+2*(Z_IPN[0]-Z_ENC[0])
MAT = {"Pilotines": (len(PIL)*0.0491*PROF, barras(len(PIL)*4*(PROF+0.4)), 0, barras(len(PIL)*PROF/0.2*0.6)),
       "Vigas de fundacion": (lfund*0.045, barras(2*(lfund-lns)), barras(2*lfund+2*lns), barras(est(lfund, 0.20, 0.80))),
       "Columnas": (hc*0.0225, barras(4*hc), 0, barras(est(hc, 0.15, 0.50))),
       "Encadenado superior": (largo*0.03, barras(2*largo), barras(2*largo), barras(est(largo, 0.15, 0.60)))}
DESC = {"Pilotines": f"{len(PIL)} de 1,50 m (supuesto)", "Vigas de fundacion": f"{lfund:.1f} m", "Columnas": f"{len(COL)}, {hc:.1f} m en total", "Encadenado superior": f"{largo:.1f} m"}
filas = [(n, DESC[n], f"{m3:.2f} m3", f"{h8} barras de 8"+(f" + {h10} de 10" if h10 else "")+f" + {h6} de 6") for n, (m3, h8, h10, h6) in MAT.items()]
Q = Dib(20.0, -43.5); capa("S-TEXTO"); Q.T(0, 1.6, "COMPUTO ESTIMADO (barras de 12 m, 10 % de empalmes)", 0.16)
for i, f in enumerate(filas):
    for x, t in zip((0, 3.2, 6.6, 9.0), f): Q.T(x, 1.2-0.24*i, t.replace(".", ","), 0.10)
Q.T(0, 0.10, "Predimensionado para revisar con el maestro mayor de obra. Las armaduras de columnas y encadenado son supuestos.", 0.10)
Q.T(0, -0.14, "Hormigon con 12 bolsas de cemento de 25 kg, 0,7 t de arena y 1 t de piedra por m3.", 0.10)

# ══ materiales por etapa contra lo comprado (factura del 2/12/2026 + presupuesto 53006) ══
stock = {"cemento (bolsas de 25 kg)": 55, "arena (t)": 6.0, "piedra (t)": 6.0, "hierro de 8 (barras)": 70, "hierro de 10 (barras)": 12, "hierro de 6 (barras)": 15}
def etapa(m3, h8, h10, h6): return {"cemento (bolsas de 25 kg)": math.ceil(m3*12), "arena (t)": round(m3*0.7, 1), "piedra (t)": round(m3*1.0, 1), "hierro de 8 (barras)": h8, "hierro de 10 (barras)": h10, "hierro de 6 (barras)": h6}
ETAPAS = [(d, n.upper(), etapa(*MAT[n])) for d, n in ((F, "Pilotines"), (V, "Vigas de fundacion"), (K, "Columnas"), (G, "Encadenado superior"))]
num = lambda v: (f"{v:.1f}".replace(".", ",") if isinstance(v, float) else str(v))
RESUMEN = []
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

# ── ejecutar ──
for n, c in CAPAS.items(): una("execute", {"command": "layer.new", "params": {"name": n, "color": c}})
una("execute", {"command": "layer.set", "params": {"name": "00-GRILLA-ESTRUCTURA", "locked": False}})
viejos = []
for n in CAPAS:
    try: viejos += [e['handle'] for e in json.loads(una("query_entities", {"layer": n, "limit": 3000})[0]['text'])['entities']]
    except Exception: pass
for i in range(0, len(viejos), 400): lote([("erase", {"handles": viejos[i:i+400]})])
res = lote(C)
for capa_, idx in (("S-PILOTINES", [i for i in SOLIDO if C[i][0] == "circle" and C[i][1]["radius"] > 0.1]), ("S-COLUMNAS", [i for i in SOLIDO if C[i][0] == "rectang"]),
                   ("S-ACERO", [i for i in SOLIDO if C[i][0] == "circle" and C[i][1]["radius"] < 0.1])):
    hs = [res[i]['handle'] for i in idx if isinstance(res[i], dict) and 'handle' in res[i]]
    if hs: lote([("layer.current", {"name": capa_})]+[("hatch", {"handles": [h], "pattern": "SOLID"}) for h in hs])
lote([("layer.current", {"name": "A-MUROS"})])
una("execute", {"command": "layer.set", "params": {"name": "00-GRILLA-ESTRUCTURA", "locked": True}})
una("save", {})
print('entidades', len(C)); print('vigas de fundacion', round(lfund, 1), 'm')
for f in filas: print(' | '.join(f))
for r in RESUMEN: print(' | '.join(r))
if len(sys.argv) > 1:
    for n, (x0, y0, x1, y1) in {"E1": (-2.5, -42.3, 15, -31), "E2": (-2.5, -55.3, 15, -44), "E3": (-2.5, -68.3, 15, -57), "E4": (-2.5, -81.3, 15, -70), "sec": (19.5, -40.7, 23.6, -38.6), "det": (36.3, -46.1, 43.3, -40.6), "comp": (19.5, -44.3, 34, -41.4)}.items():
        for k in una("render", {"window": [[x0, y0], [x1, y1]], "width": 2200}):
            if k.get('type') == 'image': open(os.path.join(sys.argv[1], f"_e_{n}.png"), 'wb').write(base64.b64decode(k['data']))
