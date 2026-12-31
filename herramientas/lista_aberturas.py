"""Hoja de aberturas para llevar al remate: plano chico con cada abertura numerada y, para cada una,
qué buscar, la medida ideal y el rango de medidas que nos sirve. Sale de geometria.py.
    python3 herramientas/lista_aberturas.py      → aberturas_remate.html (A4, se imprime en blanco y negro)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import geometria as G

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
c = lambda v: (f"{v:.3f}" if round(v*1000) % 10 else f"{v:.2f}").replace(".", ",")

# Lo que sirve de cada una (criterio mío, 2026-12-30). Alto: la cabeza de todos los vanos está a 2,285 del piso (encadenado),
# así que nada puede pasar de esa altura; lo que sea más bajo o más angosto se completa con ladrillo.
# (código: qué buscar, ancho ideal, alto ideal, ancho min-max, alto min-max, nota)
QUE = {
    "V1": ("Ventana 2 hojas (corrediza o de abrir)", 1.80, 1.285, (1.20, 2.20), (0.90, 1.285), "Arriba de la mesada: el antepecho no puede bajar de 1,00 (mesada a 0,90)."),
    "V2": ("Ventana 2 hojas (corrediza o de abrir)", 1.80, 1.285, (1.20, 2.20), (0.90, 1.285), "Igual que V1; mejor si son iguales entre sí."),
    "P1": ("COMPRADA: puerta 2 hojas", 1.20, 2.20, None, None, "Los dos paños fijos de 0,525 a los costados se fabrican o se buscan (vidrio repartido)."),
    "F1": ("Paño fijo vidriado o mampara", 1.80, 2.20, (1.40, 2.10), (1.90, 2.285), "Se ve apenas entrás: mejor si es de vidrio repartido, como la mampara."),
    "P2": ("COMPRADA: mampara 3 hojas (a recuperar)", 1.58, 2.10, None, None, "Vidrio repartido. Alineada arriba con las demás: abajo queda un escalón de 18,5 cm."),
    "P3": ("Puerta balcón 2 hojas", 1.20, 2.20, (1.00, 1.50), (2.00, 2.285), "P3 y P4 conviene que sean iguales."),
    "P4": ("Puerta balcón 2 hojas", 1.20, 2.20, (1.00, 1.50), (2.00, 2.285), "Igual que P3."),
    "F2": ("Paño fijo (o ventana) apaisado", 2.40, 1.385, (1.80, 3.20), (1.00, 1.40), "Mira al fondo desde el comedor. Pueden ser 2 ventanas juntas."),
    "P5": ("Puerta balcón 2 hojas", 1.20, 2.20, (1.00, 1.60), (2.00, 2.285), "Sale al deck oeste."),
    "V3": ("COMPRADA: raja 1 hoja", 0.45, 1.00, None, None, "Abre como puerta."),
    "V4": ("COMPRADA: raja 1 hoja", 0.45, 1.00, None, None, "Igual que V3."),
    "V5": ("COMPRADA: ventana 3 hojas", 1.85, 1.35, None, None, ""),
    "PI1": ("Puerta placa interior (nueva)", 0.70, 2.00, (0.60, 0.70), (2.00, 2.10), "Medida estándar de corralón; marco para muro de 15."),
    "PI2": ("Puerta placa interior (nueva)", 0.70, 2.00, (0.60, 0.70), (2.00, 2.10), "Igual que PI1."),
}
LUGAR = {"V1": "Cocina, al frente", "V2": "Cocina, al frente", "P1": "Entrada", "F1": "Hall, al patio", "P2": "Living, al patio",
         "P3": "Living, al deck norte", "P4": "Living, al deck norte", "F2": "Comedor, al fondo", "P5": "Living, al deck oeste",
         "V3": "Baño, costado este", "V4": "Baño, costado este",
         "V5": "Dormitorio, al fondo", "PI1": "Pasillo → baño (interior)", "PI2": "Pasillo → dormitorio (interior)"}

ab = [a for a in G.ABERTURAS if a[0] != "--"]
# ── plano chico (SVG): norte arriba ──
S, M = 52, 30                                  # px por metro, margen
W, H = 12.6*S+2*M, 5.85*S+2*M
X = lambda x: M+x*S
Y = lambda y: M+(5.775-y)*S
svg = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica,Arial" font-size="12">']
for x, tr in G.MUROS_Y.items():
    for y0, y1 in tr: svg.append(f'<line x1="{X(x)}" y1="{Y(y0)}" x2="{X(x)}" y2="{Y(y1)}" stroke="#000" stroke-width="{0.15*S:.0f}"/>')
for y, tr in G.MUROS_X.items():
    for x0, x1 in tr: svg.append(f'<line x1="{X(x0)}" y1="{Y(y)}" x2="{X(x1)}" y2="{Y(y)}" stroke="#000" stroke-width="{0.15*S:.0f}"/>')
for k, e, cc, a, b, ant, *_ in ab:
    comprada = QUE[k][0].startswith("COMPRADA")
    if e == "y": x1, y1, x2, y2 = X(a), Y(cc), X(b), Y(cc)
    else: x1, y1, x2, y2 = X(cc), Y(a), X(cc), Y(b)
    svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#fff" stroke-width="{0.15*S-2:.0f}"/>')
    svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#000" stroke-width="2" {"" if comprada else "stroke-dasharray=\"5 3\""}/>')
    mx, my = (x1+x2)/2, (y1+y2)/2
    # etiqueta hacia adentro de la casa, salvo los muros de afuera que van afuera
    if e == "y": dx, dy = 0, (-17 if cc > 5 else 22) if cc in (0, 5.7) else 22
    else: dx, dy = (-24 if cc < 1 else 24) if cc in (0, 12.6) else 24, 4
    if k in ("F1", "PI2"): dy = -17
    svg.append(f'<circle cx="{mx+dx}" cy="{my+dy-4}" r="12" fill="{"#000" if comprada else "#fff"}" stroke="#000"/>'
               f'<text x="{mx+dx}" y="{my+dy}" text-anchor="middle" font-weight="bold" fill="{"#fff" if comprada else "#000"}">{k}</text>')
for t, x, y in (("COCINA", 3.6, 0.9), ("LIVING - COMEDOR", 3.6, 3.3), ("HALL", 8.4, 2.4), ("PATIO", 8.4, 4.4), ("ENTRADA", 8.4, 0.75),
                ("BAÑO", 11.6, 0.95), ("DORMITORIO", 11.1, 4.2), ("pasillo", 10.05, 2.4)):
    svg.append(f'<text x="{X(x)}" y="{Y(y)}" text-anchor="middle" fill="#666" font-size="11">{t}</text>')
svg.append(f'<text x="{W-M}" y="{H-4}" text-anchor="end" font-size="11">↑ NORTE (fondo) · abajo: FRENTE</text></svg>')

filas = []
for k, e, cc, a, b, ant, *_ in ab:
    q, an, al, ra, rl, nota = QUE[k]
    comprada = q.startswith("COMPRADA")
    rango = "—" if comprada else f"ancho {c(ra[0])} a {c(ra[1])}<br>alto {c(rl[0])} a {c(rl[1])}"
    piso = "desde el piso" if ant == 0 else f"a {c(ant)} del piso"
    filas.append(f'<tr class="{"comprada" if comprada else ""}"><td class="k">{k}</td><td>{LUGAR[k]}</td><td>{q}</td>'
                 f'<td class="n">{c(an)} × {c(al)}</td><td class="n">{rango}</td><td>{piso}</td><td class="nota">{nota}</td></tr>')

html = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Casa Campito: aberturas para el remate</title>
<style>
@page {{ size: A4 portrait; margin: 8mm; }}
body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10.5pt; color: #000; max-width: 190mm; font-size: 10pt; margin: auto; }}
h1 {{ font-size: 15pt; margin: 0 0 2mm; }} h2 {{ font-size: 11.5pt; margin: 3mm 0 1mm; }}
p {{ margin: 1mm 0; }} svg {{ width: 66%; height: auto; display: block; margin: auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.5pt; }}
th, td {{ border: 0.6pt solid #000; padding: 0.8mm 1.2mm; vertical-align: top; text-align: left; }}
th {{ background: #ddd; }} td.k {{ font-weight: bold; text-align: center; }} td.n {{ white-space: nowrap; }}
tr.comprada td {{ background: #eee; }} td.nota {{ font-size: 7.5pt; }}
.caja {{ border: 1pt solid #000; padding: 2mm 3mm; margin-top: 2mm; font-size: 9pt; }}
.leyenda {{ font-size: 8.5pt; }}
</style></head><body>
<h1>Casa Campito: puertas y ventanas para buscar en el remate</h1>
<p class="leyenda">Medidas en metros, siempre <b>ancho × alto</b>, del marco por fuera. Círculo negro y línea llena: ya comprada. Círculo blanco y línea punteada: falta.</p>
{''.join(svg)}

<p>• <b>Ninguna abertura puede medir más de 2,285 de alto</b> contando desde el piso: ahí está el encadenado. Lo que sea más bajo se completa con ladrillo arriba o abajo.</p>
<p>• <b>Más angosta sirve</b> (se cierra con ladrillo a un costado), dentro del rango. <b>Más ancha no</b>, por las columnas.</p>
<p>• Muro de 15 cm: el marco tiene que ser para muro de 15 o se adapta con un contramarco.</p>
<h2>Lista</h2>
<table><tr><th></th><th>Dónde</th><th>Qué buscar</th><th>Ideal</th><th>Sirve si mide</th><th>Arranca</th><th>Nota</th></tr>
{''.join(filas)}</table>
<p class="caja"><b>Cambios del 30 y 31/12:</b> la mampara va en P2 (living al patio). El dormitorio no tiene más salidas al patio (sin P6 ni P7): ese muro queda ciego, con un mueble y la tele. Las rajas V3 y V4 siguen en el baño. Las puertas interiores se llaman PI1 y PI2. <b>En el remate falta conseguir:</b> V1, V2, F1, P3, P4, F2 y P5 (las puertas placa PI1 y PI2 se compran nuevas).</p>
</body></html>"""
sal = os.path.join(RAIZ, "aberturas_remate.html")
open(sal, "w").write(html)
print(sal)
