"""Análisis estructural de Casa Campito: bajada de cargas y verificación de tirantes, IPN, encadenado, columnas,
vigas de fundación y pilotines, con la geometría de herramientas/geometria.py. Escribe estructura/analisis_estructural.md y .html.
    python3 herramientas/analisis_estructural.py            # calcula y escribe el informe
    python3 herramientas/analisis_estructural.py --numeros  # solo imprime los resultados
Unidades internas: kN y m. Reglamentos: CIRSOC 101-2005 (cargas), 201-2005 (hormigón), 301 (acero), 601-2016 (madera), 501-E (mampostería), 102-2005 (viento)."""
import math, os, sys, datetime
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import geometria as G
from emparrillado import Emparrillado, _prueba

KGF = 101.97                                         # kgf por kN
# ── materiales ──
FC = 15.0                                            # MPa: hormigón hecho en obra, valor prudente para verificar (se recomienda llegar a H-20)
FY = 420.0                                           # MPa: acero ADN 420
EC = 4700*math.sqrt(FC)*1000                         # kN/m²
ES = 200e6                                           # kN/m²
IPN = dict(I=3060e-8, W=278e-6, Z=324e-6, A=39.5e-4, peso=0.305, Fy=235e3, h=0.22, tw=0.0081)      # IPN 220, acero F-24
MADERAS = {"Eucalipto grandis clase 2": dict(Fb=7.5, Fv=0.8, E=10800), "Pino elliottii/taeda clase 1": dict(Fb=6.2, Fv=0.7, E=7700),
           "Pino elliottii/taeda clase 2": dict(Fb=3.2, Fv=0.4, E=6500)}                              # CIRSOC 601, Suplemento 1 (N/mm²)
TIR = (0.05, 0.15)                                   # tirante de 2 x 6" en bruto
# ── cargas (CIRSOC 101-2005) ──
D_TECHO = 0.35                                       # kN/m²: chapa 0,05 + clavaderas 0,03 + aislación 0,02 + cielorraso de 18 mm 0,11 + tirantes 0,08 + fijaciones y cenefas 0,06
L_TECHO = 0.96                                       # kN/m²: art. 4.9.1, Lr = 0,96 R1 R2 con R1 = R2 = 1 (área tributaria chica, pendiente 5,6 %)
PM_HUECO = 10.5*0.15                                 # kN/m²: mampostería de ladrillo hueco no portante revocada, 15 cm terminada
PM_COMUN = 17.0*0.15                                 # kN/m²: ladrillo común macizo revocado
P_HA = 25.0                                          # kN/m³ hormigón armado
PEND = G.PEND
zt = lambda y: G.Z_TIR+PEND*(y+G.E)                  # cara de abajo de los tirantes (3,10 en la cara de afuera del muro del frente)
Y0, Y1 = G.TIR_Y                                     # puntas de los tirantes (aleros del frente y del fondo)
XT = G.TIR_X                                         # tirantes interiores, cada 60 cm, salvo sobre los muros
ej = lambda v: ('x' if v[0] == 'y' else 'y', v[1], v[2], v[3])      # geometria.py nombra la viga por la coordenada fija; acá, por la dirección en que corre
MURO_BAJO = PM_COMUN*(G.Z_COM-G.Z_VF[1])+PM_HUECO*(G.Z_ENC[0]-G.Z_COM)                          # kN/m: muro de la viga de fundación al encadenado
VANO_BAJO = 1.2                                                               # kN/m: carpintería, antepecho o umbral donde hay abertura
PESO_ENC = 0.15*0.20*P_HA; PESO_VF = 0.15*0.30*P_HA
ENC = [ej(v) for v in G.ENC]                         # encadenado: sobre todos los muros
ENC_ALTO = {ej(v): h for v, h in G.ENC_ALTO.items()}
VANOS = [ej(v) for v in G.VANOS]
FRANJA = {0: 1.04, 12.6: 1.04, 7.2: 0.6, 9.6: 0.6, 10.5: 0.0}                 # ancho de techo que descarga directo sobre cada muro paralelo a los tirantes


# Muro del fondo del pasillo (x = 10,50): desde el 2026-12-13 es un tabique de ladrillo hueco del 8 sobre el contrapiso. No apoya el encadenado
# (se deja una junta blanda entre los dos); el encadenado de ese tramo ya verificaba sin muros (caso S2).
NO_PORTANTE = (10.4, 10.6, 1.7, 3.1)                 # x0, x1, y0, y1: zona del tabique (incluye las dos mochetas junto a las puertas)


