"""Escribe el informe del análisis estructural (estado dibujado en las láminas E1 a E8) con los números de analisis_estructural.numeros():
estructura/analisis_estructural.md, .html y .pdf. Se llama desde analisis_estructural.py."""
import os, re, subprocess, shutil, datetime, math
import geometria as G

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SAL = os.path.join(RAIZ, 'estructura')
OK, JUSTO, NO, FALTA = '✔ Verifica', '⚠ Justo', '✘ No verifica', '? Falta dato'
c = lambda v, n=1: f"{v:.{n}f}".replace('.', ',')           # número con coma decimal
t = lambda kN: kN/9.81                                       # kN a toneladas
pct = lambda u: f"{round(u*100)}\u00a0%"
ver = lambda uso, justo=0.92: OK if uso <= justo else JUSTO if uso <= 1.0 else NO
m2 = lambda v: c(v, 2) if abs(round(v, 2)-v) < 1e-9 else c(v, 3)       # 3,675 no se redondea
pos = lambda p: f"({m2(p[0])}; {m2(p[1])})"


def envolvente(*tablas):
    """Máximos por barra entre varias hipótesis (con muros / sin muros)."""
    out = {}
    for tb in tablas:
        for r in tb:
            o = out.setdefault(r['nombre'], dict(r))
            for k in ('Mp', 'Mn', 'V', 'fl'): o[k] = max(o[k], r[k])
    return out


def peor(env, Rp=None, Rn=None):
    """(uso máximo, nombre, exigencia, resistencia) de una envolvente; Rp/Rn reemplazan la resistencia de la tabla."""
    m = (0.0, '', 0.0, 0.0)
    for r in env.values():
        for M, R in ((r['Mp'], Rp or r['Rp']), (r['Mn'], Rn or r['Rn'])):
            if M/R > m[0]: m = (M/R, r['nombre'], M, R)
    return m


