"""Arma las láminas de casa_campito.dwg en la ventana abierta de CADCraft y las exporta a PDF:
laminas/*.pdf en A3 apaisado (varios dibujos por hoja) y laminas/a4/*.pdf en A4 apaisado (un dibujo por hoja, a la mayor escala normal que entra).
Borra y vuelve a crear sus presentaciones. En el modelo solo dibuja los recuadros de cada lámina (capa 00-RECUADROS, no se imprime);
las posiciones salen de hojas.py. Sin grilla (pedido del usuario). Después de correrlo hay que MIRAR TODAS las hojas.
    python3 herramientas/laminas.py"""
import sys, json, os, subprocess, datetime
sys.path.insert(0, os.path.dirname(__file__)); from cad import llamar
from hojas import VENTANA, LAMINAS, RECUADRO
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SAL = os.path.join(RAIZ, "laminas")
def ex(c, p={}):
    r = llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "execute", "arguments": {"command": c, "params": p}}}])[1]
    t = r.get('result', {}).get('content', [{}])[0].get('text', '') if 'result' in r else json.dumps(r)
    if 'error' in r or r.get('result', {}).get('isError'): print('ERR', c, t[:200])
    try: return json.loads(t)
    except Exception: return t
# dibujos: clave -> (título, ventana del modelo x0,y0,x1,y1, milímetros de papel por metro en A3, capas a congelar)
D = {"planta": ("PLANTA", (-6.4, -4.6, 13.6, 8.3), 20, []),
     "norte": ("VISTA NORTE", (-4.2, 11.1, 23.7, 22.2), 10, []), "sur": ("VISTA SUR", (-11.1, -15.9, 16.8, -4.8), 10, []),
     "este": ("VISTA ESTE", (13.9, -0.9, 28.6, 4.2), 20, []), "oeste": ("VISTA OESTE", (-22.8, -0.9, -8.1, 4.2), 20, ["X-ARBOL", "fede"]),
     "AA": ("CORTE A-A", (15.4, -15.9, 29.6, -9.9), 20, []), "BB": ("CORTE B-B", (18.9, -22.9, 29.7, -17.8), 20, []),
     "CC": ("CORTE C-C", (-8.4, -22.9, 15.6, -17.8), 40/3, []), "sol": ("ESTUDIO DE SOL", None, 20, []),
     "e1": ("PILOTINES", (-2.0, -42.2, 14.6, -31.3), 20, []), "e2": ("VIGAS DE FUNDACION", (-2.0, -55.2, 14.6, -44.3), 20, []),
     "e3": ("COLUMNAS", (-2.0, -68.2, 14.6, -57.3), 20, []), "e4": ("ENCADENADO SUPERIOR", (-2.0, -81.2, 14.6, -70.3), 20, []),
     "sec": ("SECCIONES TIPO", (19.75, -40.35, 23.3, -38.45), 100, []), "comp": ("COMPUTO", (19.9, -44.5, 34.6, -41.7), 20, []),
     "det": ("DETALLE DEL PILOTIN AL TECHO", (36.3, -48.25, 43.6, -40.6), 100/3, []),
     "e7": ("TECHO: TIRANTES Y APOYOS", (-2.0, -94.2, 14.6, -82.3), 20, []), "notas": ("NOTAS DE OBRA", (19.8, -60.15, 33.6, -51.2), 20, []),
     "replanteo": ("REPLANTEO DE MUROS Y VANOS", None, 20, []), "vanos": ("PLANILLA DE VANOS", None, 20, []), "niveles": ("NIVELES DE LA MAMPOSTERIA", None, 20, []),
     "m_sur": ("ALZADO MURO SUR", None, 20, []), "m_norte": ("ALZADO MURO NORTE", None, 20, []), "m_ns1": ("ALZADOS MUROS OESTE Y ESTE", None, 20, []),
     "m_ns2": ("ALZADOS MUROS 7,20 Y 9,60", None, 20, []), "m_int": ("ALZADOS MUROS INTERIORES", None, 20, []), "m_notas": ("NOTAS DE MAMPOSTERIA", None, 20, [])}
