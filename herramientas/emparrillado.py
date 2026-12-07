"""Emparrillado plano para el análisis estructural de Casa Campito: barras rectas paralelas a x o a y que trabajan a flexión
(viga de Euler-Bernoulli), unidas en los cruces por el descenso. No se cuenta la rigidez a torsión de las barras: cada barra
tiene sus propios giros, así que dos barras que se cruzan solo comparten el descenso (una apoya en la otra).
Unidades: kN y m. Descensos y cargas positivos hacia abajo; momento positivo = tracción abajo."""
import numpy as np


class Emparrillado:
    def __init__(s, paso=0.15):
        s.paso = paso; s.miembros = []; s.fijos = set(); s.P = {}; s.puntos = set(); s.blandos = set()

    @staticmethod
    def clave(x, y): return (round(x, 4), round(y, 4))

    def miembro(s, nombre, grupo, eje, c, a, b, EI, q=(), apoyado=(), empotrado=None):
        """eje 'x': barra paralela a x en y = c, de x = a a x = b ('y': al revés). q: [(s0, s1, {caso: kN/m})].
        apoyado: [(s0, s1)] tramos con apoyo continuo (muro debajo). empotrado: abscisa con el giro impedido (arranque de un voladizo)."""
        s.miembros.append(dict(nombre=nombre, grupo=grupo, eje=eje, c=c, a=a, b=b, EI=EI, q=list(q), apoyado=list(apoyado), emp=empotrado))

    def apoyo(s, x, y, unilateral=False):
        k = s.clave(x, y); s.puntos.add(k); (s.blandos if unilateral else s.fijos).add(k)             # unilateral: solo sostiene hacia arriba

    def carga(s, x, y, caso, P):
        k = s.clave(x, y); s.puntos.add(k); s.P.setdefault(k, {}); s.P[k][caso] = s.P[k].get(caso, 0.0)+P

    def _xy(s, m, t): return s.clave(t, m['c']) if m['eje'] == 'x' else s.clave(m['c'], t)

    def resolver(s, casos, unilateral=None):
        """unilateral: {caso: factor}. Si se da, los apoyos continuos (muros) que con esa combinación tirarían hacia abajo se sueltan y se recalcula."""
        eps = 1e-6
        # abscisas de cada barra: extremos, cruces, apoyos y cargas puntuales sobre su eje, cortes de carga y subdivisión
        for m in s.miembros:
            est = {round(m['a'], 4), round(m['b'], 4)}
            for o in s.miembros:
                if o['eje'] != m['eje'] and o['a']-eps <= m['c'] <= o['b']+eps and m['a']-eps <= o['c'] <= m['b']+eps: est.add(round(o['c'], 4))
            for (x, y) in s.puntos:
                t, c = (x, y) if m['eje'] == 'x' else (y, x)
                if abs(c-m['c']) < eps and m['a']-eps <= t <= m['b']+eps: est.add(round(t, 4))
            for s0, s1, _ in m['q']: est |= {round(max(s0, m['a']), 4), round(min(s1, m['b']), 4)}
            for s0, s1 in m['apoyado']: est |= {round(max(s0, m['a']), 4), round(min(s1, m['b']), 4)}
            if m['emp'] is not None: est.add(round(m['emp'], 4))
            est = sorted(est); fino = [est[0]]
            for u, v in zip(est, est[1:]):
                n = max(1, int(np.ceil((v-u)/s.paso-1e-9)))
                fino += [round(u+(v-u)*i/n, 6) for i in range(1, n+1)]
            m['est'] = fino
        nod = {}
        for m in s.miembros:
            for t in m['est']: nod.setdefault(s._xy(m, t), len(nod))
        for k in s.fijos | s.blandos | set(s.P):
            if k not in nod: raise ValueError(f"punto {k} fuera de toda barra")
        nw = len(nod); gdl = nw; s.nod = nod
        for m in s.miembros:
            m['w'] = [nod[s._xy(m, t)] for t in m['est']]; m['r'] = list(range(gdl, gdl+len(m['est']))); gdl += len(m['est'])
        K = np.zeros((gdl, gdl)); F = {c: np.zeros(gdl) for c in casos}; fijos = {nod[k] for k in s.fijos}; cont = {nod[k] for k in s.blandos}
        for m in s.miembros:
            m['qe'] = []
            for i, (u, v) in enumerate(zip(m['est'], m['est'][1:])):
                L = v-u; k = m['EI']/L**3*np.array([[12, 6*L, -12, 6*L], [6*L, 4*L*L, -6*L, 2*L*L], [-12, -6*L, 12, -6*L], [6*L, 2*L*L, -6*L, 4*L*L]])
                d = [m['w'][i], m['r'][i], m['w'][i+1], m['r'][i+1]]; K[np.ix_(d, d)] += k
                med = (u+v)/2; qe = {c: sum(qq.get(c, 0.0) for s0, s1, qq in m['q'] if s0-eps <= med <= s1+eps) for c in casos}
                m['qe'].append(qe)
                for c in casos: F[c][d] += qe[c]*np.array([L/2, L*L/12, L/2, -L*L/12])
            for s0, s1 in m['apoyado']:
                cont |= {m['w'][i] for i, t in enumerate(m['est']) if s0-eps <= t <= s1+eps}
            if m['emp'] is not None: fijos.add(m['r'][m['est'].index(round(m['emp'], 6))])
        for k, pp in s.P.items():
            for c, v in pp.items(): F[c][nod[k]] += v
        cont -= fijos; s.sueltos = 0
        for vuelta in range(40):
            fij = sorted(fijos | cont); libres = np.array([i for i in range(gdl) if i not in set(fij)])
            Kll = K[np.ix_(libres, libres)]; s.u = {}; s.reac = {}
            U = np.linalg.solve(Kll, np.column_stack([F[c][libres] for c in casos]))
            for j, c in enumerate(casos):
                u = np.zeros(gdl); u[libres] = U[:, j]; s.u[c] = u
                s.reac[c] = F[c]-K @ u                              # en los grados fijos: fuerza hacia arriba que pone el apoyo (kN)
            if not unilateral: break
            tiran = {i for i in cont if sum(f*s.reac[c][i] for c, f in unilateral.items()) < -1e-7}
            if not tiran: break
            cont -= tiran; s.sueltos += len(tiran)
        fijos = fij; s.fij = set(fijos); s.casos = casos; inv = {v: k for k, v in nod.items()}
        s.R = {c: {inv[i]: float(s.reac[c][i]) for i in fijos if i < nw} for c in casos}       # reacción de cada apoyo (kN, + = sostiene)
        # esfuerzos: por barra y caso, en cada abscisa (los dos lados) y en el medio de cada tramito
        for m in s.miembros:
            m['M'] = {}; m['V'] = {}; m['wd'] = {}; m['Memp'] = {}
            for c in casos:
                u = s.u[c]; Ms = []; Vs = []
                for i, (a, b) in enumerate(zip(m['est'], m['est'][1:])):
                    L = b-a; q = m['qe'][i][c]; d = [m['w'][i], m['r'][i], m['w'][i+1], m['r'][i+1]]
                    k = m['EI']/L**3*np.array([[12, 6*L, -12, 6*L], [6*L, 4*L*L, -6*L, 2*L*L], [-12, -6*L, 12, -6*L], [6*L, 2*L*L, -6*L, 4*L*L]])
                    f = k @ u[d]-q*np.array([L/2, L*L/12, L/2, -L*L/12]); M0, V0 = f[1], -f[0]
                    Ms.append((M0, M0+V0*L/2-q*L*L/8, -f[3])); Vs.append((V0, f[2]))
                m['M'][c] = np.array(Ms); m['V'][c] = np.array(Vs); m['wd'][c] = u[m['w']]
                if m['emp'] is not None: m['Memp'][c] = float(-s.reac[c][m['r'][m['est'].index(round(m['emp'], 6))]])
        return s

    def comb(s, m, campo, coef):
        """Combinación lineal de casos para una barra: campo 'M', 'V' o 'wd'; coef {caso: factor}."""
        return sum(f*m[campo][c] for c, f in coef.items())

    def reaccion(s, coef): return {k: sum(f*s.R[c][k] for c, f in coef.items()) for k in s.R[s.casos[0]]}