def plano(N):
    """Planta de fundación con la carga de servicio de cada pilotín (t), en SVG."""
    E, mx, my = 46, 58, 44; W = 12.6*E+2*mx; H = 5.7*E+2*my+46
    X = lambda x: mx+x*E; Y = lambda y: my+(5.7-y)*E
    s = [f'<svg class="plano" viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Planta de fundación con la carga de cada pilotín en toneladas">']
    for k, v, a, b in G.VF+[G.VC]+G.VCORTAS:
        p = (X(a), Y(v), X(b), Y(v)) if k == 'y' else (X(v), Y(a), X(v), Y(b))
        s.append('<line class="viga" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % p)
    for x in sorted({p[0] for p in N['pil']}): s.append(f'<text class="eje" x="{X(x):.1f}" y="{Y(0)+34:.1f}" text-anchor="middle">{c(x, 2)}</text>')
    for y in (0, 1.8, 3.75, 5.7): s.append(f'<text class="eje" x="{X(0)-30:.1f}" y="{Y(y)+4:.1f}" text-anchor="end">{c(y, 2)}</text>')
    s.append(f'<text class="eje" x="{W/2:.0f}" y="14" text-anchor="middle">fondo (norte)</text><text class="eje" x="{W/2:.0f}" y="{Y(0)+52:.0f}" text-anchor="middle">frente (sur) · medidas en metros desde el eje del muro oeste y del frente</text>')
    cap = N['cap_su'][150]; usadas = set()
    for p, (_, _, kN) in sorted(N['pil'].items()):
        v = t(kN); clase = 's1' if v < 1.5 else 's2' if v < 2.5 else 's3' if v < 3.5 else 's4' if v < 4.5 else 's5'; usadas.add(clase)
        s.append(f'<g><title>Pilotín {pos(p)}: {c(v)} t, el {pct(v/cap)} de la capacidad estimada a −{c(G.PROF, 2)} m con un firme típico</title>'
                 f'<circle class="pil {clase}" cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="10"/><text class="val" x="{X(p[0]):.1f}" y="{Y(p[1])-15:.1f}" text-anchor="middle">{c(v)}</text></g>')
    s.append('</svg>')
    ley = ''.join(f'<span><i class="sw {k}"></i>{txt}</span>' for k, txt in (('s1', 'menos de 1,5 t'), ('s2', '1,5 a 2,5 t'), ('s3', '2,5 a 3,5 t'), ('s4', '3,5 a 4,5 t'), ('s5', 'más de 4,5 t')) if k in usadas)
    return ('<figure>' + ''.join(s) + f'<div class="leyenda">{ley}</div><figcaption>Carga de servicio de cada pilotín, en toneladas, con el techo cargado al máximo y contando su peso propio. '
            'Se toma la mayor entre las dos hipótesis (con muros y sin muros). Los números están también en el cuadro de abajo.</figcaption></figure>')


def texto(N):
    hoy = datetime.date.today(); MES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
    cs, cs3 = N['cap_su'], N['cap_su_3']; cref = cs[150]; npil = len(N['pil']); pp = N['pp_pil']; T = t(N['total']); Tp = T+npil*t(pp)
    pm = max(N['pil'].items(), key=lambda kv: kv[1][2]); pmax = t(pm[1][2]); P, F = c(G.PROF, 2), c(G.FIRME, 2); dentro = c(G.PROF-G.FIRME, 2)
    tir = N['tirantes']['euc']; pub, priv, hall = tir['publico'], tir['privado'], tir['hall']
    fl = lambda r, tipo, luz: next(x for x in r['flechas'] if x[0] == tipo and abs(x[1]-luz) < 0.03)
    f39 = fl(pub, 'tramo', 3.9); vol = fl(pub, 'voladizo', 1.22); p1, p2 = N['tirantes']['pino1']['publico'], N['tirantes']['pino2']['publico']; f39p1 = fl(p1, 'tramo', 3.9)
    vh = N['viga_hall']; ipn = N['ipn']; i2 = ipn['S2']; fipn = i2['dD']+i2['dL']
    e1, e2 = envolvente(N['enc']['S1']), envolvente(N['enc']['S2']); pe1, pe2 = peor(e1), peor(e2)
    fd = envolvente(N['fund']['F1']['tabla'], N['fund']['F2']['tabla']); pfd = peor(fd); Vfd = max(r['V'] for r in fd.values())
    vr = N['vf_res']; tor = N['torsion']; bt = round(G.ANCHO_TORSION*1000); T15, T25 = tor[150], tor[bt]; at = round(G.ANCHO_TORSION*100)
    col = N['col_ver']; cs2 = N['col']['S2']; cmax = max(cs2.items(), key=lambda kv: kv[1][0]); vi = N['viento']; hi = N['hinch']
    mur = N['muros'][0]; ec = N['enc_corte']; ecm = N['enc_corte_max']['S2']; A_ = G.ARM
    hu_b, hu_a = 1.6*hi['bajo'], 1.6*hi['alto']; aguanta = hi['ancla']+pp+hi['pmin']
    L = []; A = L.append

    A(f"""# Análisis estructural de Casa Campito

*{hoy.day} de {MES[hoy.month-1]} de {hoy.year}. Verificación de la estructura **tal como está dibujada hoy** en las láminas E1 a E8. Los planos, el cómputo, el modelo 3D y este cálculo leen las medidas del mismo archivo (`herramientas/geometria.py`), así que no pueden contar cosas distintas. Reglamentos: CIRSOC 101 (cargas), 102 (viento), 201 (hormigón), 301 (acero), 501-E (mampostería) y 601 (madera), ediciones 2005, comparadas con las de 2024-2025 en la sección 9.*

## 1. Respuesta corta

**Con los datos que hay, todo lo que se calculó verifica.** La casa, con el techo cargado al máximo que pide el reglamento, pesa **{c(T)} t** ({c(Tp)} t con los pilotines). El pilotín más cargado recibe **{c(pmax)} t**. Si el suelo firme de este lote es como el típico de la zona, un pilotín de 25 cm a −{P} m admite unas **{c(cref)} t**: trabaja al {pct(pmax/cref)}.

**Tres cosas no se pueden asegurar desde acá**, y no son detalles:

1. **El suelo del lote.** El único dato es un estudio de otro terreno, a cinco cuadras, que conozco por un resumen. Si el firme resultara blando, el mismo pilotín admitiría {c(cs[75])} t y no alcanzaría. Por eso lo primero en obra son **tres pozos de prueba hasta −4,00 m** (sección 3.3), y lo ideal es un estudio de suelos propio.
2. **El ladrillo de los muros.** La casa necesita los muros para el viento: las columnas de 15 × 15 solas no alcanzan. **Esto choca con lo que se había decidido, que la estructura de hormigón se sostuviera sola sin contar los muros: para el peso lo hace; para el viento, no.** Y el reglamento de mampostería no reconoce el **ladrillo hueco común** como muro resistente. Hay que decidir, con quien firme, si los muros que trabajan van de **bloque cerámico portante** (sección 6).
3. **La firma.** Esto es un cálculo de verificación hecho por un programa y revisado por otro cálculo independiente. No reemplaza al profesional matriculado que se hace responsable.

**¿Se puede hundir?** Si los pilotines llegan al firme y el firme es el de la zona, no: la carga queda muy por debajo de lo que el suelo aguanta. **El riesgo real de este terreno es la arcilla de arriba**, que se hincha y se contrae con la humedad. Se resuelve con reglas de obra que ya están en los planos: pilotines hasta el firme y con manga, telgopor bajo las vigas, pilotines armados en todo el largo y el agua lejos de la casa.

## 2. Qué se cambió en los planos

Todo esto ya está dibujado (E1 a E8), computado y en el modelo 3D.

| Pieza | Cómo quedó | Por qué |
|---|---|---|
| Pilotines (E1) | **{npil}**, Ø25, en filas, nunca a menos de 1,50 m uno de otro. Hasta **−{P} m**: {dentro} m dentro del firme. **Doble manga de polietileno** de 0,00 a −{F}. {A_['pilotin']['barras'][0]} Ø{A_['pilotin']['barras'][1]} en todo el largo | A −1,50 quedaban dentro de la arcilla que se mueve. El de (11,10; 2,40) es nuevo: la viga entre baño y dormitorio recorría 3 m sin apoyo |
| Vigas de fundación (E2) | 15 × 30 sobre 5 cm de telgopor, bajo todos los muros. Abajo 2 Ø10, arriba 3 Ø8, estribos Ø6 c/12. **Frente y fondo de corrido** (también por la entrada y el patio) y la viga entre baño y dormitorio cruza el pasillo. Los tabiques interiores, de ladrillo del 8, van sobre el contrapiso: **sin vigas cortas ni voladizos** | Si la arcilla se hincha aplasta el telgopor y no levanta la viga. Los cambios del 13 de diciembre son marcas del usuario (sección 4.2) |
| Columnas (E3) | {len(G.COL)} de 15 × 15, 4 Ø8, estribos c/12 | Sin columna sobre los pilotines de y = 3,75 (usuario, 30/12) |
| Encadenado (E4) | Sigue los muros, no las vigas. 15 × 20, abajo 2 Ø10 (3 en frente y fondo), arriba 3 Ø8. **Fondo del estar de 15 × 30** con 3 Ø10 arriba y abajo. Estribos c/15 y c/8 junto a las columnas | Para que se sostenga aun sin contar los muros |
| Techo (E7, nueva) | Tirantes 2×6" cada 60 cm, IPN 220 en el estar, **vigas de madera** (dos 2×6" juntos) en la entrada y el patio, apoyadas {round(G.APOYO_VM*100)} cm en cada muro. Una atadura de Ø6 por tirante y apoyo | Sin esas vigas los tirantes de la entrada y el patio volaban 2,67 y 3,93 m |
| Notas de obra (E8, nueva) | Protocolo de pozos, hormigón, recubrimientos, armado y lo que queda por decidir | Para el que perfora y el albañil |

**Decisiones que tomé yo, porque no hubo respuesta y había que seguir** (todas se cambian con una constante en `geometria.py` y se rehace todo):

- Vigas de entrada y patio **de madera, por debajo** de los tirantes (las otras opciones eran madera a ras u hormigón).
- Tirantes del estar de **2×6"** (pasan en resistencia; la flecha final pasa lo recomendado, sección 5.1).
- Pilotines con **4 Ø10 y manga** de polietileno.
- Profundidad **−{P} m** en vez de −3,00 (sección 3.2) (sección 3.2): sale de las verificaciones de hoy.
""")

    filas = [
        (f'Pilotín más cargado {pos(pm[0])}, firme típico (su = 150 kPa)', f'{c(pmax)} t', f'{c(cref)} t', pmax/cref, None),
        ('Lo mismo si el firme es blando (su = 75 kPa)', f'{c(pmax)} t', f'{c(cs[75])} t', pmax/cs[75], FALTA+': lo dicen los pozos de prueba (3.3)'),
        ('Tirón de la arcilla sobre el hierro del pilotín, mayorado, caso medio', f'{c(hu_b, 0)} kN', f'{c(hi["resiste"], 0)} kN', hu_b/hi['resiste'], None),
        ('Lo mismo, caso alto (sin manga)', f'{c(hu_a, 0)} kN', f'{c(hi["resiste"], 0)} kN', hu_a/hi['resiste'], NO+': sin manga no alcanza; por eso la manga (3.4)'),
        ('Vigas de fundación, flexión (la peor)', f'{c(pfd[2])} kNm', f'{c(pfd[3])} kNm', pfd[0], None),
        ('Vigas de fundación, corte', f'{c(Vfd)} kN', f'{c(vr["corte"][1])} kN', Vfd/vr['corte'][1], None),
        ('Columna más cargada, compresión', f'{c(col["Pu"], 0)} kN', f'{c(col["fPn"], 0)} kN', col['Pu']/col['fPn'], None),
        ('Columnas sueltas frente al viento, sin muros', f'{c(vi["col_M"])} a {c(2*vi["col_M"])} kNm', f'{c(col["fMn"])} kNm', vi['col_M']/col['fMn'], NO+': el viento lo llevan los muros (6)'),
        ('Encadenado, contando los muros', f'{c(pe1[2])} kNm', f'{c(pe1[3])} kNm', pe1[0], None),
        ('Encadenado sin contar los muros', f'{c(pe2[2])} kNm', f'{c(pe2[3])} kNm', pe2[0], None),
        ('Encadenado, corte (tramo de 15 × 30)', f'{c(ecm)} kN', f'{c(ec["c30"][1])} kN', ecm/ec['c30'][1], None),
        ('Muro más cargado (machón de 60 cm del fondo del estar)', f'{c(mur[4]/120, 2)} N/mm²', 'según el ladrillo', None, FALTA+': tipo de ladrillo (6)'),
        ('IPN 220, con los tirantes fijados al ala', f'{c(i2["Mu"])} kNm', f'{c(ipn["fMn"])} kNm', i2['Mu']/ipn['fMn'], None),
        ('IPN 220, sin fijar los tirantes', f'{c(i2["Mu"])} kNm', f'{c(ipn["fMn_sin_arriostrar"])} kNm', i2['Mu']/ipn['fMn_sin_arriostrar'], NO+': por eso cada tirante va fijado al ala (5.3)'),
        ('IPN 220, flecha con todo el techo cargado', f'{c(fipn*1000, 0)} mm', f'{c(7200/300, 0)} mm', fipn*1000/24, None),
        ('Tirantes del estar (3,90 m), resistencia', f'{c(pub["fb"])} N/mm²', f'{c(pub["Fb"])} N/mm²', pub['fb']/pub['Fb'], None),
        ('Tirantes del estar, flecha por sobrecarga', f'{c(f39[3]*1000)} mm', f'{c(f39[5]*1000)} mm', f39[3]/f39[5], None),
        ('Tirantes del estar, flecha final con los años', f'{c(f39[4]*1000)} mm', f'{c(f39[6]*1000)} mm', f39[4]/f39[6], JUSTO+': es estética, no de seguridad (5.1)'),
        ('Tirantes de entrada y patio', f'{c(hall["fb"])} N/mm²', f'{c(hall["Fb"])} N/mm²', hall['fb']/hall['Fb'], None),
        ('Tirantes de dormitorio y baño', f'{c(priv["fb"])} N/mm²', f'{c(priv["Fb"])} N/mm²', priv['fb']/priv['Fb'], None),
        ('Vigas de madera de entrada y patio (dos 2×6")', f'{c(vh["fb"])} N/mm²', f'{c(vh["Fb"])} N/mm²', vh['fb']/vh['Fb'], None),
        ('Punta del alero del fondo con una persona parada', f'{c(N["punta"]["fb"])} N/mm²', f'{c(N["punta"]["Fb"]["Eucalipto grandis clase 2"])} N/mm²', N['punta']['fb']/N['punta']['Fb']['Eucalipto grandis clase 2'], None),
        ('Atadura de cada tirante contra el viento (un Ø6)', f'{c(vi["ancla"])} kN', '10,7 kN', vi['ancla']/10.7, None),
        ('Que el viento levante la casa entera', f'{c(vi["levante"], 0)} kN', f'{c(vi["peso"], 0)} kN', vi['levante']/vi['peso'], None),
    ]
    A("### Cuadro de verificación\n\nCada fila compara lo que la pieza tiene que aguantar (mayorado como pide el reglamento) con lo que resiste. Uso = exigencia ÷ resistencia. Madera: eucalipto grandis clase 2. 1 kN son unos 100 kg; 1 kNm, unos 100 kg·m.\n")
    A("| Pieza | Exigencia | Resistencia | Uso | Veredicto |\n|---|---|---|---|---|")
    for nom, ex, re_, uso, v in filas: A(f"| {nom} | {ex} | {re_} | {pct(uso) if uso is not None else ''} | {v or ver(uso)} |")

    A(f"""
## 3. Fundaciones

### 3.1 El suelo

No hay estudio de suelos de este lote. Hay un resumen, hecho por otra IA y guardado en `pancho/conversacion_proyecto_campo.html`, del **Estudio de Suelos N.º 11258 (Arana, La Plata), Ing. Leoni y Asociados**, de un terreno a cinco cuadras:

- Hasta **−2,00 m**: limo arcilloso de alta plasticidad (MH), **activo**: se hincha y se contrae con la humedad.
- Desde **−2,00 m**: suelo firme, limo duro con nódulos calcáreos (tosca). Sin napa hasta −6,00 m.
- Un pilotín de 30 cm admitiría 10 t a −2,50 m y 13 t a −3,00 m.
- El suelo cambia de un sondeo a otro: en uno el firme aparecía desde arriba y en otro recién a −2,00 m.

Ese resumen **no trae** los golpes de los ensayos (SPT), la resistencia del firme ni cómo se sacaron las 10 y 13 t. "Pilotín con 4 Ø10 o 4 Ø12" era criterio de la otra IA, no del estudio.

### 3.2 Cuánto aguanta un pilotín

En la versión anterior de este informe reduje las 13 t del estudio por el área de la punta. Esa cuenta queda del lado seguro, pero **no verifica nada**: depende de un número que no sé cómo se obtuvo. Ahora la capacidad se calcula con la fórmula de mecánica de suelos para arcillas firmes: punta 9·su·área con factor de seguridad 3, más el roce del fuste 0,55·su solo dentro del firme, con factor 2. El valor que manda es **su**, la resistencia al corte del firme, que no conozco. Por eso, tres casos:

| Firme | su | Admite a −3,00 m | Admite a −{P} m | Uso del pilotín más cargado a −{P} |
|---|---|---|---|---|
| Blando para la zona | 75 kPa | {c(cs3[75])} t | {c(cs[75])} t | {pct(pmax/cs[75])} |
| **Típico de la zona** (Pampeano firme) | **150 kPa** | {c(cs3[150])} t | **{c(cs[150])} t** | **{pct(pmax/cs[150])}** |
| Duro | 300 kPa | {c(cs3[300])} t | {c(cs[300])} t | {pct(pmax/cs[300])} |

Con la punta a −3,00 m y el firme típico, el pilotín más cargado quedaba al {pct(pmax/cs3[150])}: demasiado justo para algo que no se puede ver. A −{P} m, con {dentro} m dentro del firme, queda al {pct(pmax/cs[150])} y además ancla mejor contra el tirón de la arcilla (3.4). Cuesta {c(npil*math.pi*0.125**2*0.5, 2)} m³ más de hormigón. Agrandar el diámetro a 30 cm daba lo mismo con casi el triple de hormigón.

Para que verifique hace falta un firme con su de 120 a 140 kPa o más. La manera barata de saberlo son los pozos de prueba; la segura, un estudio de suelos con dos sondeos de 6 m (CIRSOC 401) o el PDF original del estudio N.º 11258.

### 3.3 Protocolo de los pozos (está en E1 y E8)

1. **Antes que nada, tres pozos de prueba hasta −4,00 m**: dos esquinas y el centro. Cada 50 cm, anotar color, dureza y humedad, y a qué profundidad aparece la tosca.
2. El firme sirve si **el pulgar no lo hunde** y solo se raya con la uña.
3. Cada pilotín entra {dentro} m en el firme y nunca termina más arriba de −{P}. Si el firme aparece más abajo de −{F}, el pozo se alarga lo mismo.
4. **Parar y avisar** si a −2,50 no apareció el firme, si hay agua o barro en el pozo, si hay relleno, o si el firme cambia más de 50 cm entre pozos vecinos.
5. Pozo seco y fondo limpio; hormigonar el mismo día, de una vez. Anotar cuánto hormigón entra en cada uno (unos {round(math.pi*0.125**2*G.PROF*1000)} litros).

### 3.4 La arcilla que se hincha

Los dos metros de arriba se mueven con la humedad. El pilotín los atraviesa y la arcilla, al hincharse, lo agarra del costado y tira hacia arriba: entre **{c(hi['bajo'], 0)} y {c(hi['alto'], 0)} kN** por pilotín con una adherencia de 30 a 60 kPa. Es una estimación: el estudio vecino no da ese número.

- **El hierro**: mayorado, el tirón es de {c(hu_b, 0)} a {c(hu_a, 0)} kN, y 4 Ø10 resisten {c(hi['resiste'], 0)} kN. Alcanza en el caso medio, no en el alto.
- **El anclaje**: lo que retiene al pilotín es el tramo en el firme ({c(hi['ancla'], 0)} kN a −{P}), su peso ({c(pp, 1)} kN) y lo que tiene encima (desde {c(hi['pmin'], 1)} kN en el menos cargado): unos {c(aguanta, 0)} kN. Alcanza para el caso medio y no para el alto.
- **Por eso la doble manga de polietileno** de 0,00 a −{F}: la arcilla resbala en vez de agarrar el fuste, y el tirón baja a una fracción. Con la manga, 4 Ø10 y {dentro} m en el firme alcanzan. **Sin manga habría que pasar a 4 Ø12** ({c(hi['resiste12'], 0)} kN) y aun así el anclaje quedaría justo en el caso alto.
- **Las vigas**: con 5 cm de telgopor debajo, la arcilla aplasta el telgopor y no las empuja.
- **El agua lejos**: vereda perimetral, desagües a más de 2 m, cañerías sin pérdidas, ningún árbol grande cerca. La arcilla solo se mueve si cambia de humedad.

### 3.5 Carga de cada pilotín

{plano(N)}

| Pilotín (x; y) | Con muros | Sin contar muros | Con peso propio | Uso a −{P} (firme típico) |
|---|---|---|---|---|""")
    for p, (a, b, m) in sorted(N['pil'].items(), key=lambda kv: -kv[1][2]):
        A(f"| {pos(p)}{' nuevo' if p == (11.1, 2.4) else ''} | {c(t(a))} t | {c(t(b))} t | **{c(t(m))} t** | {pct(t(m)/cref)} |")
    A(f"""
"Con muros": el techo baja repartido por las paredes. "Sin contar muros": baja todo por las {len(G.COL)} columnas. La casa real va a estar entre las dos; se toma la mayor.

**Asientos.** El modelo supone que todos los pilotines bajan lo mismo. La revisión independiente calculó que una diferencia de 3,5 a 7 mm entre dos pilotines vecinos agotaría la viga de fundación. Con pilotines apoyados en el firme y cargados a la mitad de lo que admiten, los asientos son de milímetros; pero eso es exactamente lo que garantizan los pozos de prueba y lo que no se puede garantizar desde acá.

## 4. Vigas de fundación

### 4.1 Flexión y corte

Sección 15 × 30, hormigón de 15 MPa en el cálculo (en obra, H-20 o más), altura útil 24 cm (5 cm de recubrimiento abajo). Resisten {c(vr['ab'])} kNm con 2 Ø10 abajo y {c(vr['ar'])} kNm con 3 Ø8 arriba.

| Viga | Abajo: exigido / resiste | Arriba: exigido / resiste | Corte | Veredicto |
|---|---|---|---|---|""")
    for nom, r in fd.items():
        u = max(r['Mp']/r['Rp'], r['Mn']/r['Rn']); A(f"| {nom} | {c(r['Mp'])} / {c(r['Rp'])} | {c(r['Mn'])} / {c(r['Rn'])} | {c(r['V'])} kN | {ver(u)} ({pct(u)}) |")
    A(f"""
Momentos en kNm, envolvente de las dos hipótesis. El corte mayor es de {c(Vfd)} kN y los estribos Ø6 cada 12 cm resisten {c(vr['corte'][1])} kN.

### 4.2 Cambios del 13 de diciembre: tabiques sobre el contrapiso

Marcas del usuario en su capa del plano:

- **Las vigas del frente y del fondo siguen de corrido** por la entrada y el patio (x de 7,20 a 9,60). Esos tramos no tienen muro encima, pero cierran el anillo de la fundación: las dos alas quedan atadas también por el perímetro. Ya había pilotines en sus puntas.
- **La viga entre baño y dormitorio cruza el pasillo** hasta la viga x = 9,60.
- **El tabique del despensero no se hace.**
- **Los tabiques interiores (heladera, fondo del pasillo, ducha) y los umbrales de las puertas del baño y del dormitorio van sobre el contrapiso**, de ladrillo hueco del 8, sin viga. Se sacaron las cinco vigas cortas.

Consecuencias:

- **Ya no hay torsión.** Los dos tramos de {at} × 30 existían solo para sostener los tabiques en voladizo; ahora toda la viga de fundación es de 15 × 30. Lo que queda es corte común: las bielas trabajan al {pct(T15['uso'])}.
- El muro del fondo del pasillo **no apoya el encadenado**: entre el último ladrillo y el encadenado va una junta blanda de 2 cm (telgopor o espuma), para que el encadenado no cargue un tabique que está sobre el contrapiso. El encadenado de ese tramo ya verificaba sin muros (caso S2).
- **El contrapiso tiene que sostener esos tabiques**: malla Ø6 cada 15 cm y 10 cm de espesor en una franja de 60 cm bajo cada uno, sobre relleno bien compactado. En el encuentro con un muro que está sobre viga va una junta (buña o sellador): el contrapiso y la viga se mueven distinto y ahí puede aparecer una fisura. En la ducha, la impermeabilización sube por esa junta.
- La casa pesa menos sobre los pilotines y el más cargado baja a {c(pmax)} t.

## 5. Techo

### 5.1 Tirantes de 2×6" cada 60 cm

| Madera | Estar: tensión / admisible | Flecha por sobrecarga (3,90 m) | Flecha final | Veredicto |
|---|---|---|---|---|
| Eucalipto grandis clase 2 | {c(pub['fb'])} / {c(pub['Fb'])} N/mm² | {c(f39[3]*1000)} mm (límite {c(f39[5]*1000)}) | {c(f39[4]*1000)} mm (recomendado {c(f39[6]*1000)}) | {JUSTO}: resiste; la flecha final pasa lo recomendado |
| Pino elliottii o taeda clase 1 | {c(p1['fb'])} / {c(p1['Fb'])} N/mm² | {c(f39p1[3]*1000)} mm | {c(f39p1[4]*1000)} mm | {JUSTO}: resiste, se pasa de flecha |
| Pino elliottii o taeda clase 2 | {c(p2['fb'])} / {c(p2['Fb'])} N/mm² | | | {NO} |

- **Flecha**: con los años los tirantes del estar llegan a {c(f39[4]*1000, 0)} mm en el medio, y lo recomendado son {c(f39[6]*1000, 0)}. No es de seguridad: es que la panza se empieza a ver. Si molesta, los 11 tirantes del estar pueden ser de 2×8" o 3×6".
- **Sobrecarga alternada** (techo cargado entre apoyos y aleros vacíos): el momento sube 13 % y la tensión llega a unos 8,6 contra {c(pub['Fb'])} N/mm². Verifica.
- **Madera seca y clase 2 o mejor.** Con pino de segunda no verifica.
- **Alero del fondo** (1,22 m): la punta baja {c(vol[3]*1000, 0)} mm con sobrecarga (límite {c(vol[5]*1000, 0)}).

### 5.2 Vigas de madera de la entrada y del patio

Dos tirantes de 2×6" juntos, clavados cada 30 cm, por debajo de los tirantes, en la línea del frente y en la del fondo, apoyados {round(G.APOYO_VM*100)} cm en cada muro (el reglamento de mampostería pide 20 o más). Trabajan a {c(vh['fb'])} contra {c(vh['Fb'])} N/mm² y bajan {c(vh['dF']*1000, 0)} mm con los años.

### 5.3 IPN 220 (7,35 m)

- **Resistencia**: {c(i2['Mu'])} kNm exigidos contra {c(ipn['fMn'])} con los tirantes fijados al ala de arriba, y solo {c(ipn['fMn_sin_arriostrar'])} si no se fijan: **sueltos no alcanza**, así que cada tirante va fijado al ala de arriba (módulo de torsión de la tabla INTI-CIRSOC, 15,3 cm⁴, el menor de las tablas consultadas).
- **Con viento** el IPN trabaja al revés, con el ala de abajo comprimida y suelta: la revisión independiente lo estimó al 71-80 %. Pasa.
- **Flecha**: {c(i2['dD']*1000, 0)} mm por peso propio más {c(i2['dL']*1000, 0)} por sobrecarga, {c(fipn*1000, 0)} mm en total. Si se quiere recto a la vista, contraflecha de 1 cm.
- **Apoyos**: {c(i2['V'])} kN por punta, sobre una placa con dos bulones a la columna, que también toman el tirón del viento (unos 12 kN).

### 5.4 Viento

Viento de 46 m/s (Figura 1B del CIRSOC 102-2005, confirmado), campo abierto, casa cerrada, Kz = 0,87. Presión a la altura del techo: {c(vi['qh'], 2)} kN/m².

- **Succión**: {c(vi['succion'], 2)} kN/m² de promedio y {c(vi['succion_borde'], 2)} en bordes. El techo pesa 0,35: sin atar, se vuela.
- **Ataduras**: cada tirante tira hasta {c(vi['ancla'])} kN. Un Ø6 que nace en el encadenado y abraza el tirante resiste 10,7 kN. Tiene que pasar **sobre una planchuela** de 3 × 25 mm: directo sobre la madera la aplasta.
- **La casa entera**: el viento la levanta con {c(vi['levante'], 0)} kN y pesa, minorada, {c(vi['peso'], 0)} kN. No se levanta si la cadena está completa: tirante, atadura, encadenado, columna y viga de fundación.
- **El camino horizontal.** El frente y el fondo del estar miden 7,20 m entre muros transversales. El encadenado, solo, no alcanza a llevar el empuje de costado hasta esos muros (la revisión lo calculó al 187-281 %). Lo tiene que llevar el techo como **diafragma**: el cielorraso de fenólico de 18 mm, clavado a cada tirante y unido a los muros, lo hace con un corte bajo (2,5 kN/m). **Está pedido en las notas, pero el clavado y las uniones los tiene que definir quien firme.**

## 6. Columnas, muros y el reglamento de mampostería

**Columnas.** La más cargada es la de {pos(cmax[0])}, con {c(t(cmax[1][0]))} t de servicio si no se cuentan los muros: mayorado, {c(col['Pu'], 0)} kN contra {c(col['fPn'], 0)}. Para el peso alcanzan sobradas. **Para el viento no**: como pórtico, solas, quedan al límite en un sentido y pasadas en el otro. Por eso, en términos de reglamento, no son columnas de hormigón armado (el CIRSOC 201 pide lado de 20 cm y barras de 12) sino **encadenados verticales de una mampostería encadenada** (CIRSOC 501-E), y como tales cumplen con creces.

**Muros.** Son los que frenan el viento, y les sobra: {c(vi['empuje_NS'], 0)} kN de norte a sur y {c(vi['empuje_EO'], 0)} de este a oeste repartidos en unos 14 m de muro dan 0,02 N/mm². El más cargado por peso, un machón de 60 cm del fondo del estar, lleva {c(mur[4]/120, 2)} N/mm².

**Lo que el reglamento de mampostería no deja pasar tal como está** (revisión de mampostería de hoy):

1. **El ladrillo hueco común no portante no se admite como muro resistente.** Hace falta bloque cerámico portante de 12 (5 MPa o más) o ladrillo macizo, al menos en los cuatro muros perimetrales, en x = 7,20 o x = 9,60 y en y = 2,40. Con portante, la casa tiene 15,3 m de muro en un sentido y 13,6 en el otro contra 7,6 exigidos.
2. **Tres vanos pasan de 1,80 m**: el ventanal del fondo del estar (2,40) y los dos pasos del pasillo (2,25).
3. **Siete tramos de muro de menos de 60 cm** entre una abertura y una columna.
4. **El encadenado tendría que ir pegado al techo**, y desde el 29 de diciembre va lo más alto posible: arriba en +2,985, donde apoya el IPN, con 12 cm de ladrillo encima en el frente y 44 cm en el fondo. Si quien firma pide más, la salida es un encadenado de coronamiento de 12 cm con 3 Ø6 en el fondo.

**Las dos salidas para el viento**, a decidir: (a) contar con los muros, haciéndolos de bloque portante y cumpliendo los puntos de arriba; o (b) que el hormigón lo lleve solo, con columnas más grandes en los pórticos norte-sur (por ejemplo 20 × 20 con 4 Ø12 en el frente y el fondo; habría que calcularlo). La (a) es la habitual en una casa así; la (b) cambia la estructura y no la toqué.

No cambié ventanas, ladrillo ni columnas, ni agregué el coronamiento: son decisiones de proyecto, para tomar con quien firme. Están en E8 como "pendiente de decidir".

## 7. Encadenado

Calculado de dos maneras, y tiene que pasar las dos: **con muros** (apoya en las paredes y solo trabaja sobre las aberturas, que es lo que va a pasar) y **sin contar los muros** (va de columna a columna y lleva todo).

| Tramo | Con muros: abajo | Con muros: arriba | Sin muros: abajo | Sin muros: arriba | Veredicto |
|---|---|---|---|---|---|""")
    for nom, r in e2.items():
        a = e1[nom]; u = max(r['Mp']/r['Rp'], r['Mn']/r['Rn'], a['Mp']/a['Rp'], a['Mn']/a['Rn'])
        A(f"| {nom} | {c(a['Mp'])} / {c(a['Rp'])} | {c(a['Mn'])} / {c(a['Rn'])} | {c(r['Mp'])} / {c(r['Rp'])} | {c(r['Mn'])} / {c(r['Rn'])} | {ver(u)} ({pct(u)}) |")
    A(f"""
Momentos en kNm: exigido / resiste. **Corte**: con estribos cada 15 cm, más separados que la mitad de la altura útil, el reglamento no deja contarlos; el tramo de 15 × 20 resiste {c(ec['general'][1])} kN con el hormigón solo y {c(ec['apoyo'][1])} kN con los estribos cada 8 junto a las columnas. El corte solo pasa de {c(ec['general'][1])} kN a menos de 8 cm de una columna, dentro de la zona de c/8. El fondo del estar (15 × 30, c/12) resiste {c(ec['c30'][1])} kN contra {c(ecm)}.

## 8. Lo que dijo ChatGPT, punto por punto

Se recibió una revisión crítica de la versión anterior, hecha con ChatGPT (no está en el repo). **No estaba equivocado**: tenía razón en lo central, y casi todo ya se corrigió.

| Lo que dijo | ¿Tenía razón? | Qué se hizo |
|---|---|---|
| Los resultados buenos eran de cambios que no estaban en E1–E6 | **Sí**, cuando lo escribió | Los cambios están dibujados (E1 a E8) y este informe verifica lo dibujado, leyendo las medidas del mismo archivo que los planos |
| El suelo es de un lote vecino y el escalado por área no verifica la capacidad | **Sí** | La capacidad se calcula ahora con la fórmula de suelos para tres firmes posibles (3.2). En el blando no verifica: no se puede afirmar sin datos del lote. Pozos de prueba antes de todo y, mejor, estudio propio |
| Fórmulas de memoria; emparrillado sin torsión | **En parte** | Una revisión independiente rehízo las cuentas a mano: coinciden dentro del 5 % en las piezas principales. Encontró una verificación que faltaba (torsión), que no pasaba y se corrigió; desde el 13 de diciembre ya no hay voladizos y no hace falta (4.2) |
| Reglamentos de 2005; la Resolución SOP 11/2026 puso ediciones nuevas | **Sí, existe** | Comparadas en la sección 9. Lo más exigente (hormigón mínimo, recubrimientos) se pasó a las notas |
| Viento de 46 m/s y muros de ladrillo hueco no portante | **Sí**, y es lo más serio | El viento está confirmado. El ladrillo es la decisión pendiente más importante (6) |
| Falta plano de techo, resistencia del hormigón y uniones | **Sí** | E7 (techo) y E8 (notas, H-20 mínimo) son nuevas. Ataduras con planchuela e IPN con placa y bulones están pedidos; el clavado del diafragma lo define quien firme |
| Cotas de techo +3,33/+3,77 contra +3,10/+3,43 | **A medias** | Miden caras distintas. Al frente cierra: 3,10 bajo tirante + 15 cm de tirante + 7,5 de clavadera ≈ 3,33 arriba del techo. Al fondo sobran unos 11 cm que no pude explicar: hay que coordinarlo en un corte |
| "No se puede afirmar que esté bien dimensionada" | **Sí** | Verifica todo lo calculado con los datos que hay, pero el suelo y el ladrillo no son datos todavía. Esa frase sigue siendo cierta hasta que estén los pozos y la decisión del ladrillo |

## 9. Normativa: ediciones 2005 y 2024-2025

La **Resolución 11/2026** de la Secretaría de Obras Públicas (publicada el 21/01/2026, vigente desde el 22/01/2026) puso en vigencia los CIRSOC 101-2025, 102-2025, 200-2024 y 201-2025. Solo *invita* a provincias y municipios a adherir; no trae transición ni deroga las ediciones 2005. La Provincia de Buenos Aires adhirió a las 2005 por el Decreto 250/2021; no encontré adhesión a las nuevas. **Qué pide el municipio para una obra particular hay que preguntarlo.**

| Tema | 2005 (lo que se usó) | 2024-2025 | Efecto |
|---|---|---|---|
| Sobrecarga de techo liviano | 0,96 kN/m² | 0,45 kN/m² | Menos exigente: se dejó 0,96 |
| Viento | 46 m/s, 1,6W | 56,3 m/s, 1,0W | La presión mayorada da 4 % menos |
| Aleros | mismo coeficiente que el techo | cara de arriba + cara de abajo: 3,5 a 5,2 kN/m² | **Más exigente** para las fijaciones de chapa en los aleros: verificarlas |
| Hormigón | H-20 mínimo armado, H-25 en fundación | H-20; **H-30 en pilotes preexcavados** | En E8: H-20 como mínimo. El cálculo usa 15 MPa, del lado seguro |
| Recubrimientos | 5 cm en fundación, 2-3 cm en el resto | 5,5-6 cm en fundación y pilotes, 3,5-4 contra suelo | En E8: 6 cm en pilotines, 5 abajo en vigas, 3 en el resto |
| Columnas | lado ≥ 20 cm y barras ≥ Ø12 | igual | Las de 15 × 15 valen como encadenados verticales (6) |
| Kz (exposición C, hasta 5 m) | 0,87 | 0,87 | Se usaba 0,85: corregido |
| IPN 220, módulo de torsión | 15,3 cm⁴ (INTI-CIRSOC) | | Se usaba 18,6: corregido |

Con la edición 2025, además: los pilotines entran como pilotes preexcavados (φ = 0,55); su resistencia sobra igual. En vigas de 15 cm con 4 cm de recubrimiento lateral, 3 Ø8 no entran en una capa con la separación mínima: es otro punto para quien firme si se aplica 2025.

## 10. Revisión independiente del cálculo

Un segundo cálculo, hecho a mano y con otros programas, sin mirar los resultados de este:

| Pieza | Este cálculo | Independiente | Diferencia |
|---|---|---|---|
| Peso total D + L | 454,0 kN | 453,9 kN | 0 % |
| Pilotín más cargado, sin peso propio | 40,0 kN | 39,4 kN | −2 % |
| Tirante del estar: momento / flecha por sobrecarga | 1,42 kNm / 10,1 mm | 1,42 / 10,1 | 0 % |
| IPN: momento / flecha / reacción | 21,5 kNm / 19,1 mm / 11,7 kN | 21,4 / 19,1 / 11,7 | −1 % |
| Encadenado del fondo del estar, sin muros: M+ / M− | 8,5 / 14,3 kNm | 8,6 / 14,4 | +1 % |
| Viga de fundación x = 9,60: M+ / corte | 10,0 kNm / 23,1 kN | 11,2 / 25,4 | +12 % (verifica igual) |
| Voladizos: momento en el arranque | 3,26 / 3,91 kNm | 3,26 / 3,91 | 0 % |
| Torsión admitida en 15 × 30 | 2,59 kNm | 1,37 kNm | **−47 %: faltaba una verificación (4.2)** |
| Viga de madera doble: momento | 2,58 kNm | 2,61 kNm | +1 % |

Hallazgos de la revisión y qué se hizo: torsión (corregido; desde el 13 de diciembre ya no hay voladizos, 4.2); camino del viento por el techo (pedido como diafragma, 5.4); columnas solas frente al viento (ya se contaba con los muros, 6); tirón de la arcilla sin mayorar (mayorado ahora y resuelto con la manga, 3.4); asientos diferenciales (3.5); corte del encadenado mal informado (corregido, 7); sobrecarga alternada (5.1); hasta 5 % de peso sin contar (columnas y antepechos, no cambia ningún veredicto); la atadura aplasta la madera (planchuela, 5.4).

## 11. Cargas y supuestos

| Qué | Valor | De dónde sale |
|---|---|---|
| Peso del techo | 0,35 kN/m² | Chapa, clavaderas, aislación, cielorraso de fenólico de 18 mm y tirantes |
| Sobrecarga de techo | 0,96 kN/m² | CIRSOC 101-2005, art. 4.9.1 (la edición 2025 da 0,45) |
| Persona en el techo | 1 kN en el peor lugar | CIRSOC 101 |
| Muro de ladrillo hueco revocado | 1,58 kN/m² | 10,5 kN/m³ × 15 cm |
| Hormigón armado | 25 kN/m³ | CIRSOC 101 |
| Hormigón, resistencia en el cálculo | 15 MPa | Valor bajo a propósito. En obra, H-20 como mínimo |
| Acero | ADN 420; IPN de acero F-24 | |
| Viento | 46 m/s, exposición C, Kz 0,87 | CIRSOC 102-2005 |
| Combinaciones | 1,4 D; 1,2 D + 1,6 L; 0,9 D + 1,6 W | CIRSOC 201-2005 |
| Rigidez de vigas y encadenado | 35 % de la sin fisurar | CIRSOC 201 |
| Suelo firme | su de 75, 150 y 300 kPa | Rango de la zona: no hay dato del lote |

Peso total que baja a los pilotines: {c(N['total'], 0)} kN ({c(T)} t), {c(N['D_total'], 0)} kN de peso propio y {c(N['total']-N['D_total'], 0)} de sobrecarga de techo. El piso es un contrapiso sobre relleno compactado que no carga las vigas; si alguna vez se hace losa apoyada en las vigas, este análisis deja de valer.

## 12. Lo que falta para que no quede ninguna duda

1. **Los tres pozos de prueba** hasta −4,00 m, antes de perforar los pilotines. Y, si se puede, un estudio de suelos propio o el PDF del estudio N.º 11258.
2. **El ladrillo**: bloque cerámico portante en los muros que trabajan, o justificarlo de otra manera. Junto con eso, los vanos de más de 1,80 m, los tramos de muro cortos y el encadenado bajo el techo (6).
3. **El diafragma del techo y las uniones**: clavado del cielorraso, bulones del IPN, fijación de las chapas en los aleros (9).
4. **La madera**: eucalipto grandis clase 2 o mejor, seca. Y si molesta la flecha del estar, tirantes de 2×8" (5.1).
5. **Qué pide el municipio** (ediciones 2005 o 2025) y **la firma** de un profesional matriculado.
6. **Lo que no se calculó**: decks, pérgola, instalaciones, y los canes del alero lateral (64 cm que entran 14 en la pared: o se anclan al hormigón o el alero lo llevan las clavaderas). La zona no es sísmica.

## 13. Cómo se hizo

- El techo y la fundación son dos **emparrillados** de barras (`herramientas/emparrillado.py`): cada tirante, tramo de encadenado, IPN y viga de fundación es una barra; donde se cruzan, una apoya en la otra. El programa se prueba contra cuatro casos de solución conocida antes de cada corrida.
- Se calcula todo dos veces: con el encadenado apoyado en los muros (un muro solo empuja hacia arriba) y apoyado solo en las {len(G.COL)} columnas. Lo que baja de cada apoyo del techo se le carga a la fundación.
- Además de este cálculo, hoy se hicieron cuatro revisiones aparte: una del suelo, una de mampostería y madera, una de normativa (leyendo los PDF oficiales) y una revisión independiente de las cuentas.
- Para rehacerlo todo después de cambiar algo en `herramientas/geometria.py`: `python3 herramientas/analisis_estructural.py` (este informe), `python3 herramientas/estructura.py` (planos en el DWG), `python3 herramientas/laminas.py` (PDF) y `blender -b --python herramientas/estructura_3d.py` (3D).
""")
    return '\n'.join(L)


CSS = """
:root{--sup:#ffffff;--tx:#191919;--tx2:#666666;--lin:#dddddd;--viga:#c8c8c8;--ok:#0aac23;--justo:#fbb315;--no:#dc3c3d;--falta:#888888;
--s1:#84b9f3;--s2:#519ced;--s3:#257de0;--s4:#1b64be;--s5:#0f4a96}
@media (prefers-color-scheme:dark){:root{--sup:#191919;--tx:#efefef;--tx2:#9c9c9c;--lin:#3a3a3a;--viga:#555555;--s1:#1757ac;--s2:#2370cd;--s3:#338ced;--s4:#6aabf1;--s5:#9dc8f7}}
@media print{:root{--sup:#ffffff;--tx:#191919;--tx2:#666666;--lin:#dddddd;--viga:#c8c8c8;--s1:#84b9f3;--s2:#519ced;--s3:#257de0;--s4:#1b64be;--s5:#0f4a96}}
*{box-sizing:border-box}body{background:var(--sup);color:var(--tx);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;max-width:980px;margin:0 auto;padding:28px 22px 80px}
h1{font-size:30px;line-height:1.2;margin:0 0 6px}h2{font-size:22px;margin:44px 0 10px;padding-top:14px;border-top:1px solid var(--lin)}h3{font-size:17px;margin:26px 0 8px}
p,li{max-width:76ch}em{color:var(--tx2)}code{font-size:.9em;background:color-mix(in srgb,var(--tx) 8%,transparent);padding:1px 5px;border-radius:4px}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:14px}th,td{border-bottom:1px solid var(--lin);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--tx2);font-weight:600}td{font-variant-numeric:tabular-nums}.tabla{overflow-x:auto}
.v{display:inline-block;padding:0 8px;border-radius:10px;border:1.5px solid var(--c);background:color-mix(in srgb,var(--c) 15%,transparent);font-weight:600;white-space:nowrap}
.v.ok{--c:var(--ok)}.v.justo{--c:var(--justo)}.v.no{--c:var(--no)}.v.falta{--c:var(--falta)}
figure{margin:18px 0}figcaption{color:var(--tx2);font-size:14px;max-width:76ch;margin-top:8px}
.plano{width:100%;height:auto;display:block}.plano .viga{stroke:var(--viga);stroke-width:7;stroke-linecap:square}
.plano .pil{stroke:var(--sup);stroke-width:2}.plano .s1,.sw.s1{fill:var(--s1);background:var(--s1)}.plano .s2,.sw.s2{fill:var(--s2);background:var(--s2)}
.plano .s3,.sw.s3{fill:var(--s3);background:var(--s3)}.plano .s4,.sw.s4{fill:var(--s4);background:var(--s4)}.plano .s5,.sw.s5{fill:var(--s5);background:var(--s5)}
.plano .nuevo{fill:none;stroke:var(--tx);stroke-width:1.5;stroke-dasharray:4 3}.plano .val{fill:var(--tx);font:600 13px system-ui,sans-serif;paint-order:stroke;stroke:var(--sup);stroke-width:4px;stroke-linejoin:round}.plano .eje{fill:var(--tx2);font:12px system-ui,sans-serif}
.plano g:hover .pil{stroke:var(--tx)}.leyenda{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--tx2);margin-top:6px}
.leyenda span{display:inline-flex;align-items:center;gap:6px}.sw{width:12px;height:12px;border-radius:50%;display:inline-block}
@media print{body{font-size:11.5pt;padding:0;max-width:none}h2{break-after:avoid}tr,figure{break-inside:avoid}table{font-size:9.5pt}@page{size:A4;margin:16mm 14mm}}
"""


def a_html(md):
    import markdown
    cuerpo = markdown.markdown(md, extensions=['tables', 'sane_lists'])
    for icono, clase in (('✔', 'ok'), ('⚠', 'justo'), ('✘', 'no')):
        cuerpo = re.sub(r'<td>(%s [^<:(,]*)' % icono, lambda m: f'<td><span class="v {clase}">{m.group(1).strip()}</span> ', cuerpo)
    cuerpo = cuerpo.replace('<table>', '<div class="tabla"><table>').replace('</table>', '</table></div>')
    return ('<!DOCTYPE html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Análisis estructural de Casa Campito</title><style>{CSS}</style></head><body>{cuerpo}</body></html>')


def escribir(N):
    os.makedirs(SAL, exist_ok=True); md = texto(N); base = os.path.join(SAL, 'analisis_estructural'); hechos = []
    md_plano = re.sub(r'<figure>.*?</figure>', '*(El plano con la carga de cada pilotín está en la versión HTML y en el PDF; los valores son los del cuadro que sigue.)*', md, flags=re.S)
    open(base+'.md', 'w').write(md_plano); hechos.append(base+'.md')
    open(base+'.html', 'w').write(a_html(md)); hechos.append(base+'.html')
    cr = shutil.which('chromium') or shutil.which('google-chrome')
    if cr:
        r = subprocess.run([cr, '--headless', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={base}.pdf', 'file://'+base+'.html'], capture_output=True, timeout=120)
        if r.returncode == 0 and os.path.exists(base+'.pdf'): hechos.append(base+'.pdf')
    return hechos