def portante(eje, c, a, b):
    """Tramos de muro que apoyan el encadenado: los de muro_bajo menos el tabique del fondo del pasillo."""
    x0, x1, y0, y1 = NO_PORTANTE
    def fuera(u, v):
        m = (u+v)/2; x, y = (m, c) if eje == 'x' else (c, m)
        return not (x0 < x < x1 and y0 < y < y1)
    return [(u, v) for u, v in muro_bajo(eje, c, a, b) if fuera(u, v)]


def muro_bajo(eje, c, a, b):
    """Tramos de un eje que tienen muro debajo del encadenado (lo que no es abertura)."""
    cortes = sorted((max(a, v0), min(b, v1)) for e, cc, v0, v1 in VANOS if e == eje and abs(cc-c) < 1e-6 and v1 > a and v0 < b)
    out = []; cur = a
    for v0, v1 in cortes:
        if v0 > cur+1e-6: out.append((cur, v0))
        cur = max(cur, v1)
    if b > cur+1e-6: out.append((cur, b))
    return out


def nombre_eje(eje, c, a, b):
    """Nombre legible de un tramo de encadenado o viga: por dónde corre y entre qué abscisas."""
    f = lambda v: f"{v:.2f}".replace('.', ',')
    return (f"y = {f(c)} (x de {f(a)} a {f(b)})" if eje == 'x' else f"x = {f(c)} (y de {f(a)} a {f(b)})")


def techo(con_muros, E_tir=10800, cortado=False):
    """Emparrillado del techo: tirantes, IPN, vigas de madera de entrada y patio y encadenado, sobre columnas (y sobre los muros si con_muros)."""
    g = Emparrillado(0.15); EIt = E_tir*1000*TIR[0]*TIR[1]**3/12; qt = {'D': D_TECHO*0.6, 'L': L_TECHO*0.6}; qa = {'La': L_TECHO*0.6}      # La: sobrecarga solo en los aleros
    for x in XT:
        grupo = 'tirante publico' if x < 7.2 else 'tirante hall' if x < 9.6 else 'tirante privado'
        if cortado and x < 7.2:
            g.miembro(f'T{x} a', grupo, 'y', x, Y0, 1.8, EIt, q=[(Y0, 1.8, qt), (Y0, 0, qa)]); g.miembro(f'T{x} b', grupo, 'y', x, 1.8, Y1, EIt, q=[(1.8, Y1, qt), (5.7, Y1, qa)])
        else: g.miembro(f'T{x}', grupo, 'y', x, Y0, Y1, EIt, q=[(Y0, Y1, qt), (Y0, 0, qa), (5.7, Y1, qa)])
    for eje, c, a, b in ENC:
        alto = ENC_ALTO.get((eje, c, a, b), 0.20)
        EI = 0.35*EC*0.15*alto**3/12; pp = 0.15*alto*P_HA
        if eje == 'x': q = [(a, b, {'D': pp+PM_HUECO*max(0.0, zt(c)-G.Z_ENC[0]-alto)})]
        else:
            w = FRANJA[c]; n = max(1, round((b-a)/0.3)); q = []
            for i in range(n):
                u, v = a+(b-a)*i/n, a+(b-a)*(i+1)/n
                q.append((u, v, {'D': pp+PM_HUECO*(zt((u+v)/2)+0.15-G.Z_ENC[1])+D_TECHO*w, 'L': L_TECHO*w}))
            if w:
                g.carga(c, 0, 'D', D_TECHO*w*-Y0); g.carga(c, 0, 'L', L_TECHO*w*-Y0); g.carga(c, 5.7, 'D', D_TECHO*w*(Y1-5.7)); g.carga(c, 5.7, 'L', L_TECHO*w*(Y1-5.7))
        g.miembro(nombre_eje(eje, c, a, b), 'encadenado', eje, c, a, b, EI, q=q, apoyado=portante(eje, c, a, b) if con_muros else ())
    g.miembro('IPN 220', 'ipn', 'x', 1.8, 0, 7.2, ES*IPN['I'], q=[(0, 7.2, {'D': IPN['peso']})])
    for _, y, a, b in G.VIGAS_MADERA: g.miembro(f'VIGA HALL y={y}', 'viga hall', 'x', y, a, b, 2*EIt, q=[(a, b, {'D': 0.09})])      # dos tirantes de 2x6" juntos
    for x, y in G.COL: g.apoyo(x, y, unilateral=con_muros)      # dentro de un muro la columna y el muro apoyan juntos: no se cuenta el tirón entre los dos
    return g.resolver(['D', 'L', 'La'], unilateral={'D': 1.0, 'L': 1.0} if con_muros else None)