D = {k: (t, VENTANA[k], e, fr) for k, (t, _, e, fr) in D.items()}        # las ventanas salen de hojas.py
A3 = LAMINAS                                          # E7 y E8 se agregaron al final para no cambiarles el número a las anteriores
A4 = [(f"{i+1:02d}", D[k][0], [k]) for i, k in enumerate(["planta", "sur", "norte", "este", "oeste", "AA", "BB", "CC", "sol", "e1", "e2", "e3", "e4", "sec", "comp", "det", "e7", "notas", "replanteo", "vanos", "niveles", "m_sur", "m_norte", "m_ns1", "m_ns2", "m_int", "m_notas"])]
ESC = [(100, "1:10"), (200/3, "1:15"), (50, "1:20"), (40, "1:25"), (100/3, "1:30"), (25, "1:40"), (20, "1:50"), (40/3, "1:75"), (10, "1:100"), (8, "1:125"), (20/3, "1:150"), (5, "1:200")]
nombre_esc = lambda k: next(n for v, n in ESC if abs(v-k) < 1e-6)
COLOR = {"C-SOL": "225,130,0", "S-PILOTINES": "200,0,0", "S-ACERO": "200,0,0", "S-COLUMNAS": "0,90,200", "S-ENCADENADO": "0,130,60", "S-DINTELES": "180,0,150",
         "S-IPN": "0,140,160", "S-MADERA": "160,95,20", "S-MUROS": "150,150,150", "S-REFERENCIA": "165,165,165", "S-VIGAS-FUND": "200,90,0", "X-PERGOLA": "140,140,140", "V-ARBOL": "95,130,95",
         "X-ARBOL": "95,130,95", "R-MUROS": "120,120,120", "R-TABIQUES": "190,190,190", "R-COLUMNAS": "0,90,200", "R-VANOS": "200,0,0", "M-LADRILLO": "205,150,120", "M-COMUN": "170,90,60", "M-HORMIGON": "0,90,200", "M-RELLENO": "230,190,160", "M-VANOS": "200,0,0", "M-MADERA": "140,80,30", "E-TIRANTES": "150,150,150", "E-CANES": "150,150,150", "V-TERRENO": "90,90,90", "C-TERRENO": "90,90,90"}
dib = json.loads(llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "inspect_drawing", "arguments": {}}}])[1]['result']['content'][0]['text'])
capas = [l['name'] for l in dib['layers']]
col = {c: COLOR.get(c, "125,125,125" if c.startswith("M-") else "0,0,0") for c in capas}
GRILLAS = [c for c in capas if c.startswith("00-GRILLA")]+["00-RECUADROS"]
for _k in ("e1", "e2", "e3", "e4", "sec", "comp", "det", "e7", "notas"): D[_k][3].append("fede")      # las marcas del usuario sobre los planos de estructura no se imprimen
for n_, c_ in (("L-VENTANAS", "9"), ("L-ROTULO", "7"), ("00-RECUADROS", "8")):
    if n_ not in capas: ex("layer.new", {"name": n_, "color": c_})
# recuadros del modelo: uno por lámina, con su nombre arriba
viejos = json.loads(llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "query_entities", "arguments": {"layer": "00-RECUADROS", "limit": 500}}}])[1]['result']['content'][0]['text'])['entities']
if viejos: ex("erase", {"handles": [e['handle'] for e in viejos]})
ex("layout.set", {"name": "Model"}); ex("layer.current", {"name": "00-RECUADROS"})
for n_, t_, _ in LAMINAS:
    x0, y0, x1, y1 = RECUADRO[n_]; ex("rectang", {"p1": [x0, y0], "p2": [x1, y1]}); ex("text", {"at": [x0, y1+0.15], "text": f"{n_} - {t_}", "height": 0.40})