def _prueba():
    """Contraste con soluciones cerradas: viga simple, voladizo, viga de dos tramos y viga que apoya en otra."""
    EI, q, L = 1000.0, 2.0, 4.0
    g = Emparrillado(0.25); g.miembro('v', 'v', 'x', 0, 0, L, EI, q=[(0, L, {'D': q})]); g.apoyo(0, 0); g.apoyo(L, 0); g.resolver(['D']); m = g.miembros[0]
    assert abs(m['M']['D'].max()-q*L*L/8) < 1e-6 and abs(m['wd']['D'].max()-5*q*L**4/(384*EI)) < 1e-7 and abs(g.R['D'][(0, 0)]-q*L/2) < 1e-7
    g = Emparrillado(0.25); g.miembro('v', 'v', 'x', 0, 0, L, EI, q=[(0, L, {'D': q})], empotrado=0); g.apoyo(0, 0); g.resolver(['D']); m = g.miembros[0]
    assert abs(m['M']['D'].min()+q*L*L/2) < 1e-6 and abs(m['wd']['D'].max()-q*L**4/(8*EI)) < 1e-7 and abs(m['Memp']['D']+q*L*L/2) < 1e-6
    g = Emparrillado(0.25); g.miembro('v', 'v', 'y', 0, 0, 2*L, EI, q=[(0, 2*L, {'D': q})])
    for y in (0, L, 2*L): g.apoyo(0, y)
    g.resolver(['D']); m = g.miembros[0]
    assert abs(m['M']['D'].min()+q*L*L/8) < 1e-6 and abs(g.R['D'][(0, L)]-1.25*q*L) < 1e-7
    g = Emparrillado(0.25); g.miembro('a', 'a', 'x', 0, 0, L, EI); g.miembro('b', 'b', 'y', L/2, -1, 1, EI, q=[(-1, 1, {'D': q})])     # b apoya en el medio de a y en un extremo
    g.apoyo(0, 0); g.apoyo(L, 0); g.apoyo(L/2, -1); g.resolver(['D']); a = g.miembros[0]
    # b: viga de 2 m apoyada en y = -1 (fijo) y en y = 0 (elástico): equilibrio de momentos respecto de y = -1 -> la carga 2q a 1 m reparte R0·1 = 2q·1
    assert abs(a['M']['D'].max()-(2*q)*L/4) < 1e-6 and abs(sum(g.R['D'].values())-2*q) < 1e-7
    return True


if __name__ == '__main__':
    print('emparrillado: pruebas', 'bien' if _prueba() else 'MAL')
