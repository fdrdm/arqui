"""Alzados de mampostería para los albañiles (pedido del usuario del 2026-12-29): cada muro de frente, con
la viga de fundación, las 2 hiladas de común, los vanos, las columnas, el encadenado (que es el dintel de todos los vanos)
y el ladrillo de arriba del encadenado hasta el techo, que es el que da la pendiente.
Dibuja en casa_campito.dwg (ventana abierta de CADCraft), en los lugares que da hojas.py (claves m_*), capas M-*.
Todo sale de geometria.py. Borra y vuelve a dibujar las capas M-*.
    python3 herramientas/mamposteria.py"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
from hojas import ORIGEN
from geometria import (PIL, ABERTURAS, MUROS_Y, MUROS_X, TAB, NPT, Z_VF, Z_ENC, Z_IPN, COL, COL_IPN, E, VF, ENC, ENC_ALTO, PEND,
                       TIR_X, CANES_Y, VIGAS_MADERA, APOYO_VM, IPN, ARM, DINTEL, ALTO_VANO)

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
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "query_entities", "arguments": {"layer": L, "limit": 4000}}}])[1]
    try: return json.loads(r['result']['content'][0]['text'])['entities']
    except Exception: return []

CAPAS = {"M-TERRENO": "8", "M-PISO": "1", "M-LADRILLO": "8", "M-COMUN": "9", "M-HORMIGON": "5", "M-RELLENO": "8", "M-VANOS": "1", "M-MADERA": "32", "M-COTAS": "7", "MA-TEXTO": "7"}
_hay = [l["name"] for l in json.loads(llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "inspect_drawing", "arguments": {}}}])[1]["result"]["content"][0]["text"])["layers"]]
lote([("layer.new", {"name": n, "color": c}) for n, c in CAPAS.items() if n not in _hay])
viejos = [e['handle'] for n in CAPAS for e in q(n)]
if viejos: lote([("erase", {"handles": viejos})])
coma = lambda v, d=2: f"{v:.{d}f}".replace(".", ",")
cm = lambda v: coma(v, 2 if abs(round(v*100)-v*100) < 1e-6 else 3)
fe = lambda t: f"{t[0]} de {t[1]}"

from geometria import Z_COM                             # arriba de las 2 hiladas de común (+0,44): capa aisladora
Z_DIN = NPT+DINTEL                                     # +2,785 = fondo del encadenado (subido el 2026-12-29)
HUECO = (0.33, 0.01, 12)                               # ladrillo hueco 12 x 18 x 33: largo, junta, hiladas del comun al encadenado
H_HUECO = (Z_DIN-Z_COM)/HUECO[2]                       # 18 + junta de ~1,5 cm = 0,195 (con 2 hiladas de común, 2026-12-30)
COMUN = (0.24, 0.01, 0.07)                             # ladrillo comun: largo, junta, hilada (5,5-6 + junta)

def aparejo(d, a, b, z0, tope, zorg, h, largo, junta, uorg, capa):
    """Ladrillo por ladrillo, trabado a medio ladrillo, en [a, b] x [z0, tope(u)]. Las hiladas arrancan en zorg y las juntas
    verticales salen de uorg, así la traba sigue a través de los vanos. Los ladrillos se cortan contra los bordes y contra el tope."""
    if not callable(tope): tope = (lambda t: (lambda u: t))(tope)
    d.capa(capa); mod = largo+junta; n = 0
    zmax = max(tope(a), tope(b)); i = int((z0-zorg)//h+1e-9)
    while zorg+i*h < zmax-0.004:
        zr = zorg+i*h; zbot = max(zr, z0); ztop = zr+h-junta
        if ztop > zbot+0.004:
            off = (i % 2)*mod/2; k = int((a-uorg-off)//mod)-1
            while uorg+off+k*mod < b:
                ua, ub = max(a, uorg+off+k*mod), min(b, uorg+off+k*mod+largo); k += 1
                if ub-ua < 0.005: continue
                ta, tb = tope(ua), tope(ub)
                if min(ta, tb) >= ztop-1e-6: d.R(ua, zbot, ub, ztop); n += 1; continue
                pend = (tb-ta)/(ub-ua)
                cortes = {ua, ub}
                for zc in (zbot, ztop):
                    if abs(pend) > 1e-9:
                        uc = ua+(zc-ta)/pend
                        if ua < uc < ub: cortes.add(uc)
                cortes = sorted(cortes); arriba = []
                for p_, q_ in zip(cortes, cortes[1:]):
                    if tope((p_+q_)/2) > zbot+0.004: arriba.append((p_, q_))
                if not arriba: continue
                p_, q_ = arriba[0][0], arriba[-1][1]
                pts = [(p_, zbot), (q_, zbot)] + [(u, min(ztop, tope(u))) for u in reversed(cortes) if p_-1e-9 <= u <= q_+1e-9]
                d.PL(pts); n += 1
        i += 1
    return n
H_TIR = 0.152                                          # tirante de 2x6"
zb = lambda y: NPT+2.60+PEND*(y+E)                     # cara de abajo de los tirantes (la misma fórmula que vistas_cortes.py)

C, SOL, RAY = [], [], []
CUR = ['0']                               # comandos; índices de los que se rellenan (sólido o rayado)
class Dib:
    def __init__(s, clave, dx=0.0, u0=0.0): s.X0, s.Y0 = ORIGEN[clave]; s.X0 += dx-u0
    def p(s, u, z): return [s.X0+u, s.Y0+z]
    def capa(s, n): C.append(("layer.current", {"name": n})); CUR[0] = n
    def L(s, *pts): C.append(("line", {"points": [s.p(*a) for a in pts]}))
    def R(s, a, b, c, d): C.append(("rectang", {"p1": s.p(a, b), "p2": s.p(c, d)})); return (len(C)-1, CUR[0])
    def PL(s, pts): C.append(("pline", {"vertices": [s.p(*a) for a in pts], "closed": True})); return (len(C)-1, CUR[0])
    def T(s, u, z, t, h=0.09, j="L", rot=0): C.append(("text", {"at": s.p(u, z), "text": t, "height": h, "justify": j, "rotation": rot}))
    def cota_u(s, us, z, h=0.08):                      # cadena horizontal, texto abajo
        us = sorted({round(u, 4) for u in us}); s.capa("M-COTAS"); s.L((us[0], z), (us[-1], z)); n = 0
        for u in us: s.L((u-0.05, z-0.05), (u+0.05, z+0.05)); s.L((u, z-0.08), (u, z+0.08))
        for a, b in zip(us, us[1:]):
            off = 0
            if b-a < 0.45: n += 1; off = -(n % 2)*0.13
            s.T((a+b)/2, z-0.15+off, cm(b-a), h, "C")
    def cota_z(s, zs, u, h=0.08, lado=-1):             # cadena vertical
        s.capa("M-COTAS"); s.L((u, zs[0]), (u, zs[-1])); n = 0
        for z in zs: s.L((u-0.05, z-0.05), (u+0.05, z+0.05)); s.L((u-0.08, z), (u+0.08, z))
        for a, b in zip(zs, zs[1:]):
            off = 0
            if b-a < 0.30: n += 1; off = -0.20*lado if n % 2 else 0.16*lado
            s.T(u+lado*0.06+(0.06 if lado > 0 else 0)+off, (a+b)/2, cm(b-a), h, "C", 90)

def unir(iv):
    iv = sorted(iv); out = []
    for a, b in iv:
        if out and a <= out[-1][1]+1e-6: out[-1] = (out[-1][0], max(out[-1][1], b))
        else: out.append((a, b))
    return out
def restar(iv, cortes):
    out = list(iv)
    for c0, c1 in cortes:
        nuevo = []
        for a, b in out:
            if c1 <= a or c0 >= b: nuevo.append((a, b)); continue
            if c0 > a+1e-6: nuevo.append((a, c0))
            if c1 < b-1e-6: nuevo.append((c1, b))
        out = nuevo
    return out
def recortar(iv, u0, u1): return [(max(a, u0), min(b, u1)) for a, b in iv if min(b, u1) > max(a, u0)+1e-6]

def alzado(clave, dx, eje, c, u0, u1, nombre, visto, extremos, textos=True):
    """eje 'y': muro paralelo al frente (y = c), u = x.  eje 'x': muro hacia el fondo (x = c), u = y."""
    d = Dib(clave, dx, u0)
    propios = MUROS_X.get(c, []) if eje == "y" else MUROS_Y.get(c, [])
    otros = MUROS_Y if eje == "y" else MUROS_X
    cruces = [(k-E, k+E) for k, segs in otros.items() if any(a-1e-6 <= c <= b+1e-6 for a, b in segs)]
    cuerpo = recortar(unir(list(propios)+cruces), u0, u1)
    tab = lambda a, b: any((eje == "y" and t[1] < c < t[3] and a < t[2] and t[0] < b) or (eje == "x" and t[0] < c < t[2] and a < t[3] and t[1] < b) for t in TAB)
    vanos = [(k, a, b, ant) for k, e, cc, a, b, ant, *_ in ABERTURAS if e == eje and abs(cc-c) < 1e-6 and a < u1 and b > u0]
    vf = recortar(unir([(a-E, b+E) for k, cc, a, b in VF if k == eje and abs(cc-c) < 1e-6]), u0, u1)
    enc = [(max(a-E, u0), min(b+E, u1), Z_DIN+ENC_ALTO.get((k, cc, a, b), Z_ENC[1]-Z_ENC[0])) for k, cc, a, b in ENC if k == eje and abs(cc-c) < 1e-6 and b+E > u0 and a-E < u1]
    cols_ipn = [(y if eje == "x" else x) for x, y in COL_IPN if abs((y if eje == "y" else x)-c) < 1e-6]
    # arriba del encadenado: hasta abajo del tirante en los muros paralelos al frente (el tirante apoya encima y entre tirantes se sigue hasta el machimbre);
    # en los muros hacia el fondo no hay tirante encima: el ladrillo sube con la pendiente hasta el machimbre (arriba del tirante)
    tope = (lambda u: zb(c)) if eje == "y" else (lambda u: zb(u)+H_TIR)
    cols = [(y if eje == "x" else x) for x, y in COL if abs((y if eje == "y" else x)-c) < 1e-6 and u0 <= (y if eje == "x" else x) <= u1]
    ccols = [(u-E, u+E) for u in cols]
    # viga de fundación y 2 hiladas de común
    for a, b in vf:
        d.capa("M-HORMIGON"); RAY.append(d.R(a, Z_VF[0], b, Z_VF[1]))
    for a, b in recortar(unir([h for h in cuerpo if not tab(*h)]+[(va, vb) for _, va, vb, _ in vanos]), u0, u1):
        for p_, q_ in restar(recortar(vf, a, b), ccols):
            aparejo(d, p_, q_, Z_VF[1], Z_COM, Z_VF[1], COMUN[2], COMUN[0], COMUN[1], u0, "M-COMUN")
    for a, b in cuerpo:
        base = Z_COM if not tab(a, b) else NPT-0.15
        # ladrillo hueco hasta el fondo del encadenado, con los huecos de los vanos
        d.capa("M-LADRILLO"); cur = a
        for k, va, vb, ant in sorted(vanos, key=lambda v: v[1])+[(None, b, b, 0)]:
            va, vb = max(va, a), min(vb, b)
            if vb <= a+1e-6 or va >= b-1e-6 and k is not None: continue
            if va > cur+1e-6:
                for p_, q_ in restar([(cur, va)], ccols): aparejo(d, p_, q_, base, Z_DIN, Z_COM, H_HUECO, HUECO[0], HUECO[1], u0, "M-LADRILLO")
            if k is not None:
                zv = max(base, NPT+ant)
                if zv > base+1e-6: aparejo(d, va, vb, base, zv, Z_COM, H_HUECO, HUECO[0], HUECO[1], u0, "M-LADRILLO")        # antepecho
            cur = max(cur, vb)
        if tab(a, b): d.capa("MA-TEXTO"); d.T((a+b)/2, NPT+0.10, "tabique del 8", 0.06, "C", 90 if b-a < 0.5 else 0)
    # vanos
    for k, va, vb, ant in vanos:
        zv = max(Z_COM, NPT+ant); zs = NPT+ALTO_VANO.get(k, DINTEL); alto = zs-NPT
        d.capa("M-VANOS"); d.R(va, zv, vb, zs); d.L((va, zv), (vb, zs)); d.L((va, zs), (vb, zv))
        if zs < Z_DIN-1e-6: aparejo(d, va, vb, zs, Z_DIN, Z_COM, H_HUECO, HUECO[0], HUECO[1], u0, "M-LADRILLO")   # vano más bajo (mampara): hueco arriba
        d.capa("MA-TEXTO"); m = (va+vb)/2; zt = (zv+zs)/2
        if k != "--" and vb-va >= 0.9:
            d.T(m, zt+0.10, k, 0.13, "C"); d.T(m, zt-0.08, f"{cm(vb-va)} x {cm(alto-ant)}", 0.08, "C")
            if ant: d.T(m, zt-0.22, f"antepecho {cm(ant)}", 0.07, "C")
        elif k != "--":
            d.T(m, Z_DIN-0.20, k, 0.11, "C"); d.T(m+0.03, zt-0.15, f"{cm(vb-va)} x {cm(alto-ant)}" + (f"  ant. {cm(ant)}" if ant else ""), 0.07, "C", 90)
        else: d.T(m, zt, "paso", 0.09, "C")
    # columnas (con los hierros que salen del pilotín)
    for u in cols:
        ztop = Z_IPN[0] if u in cols_ipn else Z_DIN
        d.capa("M-HORMIGON"); SOL.append(d.R(u-E, Z_VF[1], u+E, ztop))
    # encadenado = dintel
    for a, b, zt in enc:
        d.capa("M-HORMIGON"); RAY.append(d.R(a, Z_DIN, b, zt))
    # ladrillo arriba del encadenado
    trozos = []                                                         # (a, b, z de abajo)
    for a, b, zt in enc: trozos.append((a, b, zt))
    huecos_arriba = []                                                  # lo que entra en el muro arriba del encadenado: (a, b, z0, z1, capa, texto)
    if eje == "x":
        for y in CANES_Y:
            if c in (0, 12.6) and u0 <= y <= u1: huecos_arriba.append((y-0.025, y+0.025, zb(y), zb(y)+H_TIR, "M-MADERA", None))
        if c in (0, 7.2) and u0 <= IPN[0] <= u1: huecos_arriba.append((IPN[0]-0.055, IPN[0]+0.055, Z_IPN[0], Z_IPN[1], "M-HORMIGON", "IPN 220"))
        for k, y, a, b in VIGAS_MADERA:
            if a-1e-6 <= c <= b+1e-6: huecos_arriba.append((max(y-0.05, u0), min(y+0.05, u1), zb(y)-0.15, zb(y), "M-MADERA", None))
    else:
        if abs(c-IPN[0]) < 1e-6 and IPN[2] > u0 and IPN[1] < u1: huecos_arriba.append((max(u0, IPN[1]), min(u1, IPN[2]), Z_IPN[0], Z_IPN[1], "M-HORMIGON", None))
        for k, y, a, b in VIGAS_MADERA:
            if abs(y-c) < 1e-6: huecos_arriba.append((a+E-APOYO_VM, b-E+APOYO_VM, zb(y)-0.15, zb(y), "M-MADERA", "viga de madera: 2 tirantes de 2x6 juntos|entra 25 cm en cada muro"))
    for a, b, zt in trozos:
        cortes = sorted({a, b, *[v for h in huecos_arriba for v in h[:2] if a < v < b]})
        for p, r in zip(cortes, cortes[1:]):
            m = (p+r)/2; arriba = [h for h in huecos_arriba if h[0] <= m <= h[1] and h[2] > zt-1e-6]
            z1 = lambda u: min([tope(u)]+[h[2] for h in arriba])
            if eje == "y":                                              # altura pareja: hiladas enteras de hueco y lo que sobra en comun
                nh = int((z1(m)-zt+0.002)//H_HUECO); zc = zt+nh*H_HUECO
                if nh: aparejo(d, p, r, zt, zc, zt, H_HUECO, HUECO[0], HUECO[1], u0, "M-RELLENO")
                aparejo(d, p, r, zc, z1, zc, COMUN[2], COMUN[0], COMUN[1], u0, "M-COMUN")
            else:                                                       # en pendiente: comun, que se corta facil contra el hilo
                aparejo(d, p, r, zt, z1, zt, COMUN[2], COMUN[0], COMUN[1], u0, "M-COMUN")
        if eje == "y":                                                  # tirantes que cruzan y relleno entre ellos hasta el machimbre
            d.capa("M-RELLENO"); RAY.append(d.R(a, zb(c), b, zb(c)+H_TIR))
            d.capa("M-MADERA")
            for x in TIR_X:
                if a < x < b and not any(h[0] <= x <= h[1] for h in huecos_arriba): d.R(x-0.025, zb(c), x+0.025, zb(c)+H_TIR)
    for a, b, z0, z1, cp, t in huecos_arriba:
        d.capa(cp); d.R(a, z0, b, z1)
        if t:
            d.capa("MA-TEXTO")
            for i_, t_ in enumerate(t.split("|")): d.T((a+b)/2, (Z_DIN-0.20 if eje == "y" else z1+0.20)-0.11*i_, t_, 0.07, "C")
        if cp == "M-MADERA" and any(z0 < zt-1e-6 and a < bb and aa < b for aa, bb, zt in enc):            # la viga de madera se apoya sobre el encadenado
            zt_ = max(zt for aa, bb, zt in enc if a < bb and aa < b)
            d.capa("MA-TEXTO")
            if eje == "y": d.T((a+b)/2, Z_DIN-0.45, f"rebaje de {round((zt_-z0)*100+0.5)} cm en el encadenado", 0.07, "C"); d.T((a+b)/2, Z_DIN-0.56, "bajo cada apoyo de la viga", 0.07, "C")
            else: d.T(a, z1+0.45, f"viga de madera: rebaje de {round((zt_-z0)*100+0.5)} cm en el encadenado", 0.07, "L")
    if eje == "y":
        d.capa("M-MADERA")
        for x in TIR_X:
            if u0 < x < u1 and not any(a < x < b for a, b, _ in enc): d.R(x-0.025, zb(c), x+0.025, zb(c)+H_TIR)
    # cotas
    us = {u0, u1}
    for a, b in cuerpo: us |= {a, b}
    for k, va, vb, _ in vanos: us |= {va, vb}
    d.cota_u(sorted(us), -1.00); d.cota_u([u0, u1], -1.35)      # abajo de los pilotines
    zenc = max(zt for *_, zt in enc) if enc else Z_DIN
    d.cota_z(sorted({0, Z_VF[1], Z_COM, Z_DIN, zenc, round(tope(u0), 3)}), u0-0.45)
    d.cota_z(sorted({zenc, round(tope(u1), 3)}), u1+0.35, lado=1)
    d.capa("MA-TEXTO")
    if textos: d.T(u0-0.95, Z_DIN-0.04, f"+{cm(Z_DIN)} fondo del encadenado", 0.085, "R")
    if textos: d.T(u0-0.95, zenc-0.02, f"+{cm(zenc)} arriba del encadenado", 0.085, "R")
    # terreno, pilotines, viga y piso con su nombre, para que se entienda qué queda abajo de la tierra y dónde está el piso (pedido del usuario, 2026-12-31)
    pils = sorted(u for u in ((x if eje == "y" else y) for x, y in PIL if abs((y if eje == "y" else x)-c) < 1e-6) if u0-1e-6 <= u <= u1+1e-6)
    ext = 1.0 if textos else 0.3
    d.capa("M-TERRENO"); d.L((u0-ext, 0), (u1+0.3, 0)); d.L((u0-ext, -0.012), (u1+0.3, -0.012))
    for a, b in restar([(u0-ext, u1+0.3)], [(u-0.125, u+0.125) for u in pils]): RAY.append(d.R(a, -0.20, b, 0))
    for u in pils:
        d.capa("M-HORMIGON"); d.L((u-0.125, 0), (u-0.125, -0.75)); d.L((u+0.125, 0), (u+0.125, -0.75))
        d.L((u-0.125, -0.75), (u-0.04, -0.70), (u+0.04, -0.80), (u+0.125, -0.75))      # corte: el pilotín sigue para abajo
    d.capa("M-PISO"); x_ = u0-(0.9 if textos else 0.2)
    while x_ < u1+0.2: d.L((x_, NPT), (min(x_+0.15, u1+0.2), NPT)); x_ += 0.24
    if textos:
        d.capa("MA-TEXTO")
        for z, zr, t in ((0.86, NPT, f"+{cm(NPT)} piso terminado (adentro)"), (0.66, Z_COM, f"+{cm(Z_COM)} capa aisladora"), (0.46, (Z_VF[1]+Z_COM)/2, "2 hiladas de comun"),
                         (0.22, Z_VF[1]/2, "viga de fundacion (0,00 a +0,30)"), (-0.13, 0, "0,00 terreno natural"), (-0.55, -0.50, "pilotin: sigue hasta -3,50")):
            d.T(u0-0.95, z, t, 0.085, "R"); d.L((u0-0.92, z+0.04), (u0-0.62, zr), (u0-0.50 if zr >= 0 else u0+0.0, zr))
    # altura del ladrillo arriba del encadenado en cada columna y en las puntas: lo que el albañil marca para tirar el hilo
    if enc:
        marcas = sorted({u0+E, u1-E, *cols}) if eje == "x" else [u0+E, u1-E]
        for u in marcas:
            if any(a-1e-6 <= u <= b+1e-6 for a, b, _ in enc):
                za = next(zt for a, b, zt in enc if a-1e-6 <= u <= b+1e-6)
                d.T(u+0.03, za+0.05, f"{round((tope(u)-za)*100)} cm", 0.07, "L" if u < (u0+u1)/2 else "R", 90 if eje == "x" else 0)
    d.capa("MA-TEXTO"); d.L((u0-0.3, 0), (u1+0.3, 0))
    d.T((u0+u1)/2, max(tope(u0), tope(u1))+0.45, nombre, 0.18 if textos else 0.11, "C"); d.T((u0+u1)/2, max(tope(u0), tope(u1))+0.25, visto, 0.08, "C")
    d.T(u0, -1.62, extremos[0], 0.09, "L"); d.T(u1, -1.62, extremos[1], 0.09, "R")

F, N, O, ES = -E, 5.7+E, -E, 12.6+E
alzado("m_sur", 0, "y", 0, O, ES, "MURO SUR (FRENTE)", "visto desde afuera (desde el sur)", ("oeste", "este"))
alzado("m_norte", 0, "y", 5.7, O, ES, "MURO NORTE (FONDO)", "visto desde adentro (desde el sur): igual que en la planta", ("oeste", "este"))
alzado("m_ns1", 0, "x", 0, F, N, "MURO OESTE", "visto desde adentro (desde el este)", ("frente", "fondo"))
alzado("m_ns1", 9.5, "x", 12.6, F, N, "MURO ESTE", "visto desde afuera (desde el este)", ("frente", "fondo"))
alzado("m_ns2", 0, "x", 7.2, F, N, "MURO x = 7,20 (ESTAR / HALL Y PATIO)", "visto desde el este (desde el hall)", ("frente", "fondo"))
alzado("m_ns2", 9.5, "x", 9.6, F, N, "MURO x = 9,60 (HALL Y PATIO / BANO Y DORMITORIO)", "visto desde el este (desde el bano y el dormitorio)", ("frente", "fondo"))
alzado("m_int", 0, "y", 1.8, 7.2-E, 10.5+E, "y = 1,80 (ENTRADA Y BANO)", "visto desde el sur", ("oeste", "este"), False)
alzado("m_int", 4.95, "y", 3.0, 7.2-E, 10.5+E, "y = 3,00 (HALL AL PATIO)", "visto desde el sur", ("oeste", "este"), False)
alzado("m_int", 9.9, "y", 2.4, 10.5-E, 12.6+E, "y = 2,40 (BANO / DORMITORIO)", "visto desde el sur", ("oeste", "este"), False)
alzado("m_int", 13.65, "x", 10.5, 1.8-E, 3.0+E, "x = 10,50 (PASILLO)", "visto desde el este", ("frente", "fondo"), False)

# notas
K = Dib("m_notas"); e = ARM["encadenado"]; e3 = ARM["encadenado_30"]
notas = ["NOTAS PARA LA MAMPOSTERIA",
         "1. Orden: viga de fundacion (hecha) - 2 hiladas de ladrillo comun hasta +0,44 - capa aisladora - ladrillo hueco 12 x 18 x 33:",
         "   12 hiladas (18 + junta de 1 cm) hasta +2,785 (fondo del encadenado), dejando los vanos. Las carpinterias compradas se presentan antes de levantar.",
         "2. Las columnas (azul lleno) salen de los hierros de los pilotines. Se levanta el muro dejando el hueco de la columna y despues se llena junto con el encadenado.",
         f"3. El encadenado (azul rayado arriba) HACE DE DINTEL de todas las puertas y ventanas: no llevan dintel aparte. Es de 15 x 20 (+2,785 a +2,985): {fe(e['abajo'])} abajo ({fe(e['abajo_frente_fondo'])} en el frente y el fondo), {fe(e['arriba'])} arriba,",
         f"   estribos del {e['estribo'][0]} cada {e['estribo'][1]} cm y cada {e['estribo_apoyo'][1]} cm cerca de las columnas. En el fondo del estar es de 15 x 30 (+2,785 a +3,085): {fe(e3['abajo'])} abajo y {fe(e3['arriba'])} arriba. Ver lamina E4.",
         "   Para hormigonar sobre los vanos: encofrado de fondo apuntalado en el vano; no desapuntalar antes de 7 dias.",
         "4. Arriba del encadenado sigue el ladrillo hasta el techo, y ese ladrillo es el que da la pendiente (5,6 %, sube hacia el fondo):",
         "   - muros paralelos al frente (sur, norte, y = 1,80, 2,40 y 3,00): parejos, hasta abajo del tirante. Los tirantes apoyan arriba y entre tirante y tirante se sigue hasta el machimbre.",
         "   - muros hacia el fondo (oeste, este, 7,20, 9,60, 10,50): en pendiente, hasta el machimbre (no tienen tirante encima). Tirar un hilo de punta a punta con las alturas marcadas.",
         "   Los numeros en cm arriba del encadenado son la altura de ladrillo en ese punto, medida desde arriba del encadenado.",
         "5. Dejar los huecos: canes de 2x6 en los muros oeste y este, IPN 220 en los muros oeste y 7,20 (apoya arriba del encadenado), vigas de madera de la entrada y el patio (entran 25 cm en cada muro).",
         "   Arriba del encadenado: en los muros parejos, hiladas enteras de hueco y el resto en comun; en los muros en pendiente, todo comun (se corta contra el hilo). Gris oscuro = comun.",
         "6. Cotas en metros. Alturas desde el terreno natural (0,00); el piso terminado queda a +0,50. Las medidas de los vanos estan tambien en la planilla de la lamina A7."]
K.capa("MA-TEXTO")
for i, t in enumerate(notas): K.T(0, -0.235*i, t, 0.14 if i == 0 else 0.10)

r = lote(C+[("layer.current", {"name": "A-MUROS"})])
hs_sol = [(r[i]['handle'], cp) for i, cp in SOL if isinstance(r[i], dict) and 'handle' in r[i]]
hs_ray = [(r[i]['handle'], cp) for i, cp in RAY if isinstance(r[i], dict) and 'handle' in r[i]]
cm_ = []
for h, cp in hs_sol: cm_ += [("layer.current", {"name": cp}), ("hatch", {"handles": [h], "pattern": "SOLID"})]
for h, cp in hs_ray: cm_ += [("layer.current", {"name": cp}), ("hatch", {"handles": [h], "pattern": "ANSI31", "scale": 0.012})]
lote(cm_+[("layer.current", {"name": "A-MUROS"})])
llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "save", "arguments": {}}}])
print("mamposteria:", len(C), "comandos,", len(hs_sol), "rellenos,", len(hs_ray), "rayados")