def fundacion(RA):
    """Emparrillado de las vigas de fundación sobre los pilotines. RA: reacciones del techo {caso: {(x, y): kN}}."""
    g = Emparrillado(0.15); EI = 0.35*EC*0.15*0.30**3/12; pilotines = G.PIL; x24 = next(v[2] for v in G.VF if v[:2] == ("y", 2.4))
    def q_muro(eje, c, a, b, extra=0.0):
        q = [(a, b, {'D': PESO_VF})]; llenos = muro_bajo(eje, c, a, b)
        q += [(u, v, {'D': MURO_BAJO+extra}) for u, v in llenos]
        cur = a
        for u, v in llenos+[(b, b)]:
            if u > cur+1e-6: q.append((cur, u, {'D': VANO_BAJO}))
            cur = v
        return q
    for k, c, a, b in G.VF:
        eje = 'x' if k == 'y' else 'y'
        if (eje, c) in (('x', 1.8), ('x', 3.0), ('x', 2.4)): continue
        q = [(a, b, {'D': PESO_VF})] if (k, c, a, b) in G.VF_SIN_MURO else q_muro(eje, c, a, b)      # entrada y patio: sin pared encima
        g.miembro(nombre_eje(eje, c, a, b), 'viga E-O' if eje == 'x' else 'viga N-S', eje, c, a, b, EI, q=q)
    # tabiques de la heladera, del fondo del pasillo y de la ducha, y umbrales: sobre el contrapiso desde el 2026-12-13, no cargan las vigas
    g.miembro(nombre_eje('x', 1.8, 7.2, 9.6), 'viga E-O', 'x', 1.8, 7.2, 9.6, EI, q=[(7.2, 9.6, {'D': PESO_VF}), (7.275, 9.525, {'D': 1.0})])
    g.miembro(nombre_eje('x', 3.0, 7.2, 9.6), 'viga E-O', 'x', 3.0, 7.2, 9.6, EI, q=[(7.2, 9.6, {'D': PESO_VF}), (7.275, 9.525, {'D': 1.0})])
    g.miembro(nombre_eje('x', 2.4, x24, 12.6), 'viga E-O', 'x', 2.4, x24, 12.6, EI, q=[(x24, 12.6, {'D': PESO_VF}), (10.575, 12.6, {'D': MURO_BAJO})])
    g.miembro('VF central', 'viga central', 'y', 3.6, 0, 5.7, EI, q=[(0, 5.7, {'D': PESO_VF})])
    for caso, rr in RA.items():
        if caso not in ('D', 'L'): continue
        for (x, y), r in rr.items():
            px, py = min(pilotines, key=lambda p: math.hypot(p[0]-x, p[1]-y))
            if math.hypot(px-x, py-y) <= 0.20: x, y = px, py               # la columna o el muro que cae sobre la cabeza del pilotín le descarga directo
            if not any((k == 'y' and abs(y-c) < 1e-6 and a-1e-6 <= x <= b+1e-6) or (k == 'x' and abs(x-c) < 1e-6 and a-1e-6 <= y <= b+1e-6)
                       for k, c, a, b in G.VF+[G.VC]):                             # punta de muro dentro del espesor de otro (mochetas de F1, 2026-12-28): a la viga más cercana
                cand = [((min(max(x, a), b), c) if k == 'y' else (c, min(max(y, a), b))) for k, c, a, b in G.VF+[G.VC]]
                x, y = min(cand, key=lambda p: math.hypot(p[0]-x, p[1]-y))
            g.carga(x, y, caso, r)
    for x, y in pilotines: g.apoyo(x, y)
    return g.resolver(['D', 'L'])


SERV = {'D': 1.0, 'L': 1.0}; U1 = {'D': 1.4, 'L': 0.0}; U2 = {'D': 1.2, 'L': 1.6}


def extremos(g, grupo=None, nombre=None):
    """Para un grupo de barras: momentos y cortes mayorados extremos (envolvente de 1,4 D y 1,2 D + 1,6 L) y de servicio."""
    r = dict(Mpos=0.0, Mneg=0.0, V=0.0, Mpos_s=0.0, Mneg_s=0.0, V_s=0.0, donde={})
    for m in g.miembros:
        if (grupo and m['grupo'] != grupo) or (nombre and m['nombre'] != nombre): continue
        libre = np.array([not (m['w'][i] in g.fij and m['w'][i+1] in g.fij) for i in range(len(m['est'])-1)])     # tramitos que no están apoyados de punta a punta
        if not libre.any(): continue
        for co, suf in ((U1, ''), (U2, ''), (SERV, '_s')):
            M = g.comb(m, 'M', co)[libre]; V = g.comb(m, 'V', co)[libre]
            for campo, val in (('Mpos'+suf, float(M.max())), ('Mneg'+suf, float(-M.min())), ('V'+suf, float(np.abs(V).max()))):
                if val > r[campo]: r[campo] = val; r['donde'][campo] = m['nombre']
    return r