hoy = datetime.date.today().isoformat(); SEP = 8
def hoja(nombre, titulo, claves, papel, X0, X1, Y0, Y1, carpeta, auto):
    ex("layout.new", {"name": nombre, "viewport": False})
    ex("pagesetup", {"layout": nombre, "device": "CADCraft PDF", "paper": papel, "landscape": True, "paperUnits": "mm", "plotStyleTable": "None"})
    ex("layout.set", {"name": nombre}); vs = []
    for c in claves:
        _, w, k, fr = D[c]
        if auto: k = next(v for v, _ in ESC if (w[2]-w[0])*v <= X1-X0+0.5 and (w[3]-w[1])*v <= Y1-Y0+0.5)
        vs.append((w, k, fr))
    alto = sum((w[3]-w[1])*k for w, k, _ in vs)+SEP*(len(vs)-1); ancho = max((w[2]-w[0])*k for w, k, _ in vs)
    if alto > Y1-Y0+0.5 or ancho > X1-X0+0.5: print(f"OJO {nombre}: no entra ({ancho:.0f} x {alto:.0f} mm)")
    y = (Y0+Y1)/2+alto/2
    for w, k, fr in vs:
        a, h = (w[2]-w[0])*k, (w[3]-w[1])*k; x = (X0+X1)/2-a/2
        ex("layer.current", {"name": "L-VENTANAS"})
        v = ex("mview", {"p1": [x, y-h], "p2": [x+a, y], "layout": nombre})["viewports"][0]
        ex("viewport.set", {"handle": v, "scale": k, "center": [(w[0]+w[2])/2, (w[1]+w[3])/2], "locked": True, "colors": col, "freeze": GRILLAS+fr})
        y -= h+SEP
    A = X1-X0; f = A/400; ex("layer.current", {"name": "L-ROTULO"}); ex("rectang", {"p1": [X0, 10], "p2": [X1, 10+11*f]})
    for xs in (140, 170, 320): ex("line", {"points": [[X0+xs*f, 10], [X0+xs*f, 10+11*f]]})
    esc = " y ".join(dict.fromkeys(nombre_esc(k) for _, k, _ in vs))
    for xt, t, hh in ((4, "CASA CAMPITO - Arana, La Plata", 3.5), (144, nombre.split("-")[-1], 5), (174, titulo, 3.5), (324, f"esc. {esc}  {hoy}", 2.5)): ex("text", {"at": [X0+xt*f, 10+3.5*f], "text": t, "height": hh*f})
    ruta = os.path.join(carpeta, f"{nombre}.pdf"); r = ex("exportpdf", {"path": ruta, "layout": nombre}); print(nombre, titulo, esc, r.get("bytes") if isinstance(r, dict) else r); return ruta
hay = [l['name'] for l in ex("layout.list")]
for n in hay:
    if n == "PRUEBA" or n in [l[0] for l in A3] or n.startswith("a4-"): ex("layout.delete", {"name": n})
for carpeta in (SAL, os.path.join(SAL, "a4")):
    os.makedirs(carpeta, exist_ok=True)
    for a in os.listdir(carpeta):
        if a.endswith(".pdf"): os.remove(os.path.join(carpeta, a))
p3 = [hoja(n, t, c, "A3", 10, 410, 24, 287, SAL, False) for n, t, c in A3]
p4 = [hoja("a4-"+n, t, c, "A4", 10, 287, 21, 200, os.path.join(SAL, "a4"), True) for n, t, c in A4]
ex("layout.set", {"name": "Model"}); ex("layer.current", {"name": "A-MUROS"})
llamar([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "save", "arguments": {}}}])
subprocess.run(["pdfunite"]+p3+[os.path.join(SAL, "casa_campito_laminas_A3.pdf")], check=False)
subprocess.run(["pdfunite"]+p4+[os.path.join(SAL, "a4", "casa_campito_laminas_A4.pdf")], check=False)