def flechas(g, m, coef, cruces=True):
    """Flecha de cada tramo de una barra respecto de la cuerda entre sus apoyos, y de cada voladizo respecto de su apoyo.
    Devuelve [(tipo, luz, flecha)] en m. Apoyos = puntos fijos y, si cruces, los cruces con otras barras."""
    w = g.comb(m, 'wd', coef); est = m['est']; cr = set()
    for o in g.miembros:
        if cruces and o is not m and o['eje'] != m['eje'] and o['a']-1e-6 <= m['c'] <= o['b']+1e-6 and m['a']-1e-6 <= o['c'] <= m['b']+1e-6: cr.add(round(o['c'], 4))
    for i, t in enumerate(est):
        if m['w'][i] in g.fij: cr.add(round(t, 4))
    ap = sorted(i for i, t in enumerate(est) if round(t, 4) in cr); out = []
    if not ap: return out
    if ap[0] > 0: out.append(('voladizo', est[ap[0]]-est[0], float(w[0]-w[ap[0]])))
    if ap[-1] < len(est)-1: out.append(('voladizo', est[-1]-est[ap[-1]], float(w[-1]-w[ap[-1]])))
    for i, j in zip(ap, ap[1:]):
        if j-i < 2: continue
        t = np.array(est[i:j+1]); cuerda = w[i]+(w[j]-w[i])*(t-t[0])/(t[-1]-t[0]); out.append(('tramo', est[j]-est[i], float((w[i:j+1]-cuerda).max())))
    return out


AREA = {6: 28.3, 8: 50.3, 10: 78.5, 12: 113.1}        # mm² por barra


def fMn(b, d, barras):
    """Momento resistente de diseño φMn (kNm) de una sección rectangular con armadura simple. b, d en mm; barras = [(cantidad, diámetro)]."""
    As = sum(n*AREA[db] for n, db in barras); a = As*FY/(0.85*FC*b)
    return 0.9*As*FY*(d-a/2)/1e6


def fVn(b, d, paso, db=6):
    """Corte resistente de diseño (kN): hormigón solo, con estribos de dos ramas cada 'paso' mm, y paso máximo permitido (d/2)."""
    Vc = math.sqrt(FC)/6*b*d/1e3; Vs = 2*AREA[db]*FY*d/paso/1e3
    return 0.75*Vc, 0.75*(Vc+Vs), d/2


def columna(lado, barras, alto, Pu, k=1.0):
    """Columna cuadrada: carga axial máxima de diseño φPn (kN), carga crítica de pandeo y momento amplificado por excentricidad mínima."""
    Ag = lado*lado; Ast = sum(n*AREA[db] for n, db in barras)
    fPn = 0.65*0.80*(0.85*FC*(Ag-Ast)+FY*Ast)/1e3
    EI = 0.4*(4700*math.sqrt(FC))*(lado**4/12)/(1+0.7)                       # N·mm²
    Pc = math.pi**2*EI/(k*alto*1000)**2/1e3; esb = k*alto*1000/(0.289*lado)
    delta = 1/(1-Pu/(0.75*Pc)) if Pu < 0.75*Pc else float('inf')
    return dict(fPn=fPn, Pc=Pc, esbeltez=esb, delta=delta, Mu=Pu*(15+0.03*lado)/1000*delta, cuantia=Ast/Ag)


def flecha_cuerda(g, m, coef):
    """Flecha máxima de una barra respecto de la recta que une sus dos puntas (m)."""
    w = g.comb(m, 'wd', coef); t = np.array(m['est'])
    return float((w-(w[0]+(w[-1]-w[0])*(t-t[0])/(t[-1]-t[0]))).max())


def madera_tirante(g, grupo, mad, voladizo_1kN=None):
    """Verificación de un grupo de tirantes según CIRSOC 601 (tensiones admisibles): flexión, corte y flechas."""
    W = TIR[0]*TIR[1]**2/6; A = TIR[0]*TIR[1]; e = extremos(g, grupo)
    M = max(e['Mpos_s'], e['Mneg_s']); fb = M/W/1000; fv = 1.5*e['V_s']/A/1000
    eD = dict(Mpos=0.0, Mneg=0.0)
    for m in g.miembros:
        if m['grupo'] == grupo: MD = m['M']['D']; eD['Mpos'] = max(eD['Mpos'], float(MD.max())); eD['Mneg'] = max(eD['Mneg'], float(-MD.min()))
    fbD = max(eD.values())/W/1000
    r = dict(M=M, V=e['V_s'], fb=fb, Fb=mad['Fb']*1.25*1.10, fbD=fbD, FbD=mad['Fb']*0.9*1.10, fv=fv, Fv=mad['Fv']*1.25, flechas=[])
    peor = {}
    for m in g.miembros:
        if m['grupo'] != grupo: continue
        fL = flechas(g, m, {'L': 1.0}); fF = flechas(g, m, {'D': 1.5, 'L': 1.0}); aL = flechas(g, m, {'La': 1.0}); aF = flechas(g, m, {'D': 1.5, 'La': 1.0})
        for i, (tipo, luz, dL) in enumerate(fL):
            dF = fF[i][2]
            if tipo == 'voladizo': dL, dF = aL[i][2], aF[i][2]
            k = (tipo, round(luz, 2)); limL, limF = (luz/180, luz/150) if tipo == 'voladizo' else (luz/360, luz/300)
            u = max(abs(dL)/limL, abs(dF)/limF)
            if k not in peor or u > peor[k][0]: peor[k] = (u, dL, dF, limL, limF, m['nombre'])
    r['flechas'] = [(k[0], k[1])+v for k, v in sorted(peor.items(), key=lambda kv: -kv[1][0])]
    return r


def calcular():
    """Corre los modelos del proyecto tal como está en geometria.py. Techo: S1 con muros, S2 solo columnas; lo mismo con pino. Fundación: F1 y F2."""
    R = {'S1': techo(True), 'S2': techo(False), 'pino1': techo(True, E_tir=7700), 'pino2': techo(True, E_tir=6500)}
    R['F1'] = fundacion(R['S1'].R); R['F2'] = fundacion(R['S2'].R)
    return R


# armadura del encadenado y de las vigas de fundación: como está en los planos y como se propone
D_ENC, D_ENC30, D_VF, D_COL = 169, 269, 240, 120          # altura útil (mm); la viga de fundación lleva 5 cm de recubrimiento abajo (CIRSOC 201, base de fundación)
A = G.ARM


def arm_enc(m, _=None):
    """(b, d, abajo, arriba) de un tramo de encadenado, según geometria.ARM."""
    if (m['eje'], m['c'], m['a'], m['b']) in ENC_ALTO: return 150, D_ENC30, [A['encadenado_30']['abajo']], [A['encadenado_30']['arriba']]
    frente_fondo = m['eje'] == 'x' and m['c'] in (0, 5.7); arriba = [A['encadenado']['arriba']]
    for x, y, _, db in G.REF_ENC:                                              # refuerzo sobre una columna intermedia
        if (m['eje'] == 'x' and abs(m['c']-y) < 1e-6 and m['a'] < x < m['b']) or (m['eje'] == 'y' and abs(m['c']-x) < 1e-6 and m['a'] < y < m['b']): arriba = arriba+[(1, db)]
    return 150, D_ENC, [A['encadenado']['abajo_frente_fondo' if frente_fondo else 'abajo']], arriba


def arm_vf(m, _=None): return 150, D_VF, [A['viga_fund']['abajo']], [A['viga_fund']['arriba']]


def tabla_hormigon(g, grupos, arm, propuesta):
    """Por barra: momentos y corte mayorados contra la resistencia de la sección."""
    filas = []
    for m in g.miembros:
        if m['grupo'] not in grupos: continue
        e = extremos(g, nombre=m['nombre']); b, d, ab, ar = arm(m, propuesta)
        filas.append(dict(nombre=m['nombre'], grupo=m['grupo'], Mp=e['Mpos'], Rp=fMn(b, d, ab), Mn=e['Mneg'], Rn=fMn(b, d, ar), V=e['V'], ab=ab, ar=ar, d=d,
                          fl=max([abs(x[2]) for x in flechas(g, m, SERV, cruces=False)]+[0.0])))
    return filas


def presion_muros(g):
    """Con muros: carga de servicio que baja por cada paño de muro (kN/m) y la que toma cada columna."""
    rs = g.reaccion(SERV); out = []
    for m in g.miembros:
        for s0, s1 in m['apoyado']:
            tot = sum(rs.get(g._xy(m, t), 0.0) for t in m['est'] if s0-1e-6 <= t <= s1+1e-6)
            out.append((m['nombre'], s0, s1, tot, tot/(s1-s0)))
    return out


def numeros(R):
    N = {}; W = TIR[0]*TIR[1]**2/6
    # ── tirantes ──
    N['tirantes'] = {}
    for clave, modelo, mad in (('euc', 'S1', 'Eucalipto grandis clase 2'), ('pino1', 'pino1', 'Pino elliottii/taeda clase 1'), ('pino2', 'pino2', 'Pino elliottii/taeda clase 2')):
        N['tirantes'][clave] = dict(madera=mad, **{grp: madera_tirante(R[modelo], 'tirante '+grp, MADERAS[mad]) for grp in ('publico', 'hall', 'privado')})
    a = Y1-5.7; M1 = 1.0*a+D_TECHO*0.6*a*a/2; N['punta'] = dict(a=a, M=M1, fb=M1/W/1000, Fb={k: v['Fb']*1.25 for k, v in MADERAS.items()})
    # ── vigas de madera de la entrada y del patio ──
    g = R['S1']; e = extremos(g, 'viga hall'); vh = [m for m in g.miembros if m['grupo'] == 'viga hall']
    N['viga_hall'] = dict(M=e['Mpos_s'], V=e['V_s'], fb=e['Mpos_s']/(2*W)/1000, Fb=7.5*1.25, fv=1.5*e['V_s']/(2*TIR[0]*TIR[1])/1000, Fv=0.8*1.25,
                          dL=max(flecha_cuerda(g, m, {'L': 1.0}) for m in vh), dF=max(flecha_cuerda(g, m, {'D': 1.5, 'L': 1.0}) for m in vh))
    # ── IPN ──
    N['ipn'] = {}
    for n in ('S1', 'S2'):
        g = R[n]; e = extremos(g, 'ipn'); m = [m for m in g.miembros if m['grupo'] == 'ipn'][0]
        N['ipn'][n] = dict(M=e['Mpos_s'], Mu=e['Mpos'], V=e['V_s'], Vu=e['V'], sigma=e['Mpos_s']/IPN['W']/1000, dD=flecha_cuerda(g, m, {'D': 1.0}), dL=flecha_cuerda(g, m, {'L': 1.0}))
    Iy, J, Cw, L = 162e-8, 15.3e-8, 17760e-12, 7.2; Gs = 77e6          # J de la tabla INTI-CIRSOC (otras tablas dan 18,6: se usa el menor)
    Mcr = math.pi/L*math.sqrt(ES*Iy*Gs*J+(math.pi*ES/L)**2*Iy*Cw)
    N['ipn']['fMn'] = 0.9*IPN['Fy']*IPN['Z']; N['ipn']['fMn_sin_arriostrar'] = 0.9*1.14*Mcr; N['ipn']['fVn'] = 0.9*0.6*IPN['Fy']*IPN['h']*IPN['tw']
    # ── encadenado ──
    N['enc'] = {'S1': tabla_hormigon(R['S1'], ('encadenado',), arm_enc, True), 'S2': tabla_hormigon(R['S2'], ('encadenado',), arm_enc, True)}
    ee, ea = A['encadenado']['estribo'], A['encadenado']['estribo_apoyo']; e3 = A['encadenado_30']['estribo']
    sin_estr = lambda r, s: (r[0], r[0] if s > r[2] else r[1], r[2])          # estribos más separados que d/2: no se cuentan, queda solo el hormigón
    N['enc_corte'] = dict(general=sin_estr(fVn(150, D_ENC, ee[1]*10, ee[0]), ee[1]*10), apoyo=sin_estr(fVn(150, D_ENC, ea[1]*10, ea[0]), ea[1]*10), c30=sin_estr(fVn(150, D_ENC30, e3[1]*10, e3[0]), e3[1]*10))
    N['enc_corte_max'] = {n: max(r['V'] for r in N['enc'][n]) for n in ('S1', 'S2')}
    N['muros'] = sorted([r for r in presion_muros(R['S1']) if r[2]-r[1] >= 0.45], key=lambda r: -r[4])      # los pedacitos de menos de 45 cm son la columna o la mocheta
    # ── columnas ──
    cols = {}
    for n in ('S1', 'S2'):
        g = R[n]; rs = g.reaccion(SERV); ru = {k: max(1.4*g.R['D'][k], 1.2*g.R['D'][k]+1.6*g.R['L'][k]) for k in rs}
        cols[n] = {c: (rs.get(g.clave(*c), 0.0), ru.get(g.clave(*c), 0.0)) for c in G.COL}
    N['col'] = cols; pmax = max(v[1] for v in cols['S2'].values())+1.2*0.15*0.15*2.7*P_HA; bc = [A['columna']['barras']]
    N['col_ver'] = dict(Pu=pmax, **columna(150, bc, G.Z_ENC[0]-G.Z_VF[1], pmax), **{'ipn_'+k: v for k, v in columna(150, bc, G.Z_IPN[0]-G.Z_VF[1], pmax).items()}, fMn=fMn(150, D_COL, [(2, bc[0][1])]))
    # ── fundación ──
    N['fund'] = {}
    for n in ('F1', 'F2'):
        g = R[n]; rs = g.reaccion(SERV)
        N['fund'][n] = dict(tabla=tabla_hormigon(g, ('viga E-O', 'viga N-S', 'viga central', 'viga corta', 'voladizo'), arm_vf, True), pil=rs, total=sum(rs.values()),
                            arranques={m['nombre']: max(1.4*m['Memp']['D'], 1.2*m['Memp']['D']+1.6*m['Memp']['L']) for m in g.miembros if m['emp'] is not None})
    ev, et = A['viga_fund']['estribo'], A['viga_fund']['estribo_torsion']
    N['vf_res'] = dict(ab=fMn(150, D_VF, [A['viga_fund']['abajo']]), ar=fMn(150, D_VF, [A['viga_fund']['arriba']]), corte=fVn(150, D_VF, ev[1]*10, ev[0]))
    # torsión de la viga que sostiene un voladizo (CIRSOC 201, 11.6). Se toma todo el momento del arranque del voladizo de un solo lado de la viga (del lado seguro).
    Tu = max((max(N['fund'][n]['arranques'].values(), default=0.0) for n in ('F1', 'F2')), default=0.0)      # sin voladizos: 0
    Vu = max(r['V'] for n in ('F1', 'F2') for r in N['fund'][n]['tabla'] if r['nombre'].startswith(('x = 7,20', 'y = 2,40')))
    N['torsion'] = {'Tu': Tu, 'Vu': Vu}
    for b in (150, round(G.ANCHO_TORSION*1000)):
        x1, y1 = b-2*43, 300-2*43; Aoh = x1*y1; ph = 2*(x1+y1)                     # núcleo hasta el eje del estribo
        biela = math.sqrt((Vu*1e3/(b*D_VF))**2+(Tu*1e6*ph/(1.7*Aoh**2))**2); lim = 0.75*(math.sqrt(FC)/6+2*math.sqrt(FC)/3)
        N['torsion'][b] = dict(resiste=0.75*2*0.85*Aoh*AREA[et[0]]*FY/(et[1]*10)/1e6, umbral=0.75*math.sqrt(FC)/12*(b*300)**2/(2*(b+300))/1e6,
                               biela=biela, lim=lim, uso=biela/lim, smax=min(ph/8, 300), Al=AREA[et[0]]/(et[1]*10)*ph,
                               Al_hay=sum(n*AREA[d] for n, d in (A['viga_fund']['abajo'], A['viga_fund']['arriba'], A['viga_fund']['piel_torsion'])))
    N['torsion']['resiste'] = N['torsion'][round(G.ANCHO_TORSION*1000)]['resiste']
    # ── pilotines ──
    pp = math.pi*0.125**2*G.PROF*24; bp = A['pilotin']['barras']
    N['cap'] = {(25, 2.5): 10*(25/30)**2, (25, 3.0): 13*(25/30)**2, (30, 2.5): 10.0, (30, 3.0): 13.0}          # t admisibles: el estudio vecino da Ø30; el Ø25 se reduce por área de punta
    # capacidad admisible por tensiones totales (t): punta 9·su·A con factor 3 + fuste 0,55·su solo dentro del firme con factor 2; su = resistencia al corte sin drenar del firme (kPa)
    N['cap_su'] = {su: (9*su*math.pi*0.125**2/3+0.55*su*math.pi*0.25*(G.PROF-G.FIRME)/2)/9.81 for su in (75, 150, 300)}
    N['cap_su_3'] = {su: (9*su*math.pi*0.125**2/3+0.55*su*math.pi*0.25*1.0/2)/9.81 for su in (75, 150, 300)}          # lo mismo con la punta a -3,00
    N['total'] = N['fund']['F1']['total']; N['D_total'] = sum(R['F1'].R['D'].values()); N['pp_pil'] = pp
    N['pil'] = {k: (N['fund']['F1']['pil'][k], N['fund']['F2']['pil'][k], max(N['fund']['F1']['pil'][k], N['fund']['F2']['pil'][k])+pp) for k in N['fund']['F1']['pil']}
    N['hinch'] = dict(bajo=math.pi*0.25*G.FIRME*30, alto=math.pi*0.25*G.FIRME*60, resiste=0.9*bp[0]*AREA[bp[1]]*FY/1e3, ancla=math.pi*0.25*(G.PROF-G.FIRME)*63,
                      resiste12=0.9*bp[0]*AREA[12]*FY/1e3, pmin=min(min(R[n].R['D'].values()) for n in ('F1', 'F2')))          # tirón de servicio (kN) contra resistencia de diseño; pmin: peso propio mínimo que baja a un pilotín
    # ── viento (CIRSOC 102, método simplificado) ──
    qh = 0.613*0.87*1.0*0.85*46**2*1.0/1000; area = (Y1-Y0)*(13.34+0.74)          # Kz = 0,87 (exposición C hasta 5 m, CIRSOC 102 Tabla 5), Kzt = 1, Kd = 0,85
    N['viento'] = dict(qh=qh, succion=qh*(0.9*0.85+0.18), succion_borde=qh*(1.8+0.18), area=area, levante=1.6*qh*(0.9*0.85+0.18)*area, peso=0.9*N['D_total'],
                       empuje_NS=1.6*qh*0.85*(0.8+0.5)*13.0*3.5/2, empuje_EO=1.6*qh*0.85*(0.8+0.5)*5.85*3.5/2,
                       ancla=(1.6*qh*(1.8+0.18)-0.9*D_TECHO)*0.6*(3.9/2+a), ancla_ipn=(1.6*qh*(1.0+0.18)-0.9*D_TECHO)*0.6*(1.8+3.9)/2,
                       col_M=1.6*qh*0.85*(0.8+0.5)*3.0*2.45**2/2/2)
    return N


if __name__ == '__main__':
    assert _prueba()
    R = calcular(); N = numeros(R)
    if '--numeros' not in sys.argv:
        import informe_estructural
        for a in informe_estructural.escribir(N): print('escrito', a)
    else:
        f2 = lambda v: round(v, 2)
        for k, v in N['tirantes'].items():
            for grp, r in v.items():
                if grp == 'madera': print('\n==', k, r); continue
                print('  ', grp, 'M %.2f fb %.1f/%.1f  fbD %.1f/%.1f  fv %.2f/%.2f' % (r['M'], r['fb'], r['Fb'], r['fbD'], r['FbD'], r['fv'], r['Fv']))
                for t, l, u, dL, dF, lL, lF, nom in r['flechas'][:4]: print('      %s %.2f m: uso %.2f  dL %.1f (lim %.1f)  dfinal %.1f (lim %.1f) mm  %s' % (t, l, u, dL*1000, lL*1000, dF*1000, lF*1000, nom))
        for k in ('punta', 'viga_hall', 'ipn', 'enc_corte', 'col_ver', 'vf_res', 'torsion', 'cap', 'hinch', 'viento'): print('\n==', k, N[k])
        for k, t in list(N['enc'].items())+[('fundacion '+n, d['tabla']) for n, d in N['fund'].items()]:
            print('\n==', k)
            for r in t: print('   %-28s M+ %5.2f/%5.2f  M- %5.2f/%5.2f  V %5.2f  flecha %.1f mm %s' % (r['nombre'], r['Mp'], r['Rp'], r['Mn'], r['Rn'], r['V'], r['fl']*1000, '' if r['Mp'] <= r['Rp'] and r['Mn'] <= r['Rn'] else '  <-- NO'))
        print('\n== muros (kN/m)'); [print('   %-28s %.2f-%.2f  %.1f kN  %.1f kN/m  %.3f MPa' % (n, a, b, t, q, q/120)) for n, a, b, t, q in N['muros'][:8]]
        print('\n== columnas S2', {k: (f2(v[0]), f2(v[1])) for k, v in N['col']['S2'].items()})
        print('\n== arranques', N['fund']['F1']['arranques'], 'total', f2(N['total']), 'D', f2(N['D_total']))
        print('== pilotines (t con peso propio):', {k: round(v[2]/9.81, 1) for k, v in sorted(N['pil'].items(), key=lambda kv: -kv[1][2])})
