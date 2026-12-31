"""Maqueta rápida para estudiar el alero: muros con los huecos pelados, encadenado, tirantes, canes y techo.
    blender -b --python herramientas/estudio_alero.py -- [carpeta_de_salida]
Medidas a eje de muro, como en la planta nueva de planta_barra.dwg. Guarda estudio_alero.blend."""
import bpy, sys, math, os
from mathutils import Vector
SAL = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv and len(sys.argv) > sys.argv.index('--')+1 else 'renders/estudio'
bpy.ops.wm.read_factory_settings(use_empty=True)
P = 0.056; ANG = math.atan(P); T = 5.775; E = 0.075
zb = lambda y: 2.80 + P*(y+E)                      # cara de abajo de los tirantes

def mat(n, col, rug=0.6, metal=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; m.diffuse_color = (*col, 1)   # el visor web usa este color cuando el nodo tiene textura
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal; return m
REV = mat('Revoque', (0.88, 0.87, 0.84), 0.9); HOR = mat('Hormigon', (0.52, 0.52, 0.50), 0.8); MAD = mat('Madera', (0.36, 0.20, 0.09), 0.55)
MAC = mat('Machimbre', (0.62, 0.42, 0.22), 0.5); CHA = mat('Chapa', (0.55, 0.57, 0.58), 0.35, 0.9); PAS = mat('Pasto', (0.16, 0.26, 0.09), 0.95); ACE = mat('Acero', (0.18, 0.18, 0.19), 0.5, 0.8)

def _revoque(m):                                    # revoque fino: grano que se ve de cerca, para que no se lea como ladrillo a la vista
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = 900.0; no.inputs['Detail'].default_value = 4; nt.links.new(tc.outputs['Object'], no.inputs['Vector'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.12; bu.inputs['Distance'].default_value = 0.002
    nt.links.new(no.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
_revoque(REV)
def caja(n, x0, y0, z0, x1, y1, z1, m, rx=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    o = bpy.context.object; o.name = n; o.scale = (abs(x1-x0), abs(y1-y0), abs(z1-z0)); o.rotation_euler.x = rx; o.data.materials.append(m); return o
def inclinada(n, x0, x1, y0, y1, dz0, alto, m):     # pieza que sigue la pendiente: dz0 = cuánto por encima de la cara de abajo de los tirantes
    yc = (y0+y1)/2; L = (y1-y0)/math.cos(ANG)
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, yc, zb(yc)+dz0+alto/2))
    o = bpy.context.object; o.name = n; o.scale = (x1-x0, L, alto); o.rotation_euler.x = ANG; o.data.materials.append(m); return o
def cierre_y(n, x, y0, y1):                          # cuña sobre un muro que corre hacia el fondo, hasta los tirantes
    v = [(x-E, y0, 2.80), (x+E, y0, 2.80), (x+E, y1, 2.80), (x-E, y1, 2.80), (x-E, y0, zb(y0)+0.15), (x+E, y0, zb(y0)+0.15), (x+E, y1, zb(y1)+0.15), (x-E, y1, zb(y1)+0.15)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me = bpy.data.meshes.new(n); me.from_pydata(v, [], f); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o); me.materials.append(REV)
def muro_y(n, x, y0, y1, huecos=()):                 # muro hacia el fondo con huecos [(ya, yb, zalto)]
    cur = y0
    for ya, yb, zh in sorted(huecos):
        caja(n, x-E, cur, 0.20, x+E, ya, 2.60, REV); caja(n+' dintel', x-E, ya, zh, x+E, yb, 2.60, REV); cur = yb
    caja(n, x-E, cur, 0.20, x+E, y1, 2.60, REV); caja(n+' encadenado', x-E, y0, 2.60, x+E, y1, 2.80, REV); cierre_y(n+' cierre', x, y0, y1)
def muro_x(n, y, x0, x1, huecos=(), ante=0.20, sube=0.15):      # muro paralelo al frente con huecos [(xa, xb, zalto)]
    cur = x0
    for xa, xb, zh in sorted(huecos):
        caja(n, cur, y-E, 0.20, xa, y+E, 2.60, REV); caja(n+' dintel', xa, y-E, zh, xb, y+E, 2.60, REV)
        if ante > 0.20: caja(n+' antepecho', xa, y-E, 0.20, xb, y+E, ante, REV)
        cur = xb
    caja(n, cur, y-E, 0.20, x1, y+E, 2.60, REV); caja(n+' encadenado', x0, y-E, 2.60, x1, y+E, zb(y-E)+sube, REV)

# terreno y platea
caja('Terreno', -900, -900, -0.43, 900, 900, -0.33, PAS)
for n, a, b, c, d in (('Platea estar', -E, -E, 7.275, T), ('Platea dormitorio', 9.525, -E, 12.675, T), ('Platea pasillo', 7.275, 1.725, 9.525, 3.075)):
    caja(n, a, b, -0.33, c, d, 0.20, HOR)
# muros (solo huecos, sin carpinterías)
sys.path.insert(0, os.path.join(os.getcwd(), 'herramientas')); from geometria import ABERTURAS as _AB
VA = {k: (a, b) for k, _, _, a, b, *_ in _AB}            # vanos por código, de geometria.py
rajas = [(*VA['V1'], 2.485), (*VA['V2'], 2.485)]                         # cocina: dos ventanas horizontales, antepecho a 1,00 del piso (2026-12-13)
muro_x('Frente estar', 0, E, 7.125, rajas, ante=1.20)
muro_x('Frente dormitorio', 0, 9.675, 12.525)
muro_x('Fondo estar', 5.70, E, 7.125, [(*VA['P3'], 2.485), (*VA['P4'], 2.485), (*VA['F2'], 2.485)]); muro_x('Fondo dormitorio', 5.70, 9.675, 12.525, [(10.175, 12.025, 2.485)], ante=1.135)
muro_x('Entrada', 1.80, 7.275, 9.525, [(7.276, 9.524, 2.485)]); muro_x('Pasillo-patio', 3.00, 7.275, 9.525, [(*VA['F1'], 2.485)])   # F1 entre mochetas (2026-12-28)
muro_x('Heladera', 1.80, 6.225, 7.125); muro_y('Cubiculo', 6.30, 0.825, 1.725)      # cubículo de heladera y calefón (2026-12-13)
muro_x('Tabique bano', 2.40, 10.575, 12.525)
muro_y('Oeste', 0, -E, T, [(*VA['P5'], 2.485)]); muro_y('Este', 12.60, -E, T, [(*VA['V3'], 2.485), (*VA['V4'], 2.485)])
[caja('Antepecho bano', 12.6-E, VA[k][0], 0.20, 12.6+E, VA[k][1], 1.485, REV) for k in ('V3', 'V4')]   # rajas del baño: antepecho a 1,285 del piso
caja('Antepecho comedor', 4.2, 5.70-E, 0.20, 6.6, 5.70+E, 1.10, REV)
muro_y('Estar-entrada frente', 7.20, -E, 1.875); muro_y('Estar-patio', 7.20, 2.925, T, [(*VA['P2'], 2.485)]); caja('Escalon mampara', 7.2-E, VA['P2'][0], 0.20, 7.2+E, VA['P2'][1], 0.385, REV)   # mampara alineada arriba: 18,5 cm de escalón abajo (2026-12-31)
muro_y('Dormitorio-entrada frente', 9.60, -E, 1.875); muro_y('Dormitorio-patio', 9.60, 2.925, T)   # ciego: mueble con la tele del lado del dormitorio (2026-12-31)
muro_y('Tabique hall', 10.50, 1.725, 3.075)
for x in (7.20, 9.60): caja('Dintel pasillo', x-E, 1.875, 2.485, x+E, 2.925, 2.80, REV); cierre_y('Cierre pasillo', x, 1.875, 2.925)
# carpinterías de vidrio repartido: vidrio opaco al medio del muro + marco y parteluces
VID = mat('Vidrio', (0.05, 0.07, 0.08), 0.05); CAR = mat('Carpinteria', (0.20, 0.08, 0.04), 0.45)     # madera oscura, como las compradas (fotos de avances, 2026-12-22)
_b = VID.node_tree.nodes['Principled BSDF']                                       # vidrio de verdad: deja entrar la luz a los interiores
for k in ('Transmission Weight', 'Transmission'):
    if k in _b.inputs: _b.inputs[k].default_value = 1.0; break
_b.inputs['Roughness'].default_value = 0.0; _b.inputs['Base Color'].default_value = (0.92, 0.96, 0.96, 1)
def carp(eje, c, a, b, z0, z1, hojas=1, cols=1, filas=1, arco=0.0, marco=0.06, ch=0.055, mt=0.025, zocalo=0.0):
    """Carpintería como las compradas (fotos de avances): marco perimetral, cada hoja con su bastidor y los vidrios repartidos en cols x filas.
    eje 'x': muro paralelo al frente en y = c, de a a b; eje 'y': muro hacia el fondo en x = c. arco: flecha del arco rebajado arriba de cada hoja (ventanitas del baño).
    zocalo: alto del travesaño de abajo de las hojas (puertas)."""
    def pieza(n, u0, u1, w0, w1, e, m):
        if eje == 'x': caja(n, u0, c-e, w0, u1, c+e, w1, m)
        else: caja(n, c-e, u0, w0, c+e, u1, w1, m)
    pieza('Vidrio', a, b, z0, z1, 0.004, VID)
    pieza('Marco', a, a+marco, z0, z1, 0.035, CAR); pieza('Marco', b-marco, b, z0, z1, 0.035, CAR); pieza('Marco', a, b, z1-marco, z1, 0.035, CAR)
    if z0 > 0.25: pieza('Marco', a, b, z0, z0+marco, 0.035, CAR)                     # ventanas: marco abajo; puertas: umbral al piso
    A, B, W0, W1 = a+marco, b-marco, z0+(marco if z0 > 0.25 else 0.0), z1-marco
    w = (B-A)/hojas
    for h in range(hojas):
        u0, u1 = A+w*h, A+w*(h+1)
        pieza('Hoja', u0, u0+ch, W0, W1, 0.025, CAR); pieza('Hoja', u1-ch, u1, W0, W1, 0.025, CAR)
        pieza('Hoja', u0, u1, W1-ch, W1, 0.025, CAR); pieza('Hoja', u0, u1, W0, W0+max(ch, zocalo), 0.025, CAR)
        g0, g1, v0, v1 = u0+ch, u1-ch, W0+max(ch, zocalo), W1-ch                   # vidrio de la hoja
        for i in range(1, cols): um = g0+(g1-g0)*i/cols; pieza('Parteluz', um-mt/2, um+mt/2, v0, v1, 0.018, CAR)
        for k in range(1, filas): wk = v0+(v1-v0)*k/filas; pieza('Travesaño', g0, g1, wk-mt/2, wk+mt/2, 0.018, CAR)
        if arco > 0:                                                               # arco rebajado: la madera baja hacia los costados
            n = 40; hw = (g1-g0)/2; R = (hw*hw+arco*arco)/(2*arco)                   # arco de círculo por las dos esquinas y el centro
            for j in range(n):
                ua, ub = g0+(g1-g0)*j/n, g0+(g1-g0)*(j+1)/n; x = (ua+ub)/2-(g0+hw)
                pieza('Arco', ua, ub, v1-(arco-(math.sqrt(R*R-x*x)-(R-arco))), v1, 0.02, CAR)
        if hojas > 1 or z0 < 0.25: pieza('Manija', (u1-0.03) if h % 2 == 0 else (u0+0.015), (u1-0.015) if h % 2 == 0 else (u0+0.03), (W0+W1)/2-0.08, (W0+W1)/2+0.08, 0.05, ACE)
D = 0.20; H = 2.485      # piso y dintel en la maqueta
for k in ('V1', 'V2'): carp('x', 0, *VA[k], 1.20, H, hojas=2)                                          # cocina: 2 hojas sin reparto
carp('x', 1.80, 7.275, 7.80, D, H, 1, 1, 3); carp('x', 1.80, 9.00, 9.525, D, H, 1, 1, 3)               # P1: paños fijos a los lados
carp('x', 1.80, 7.80, 9.00, D, H, hojas=2, cols=2, filas=3, zocalo=0.18)                               # P1: la puerta de 2 hojas comprada, como la ventana del dormitorio
carp('x', 3.00, *VA['F1'], D, H, 1, 4, 3)                                                              # F1: paño fijo entre mochetas, frente a la entrada
for k in ('P3', 'P4'): carp('x', 5.70, *VA[k], D, H, hojas=2, cols=2, filas=3, zocalo=0.18)
carp('x', 5.70, *VA['F2'], 1.10, H, 1, 4, 1)                                                           # comedor al norte: paño fijo sin reparto
carp('y', 0, *VA['P5'], D, H, hojas=2, cols=2, filas=3, zocalo=0.18); carp('y', 7.20, *VA['P2'], 0.385, H, hojas=3, cols=2, filas=4, zocalo=0.18)   # mampara de vidrio repartido a recuperar
for k in ('V3', 'V4'): carp('y', 12.60, *VA[k], 1.485, H, 1, 2, 3, arco=0.05)                           # baño: las rajas compradas, 2 x 3 vidrios y arco arriba
carp('x', 5.70, *VA["V5"], 1.135, H, hojas=3, cols=2, filas=2)                                          # dormitorio: la de 3 hojas comprada, 2 x 2 vidrios por hoja
# estructura del techo
Y0, Y1 = -0.869, 6.925          # alero del fondo de 1,20 desde el muro (estudio de sol)
XS = [0.6*k for k in range(-1, 23)]
for x in XS:
    if min(abs(x-m) for m in (0, 7.2, 9.6, 12.6)) < 1e-6:   # donde hay pared no hay tirante: solo las colas en los aleros, de la pared al testero
        inclinada('Cola alero frente', x-0.025, x+0.025, Y0, -0.025, 0, 0.15, MAD); inclinada('Cola alero fondo', x-0.025, x+0.025, 5.725, Y1, 0, 0.15, MAD)
    else: inclinada('Tirante', x-0.025, x+0.025, Y0, Y1, 0, 0.15, MAD)
for xa, xb in ((-0.575, 0.065), (12.535, 13.175)):   # los canes no entran a la casa
    for y in (0, 1.2, 2.4, 3.6, 4.8, 5.7): inclinada('Can', xa, xb, y-0.025, y+0.025, 0, 0.15, MAD)
inclinada('Testero frente', -0.625, 13.225, Y0-0.05, Y0, 0, 0.15, MAD); inclinada('Testero fondo', -0.625, 13.225, Y1, Y1+0.05, 0, 0.15, MAD)
for x in XS[1:-1]:                                  # tacos de cierre entre tirantes sobre los muros del frente y del fondo
    if 7.2 <= x < 9.6: continue
    for y in (): inclinada('Taco', x+0.025, min(x+0.575, 13.175), y-0.02, y+0.02, 0, 0.15, MAD)
if os.environ.get('CIELO') == 'fenolico':            # placas de 1,20 x 2,40 cortadas al módulo: las juntas largas caen cada 1,20 (sobre los canes) y las cortas sobre un tirante
    FEN = mat('Fenolico', (0.74, 0.60, 0.40), 0.45); JUN = mat('Junta', (0.10, 0.07, 0.04), 0.9)
    inclinada('Fenolico', -0.70, 13.30, Y0-0.07, Y1+0.07, 0.15, 0.018, FEN)
    for k in range(-1, 7):
        if Y0 < 1.2*k < Y1: inclinada('Junta', -0.70, 13.30, 1.2*k-0.002, 1.2*k+0.002, 0.1485, 0.002, JUN)
else: inclinada('Machimbre', -0.70, 13.30, Y0-0.07, Y1+0.07, 0.15, 0.012, MAC)
for i in range(11): inclinada('Clavadera', -0.70, 13.30, Y0+0.03+(Y1-Y0-0.105)/10*i, Y0+0.075+(Y1-Y0-0.105)/10*i, 0.187, 0.07, MAD)   # 2x3" de canto: cargan el vuelo lateral
inclinada('Chapa', -0.74, 13.34, Y0-0.12, Y1+0.10, 0.257, 0.02, CHA)
inclinada('Cenefa frente', -0.74, 13.34, Y0-0.095, Y0-0.07, 0.15, 0.11, CHA); inclinada('Cenefa fondo', -0.74, 13.34, Y1+0.07, Y1+0.095, 0.15, 0.11, CHA)
for x in (-0.725, 13.30): inclinada('Cenefa lateral', x, x+0.025, Y0-0.095, Y1+0.095, 0.15, 0.11, CHA)
_zi = zb(1.80); _zi0 = _zi-0.22                                                   # IPN 220 de verdad: alas de 98 x 12,2 y alma de 8,1 mm (2026-12-31)
caja('IPN 220 ala inferior', -E, 1.80-0.049, _zi0, 7.275, 1.80+0.049, _zi0+0.0122, ACE); caja('IPN 220 ala superior', -E, 1.80-0.049, _zi-0.0122, 7.275, 1.80+0.049, _zi, ACE)
caja('IPN 220 alma', -E, 1.80-0.00405, _zi0+0.0122, 7.275, 1.80+0.00405, _zi-0.0122, ACE)

# ══ como la maqueta anterior (casa_3d_render.blend, 2026-12-03): piso, muebles, decks y pérgola, con las medidas de la planta nueva (2026-12-28) ══
# z de la maqueta = nivel real - 0,30 (piso terminado +0,50 -> 0,20). Muebles según planta_interior.py, decks según planta_decks.py.
Z0 = 0.20
def madera(n, rgb, escala=(14, 14, 0.9), rug=0.5):         # vetas con ruido estirado
    m = mat(n, rgb, rug); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = escala; L(tc.outputs['Object'], mp.inputs['Vector'])
    no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 3.0; no.inputs['Detail'].default_value = 8; L(mp.outputs[0], no.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*[c*0.65 for c in rgb], 1); cr.color_ramp.elements[1].color = (*[min(1, c*1.15) for c in rgb], 1)
    L(no.outputs[0], cr.inputs[0]); L(cr.outputs[0], b.inputs['Base Color']); return m
PISO = madera('Piso madera', (0.55, 0.36, 0.20), (12, 0.8, 12)); DEC = madera('Deck madera', (0.42, 0.30, 0.20), (0.8, 12, 12), 0.7)
MUE = madera('Mueble madera', (0.50, 0.33, 0.18)); TAPA = mat('Tapa', (0.80, 0.78, 0.74), 0.35); CUE = mat('Cuero chester', (0.30, 0.13, 0.06), 0.45)
LOZ = mat('Loza blanca', (0.92, 0.92, 0.90), 0.15); INOX = mat('Acero inoxidable', (0.75, 0.75, 0.76), 0.25, 1.0); NEG = mat('Hierro negro', (0.03, 0.03, 0.03), 0.6, 0.6)
TEL = mat('Ropa de cama', (0.85, 0.83, 0.78), 0.9); MAN = mat('Manta', (0.45, 0.50, 0.38), 0.95); HEL = mat('Heladera', (0.82, 0.83, 0.83), 0.3, 0.3)
CER = mat('Ceramica ducha', (0.55, 0.57, 0.56), 0.3); ESP = mat('Espejo', (0.9, 0.9, 0.9), 0.02, 1.0); ALF = mat('Alfombra', (0.62, 0.52, 0.40), 1.0)
def cil(n, x, y, z0, z1, r, m, v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=z1-z0, location=(x, y, (z0+z1)/2)); o = bpy.context.object; o.name = n; o.data.materials.append(m); return o
def mesa4(n, x0, y0, x1, y1, alto, m, tapa=0.04, pata=0.05, mt=None):
    caja(n+' tapa', x0, y0, Z0+alto-tapa, x1, y1, Z0+alto, mt or m)
    for px, py in ((x0, y0), (x1-pata, y0), (x0, y1-pata), (x1-pata, y1-pata)): caja(n+' pata', px, py, Z0, px+pata, py+pata, Z0+alto-tapa, m)
# piso interior (sobre la platea)
for n, a, b, c, d in (('Piso estar', E, E, 7.125, 5.625), ('Piso dormitorio', 9.675, E, 12.525, 5.625), ('Piso pasillo', 7.275, 1.725, 9.525, 3.075)):
    caja(n, a, b, Z0-0.012, c, d, Z0+0.002, PISO)
# cocina: isla de 4,20 x 0,90 (barra al oeste, anafe, bacha), banquetas, heladera y calefón en el cubículo
# barra (x 1,20 a 2,40): solo la tapa y un costado, vacía abajo para las piernas de los que se sientan en las banquetas (pedido del 2026-12-29)
caja('Escalon patio', 7.275, VA['P2'][0]-0.10, -0.30+0.33, 7.575, VA['P2'][1]+0.10, -0.30+0.51, DEC)   # peldaño de deck a +0,51 frente a la mampara (umbral a +0,685, patio a +0,33)
caja('Isla mueble', 2.40, 0.875, Z0+0.10, 5.35, 1.675, Z0+0.86, MUE); caja('Isla zocalo', 2.45, 0.92, Z0, 5.30, 1.63, Z0+0.10, NEG)
caja('Isla tapa', 1.2, 0.825, Z0+0.86, 5.4, 1.725, Z0+0.90, TAPA); caja('Barra costado', 1.20, 0.875, Z0, 1.24, 1.675, Z0+0.86, TAPA)
caja('Barra fondo', 2.36, 0.90, Z0+0.10, 2.40, 1.65, Z0+0.86, MUE)
# cocina de 60 con horno y 4 hornallas: se cocina del lado de la ventana (usuario, 2026-12-31), así que el horno y las perillas miran al sur
caja('Cocina', 3.61, 0.875, Z0, 4.19, 1.70, Z0+0.86, INOX); caja('Cocina hornallas', 3.61, 1.02, Z0+0.90, 4.19, 1.53, Z0+0.905, NEG)
caja('Cocina horno puerta', 3.65, 0.855, Z0+0.14, 4.15, 0.875, Z0+0.70, NEG); caja('Cocina horno manija', 3.68, 0.835, Z0+0.64, 4.12, 0.855, Z0+0.655, INOX)
for hx, hy, hr in ((3.77, 1.15, 0.09), (4.03, 1.15, 0.07), (3.77, 1.40, 0.07), (4.03, 1.40, 0.09)): cil('Cocina quemador', hx, hy, Z0+0.905, Z0+0.92, hr, INOX)
for k in range(4): cil('Cocina perilla', 3.7+0.13*k, 0.865, Z0+0.78, Z0+0.80, 0.018, NEG).rotation_euler.x = math.pi/2
caja('Bacha cocina', 4.9, 1.10, Z0+0.70, 5.3, 1.45, Z0+0.902, INOX); cil('Griferia cocina', 5.1, 1.55, Z0+0.90, Z0+1.20, 0.015, INOX)
for cx, cy in ((1.5, 1.95), (2.1, 1.95), (1.5, 0.60), (2.1, 0.60)):
    cil('Banqueta asiento', cx, cy, Z0+0.70, Z0+0.74, 0.18, MUE); cil('Banqueta pie', cx, cy, Z0, Z0+0.70, 0.025, NEG); cil('Banqueta base', cx, cy, Z0, Z0+0.02, 0.15, NEG)
caja('Heladera', 6.40, 1.025, Z0, 7.10, 1.725, Z0+1.80, HEL); caja('Calefon', 6.55, 0.075, Z0+1.30, 6.95, 0.325, Z0+2.00, HEL)
# estar: dos chesters enfrentados, mesita, alfombra y salamandra con su caño
caja('Alfombra', 1.35, 3.30, Z0+0.002, 2.85, 4.95, Z0+0.012, ALF)
for x0, sg in ((2.85, -1),):                                    # el de la pared oeste se sacó: ahí va la biblioteca con la tele (2026-12-29)
    caja('Chester base', x0, 3.00, Z0+0.10, x0+0.90, 5.25, Z0+0.45, CUE)
    caja('Chester respaldo', x0 if sg > 0 else x0+0.72, 3.00, Z0+0.10, x0+0.18 if sg > 0 else x0+0.90, 5.25, Z0+0.78, CUE)
    for y0 in (3.00, 5.07): caja('Chester brazo', x0, y0, Z0+0.10, x0+0.90, y0+0.18, Z0+0.70, CUE)
    for px in (x0+0.05, x0+0.80): [caja('Chester pata', px, py, Z0, px+0.05, py+0.05, Z0+0.10, NEG) for py in (3.05, 5.15)]
mesa4('Mesita', 1.80, 3.75, 2.40, 4.50, 0.42, MUE)
PAN = mat('Pantalla TV', (0.02, 0.02, 0.025), 0.12)
def tele(n, eje, c, centro, zc, ancho=1.23, alto=0.71, sale=1):     # tele colgada de un muro: eje 'y' = muro hacia el fondo en x = c
    if eje == 'y': caja(n, c, centro-ancho/2, zc-alto/2, c+sale*0.045, centro+ancho/2, zc+alto/2, NEG); caja(n+' pantalla', c+sale*0.045, centro-ancho/2+0.012, zc-alto/2+0.012, c+sale*0.047, centro+ancho/2-0.012, zc+alto/2-0.012, PAN)
# biblioteca de la pared oeste del estar: de la puerta P5 al rincón del fondo, 35 cm de fondo, hasta 2,20; hueco central para la tele de 55"
BX0, BX1, BY0, BY1, BZ = 0.075, 0.425, 3.15, 5.55, Z0+2.20
caja('Biblioteca mueble bajo', BX0, BY0, Z0, BX1+0.10, BY1, Z0+0.50, MUE)                                  # bajo de 45 de fondo, con puertas
for yp in (BY0, 3.75, 4.95, BY1-0.025): caja('Biblioteca costado', BX0, yp, Z0+0.50, BX1, yp+0.025, BZ, MUE)
caja('Biblioteca techo', BX0, BY0, BZ-0.025, BX1, BY1, BZ, MUE)
for zs in (0.90, 1.30, 1.70): [caja('Biblioteca estante', BX0, a, Z0+zs, BX1, b, Z0+zs+0.025, MUE) for a, b in ((BY0, 3.75), (4.975, BY1))]
caja('Biblioteca estante tele', BX0, 3.775, Z0+1.65, BX1, 4.95, Z0+1.675, MUE)
LIB = [mat('Libro rojo', (0.45, 0.10, 0.08), 0.8), mat('Libro azul', (0.10, 0.18, 0.32), 0.8), mat('Libro ocre', (0.65, 0.50, 0.25), 0.8), mat('Libro gris', (0.55, 0.55, 0.52), 0.8)]
import random; random.seed(7)
for a, b in ((BY0+0.03, 3.73), (4.995, BY1-0.03)):
    for zs in (0.525, 0.925, 1.325, 1.725):
        y = a
        while y < b-0.05:
            w = random.uniform(0.025, 0.05); h = random.uniform(0.20, 0.30)
            if random.random() < 0.82: caja('Libro', BX0+0.04, y, Z0+zs, BX0+random.uniform(0.20, 0.26), y+w, Z0+zs+h, random.choice(LIB))
            y += w+0.003
tele('Tele living', 'y', BX0+0.02, 4.36, Z0+1.12)                                            # 55", centro a 1,12 del piso, frente al chester

cil('Salamandra', 2.10, 5.275, Z0+0.10, Z0+0.85, 0.22, NEG); cil('Salamandra cano', 2.10, 5.275, Z0+0.85, 2.85, 0.065, NEG)
# comedor: mesa de 1,50 x 1,65 y 8 sillas
mesa4('Mesa', 4.65, 3.15, 6.15, 4.80, 0.76, MUE, 0.05, 0.07)
for cx, cy, rot in ((5.025, 3.00, 's'), (5.775, 3.00, 's'), (5.025, 4.95, 'n'), (5.775, 4.95, 'n'), (4.50, 3.60, 'o'), (4.50, 4.35, 'o'), (6.30, 3.60, 'e'), (6.30, 4.35, 'e')):
    mesa4('Silla', cx-0.21, cy-0.21, cx+0.21, cy+0.21, 0.46, MUE, 0.03, 0.035)
    rx0, ry0, rx1, ry1 = {'s': (cx-0.21, cy-0.21, cx+0.21, cy-0.18), 'n': (cx-0.21, cy+0.18, cx+0.21, cy+0.21), 'o': (cx-0.21, cy-0.21, cx-0.18, cy+0.21), 'e': (cx+0.18, cy-0.21, cx+0.21, cy+0.21)}[rot]
    caja('Silla respaldo', rx0, ry0, Z0+0.46, rx1, ry1, Z0+0.90, MUE)
# baño: ducha escocesa con mampara, inodoro, mueble con bacha, espejo y toallero
caja('Ducha piso', 11.475, 1.425, Z0-0.01, 12.525, 2.325, Z0+0.004, CER)
caja('Mampara', 11.475, 1.395, Z0, 12.525, 1.405, Z0+1.95, VID); cil('Ducha lluvia', 12.0, 1.875, Z0+2.00, Z0+2.02, 0.12, INOX)
for yj in (1.65, 1.875, 2.10): caja('Chorro', 11.475, yj-0.02, Z0+1.0, 11.50, yj+0.02, Z0+1.04, INOX); caja('Chorro', 12.50, yj-0.02, Z0+1.0, 12.525, yj+0.02, Z0+1.04, INOX)
muro_y('Tabique ducha', 11.40, 1.425, 2.325)                      # tabique del 8 donde van los caños de la ducha (TAB de geometria.py): la mampara cierra solo el frente
def redondear(o, r, seg=4):
    m = o.modifiers.new('Bisel', 'BEVEL'); m.width = r; m.segments = seg; m.limit_method = 'NONE'; return o
# inodoro inteligente (2026-12-31): de una pieza, sin mochila a la vista; cuerpo trasero bajo con el asiento-bidet, tapa, panel al costado y control en la pared
redondear(caja('Inodoro cuerpo', 10.78, 2.07, Z0+0.24, 11.12, 2.32, Z0+0.50, LOZ), 0.06, 6)
o = cil('Inodoro tapa', 10.95, 1.93, Z0+0.41, Z0+0.44, 0.17, LOZ, 40); o.scale = (1, 1.40, 1); redondear(o, 0.012, 3)
redondear(caja('Inodoro panel', 11.12, 1.98, Z0+0.40, 11.15, 2.16, Z0+0.47, NEG), 0.008, 2)
redondear(caja('Inodoro control', 11.25, 2.32, Z0+0.80, 11.37, 2.325, Z0+0.95, NEG), 0.005, 2)
for k in range(3): cil('Inodoro luz', 11.155, 2.02+0.05*k, Z0+0.435, Z0+0.44, 0.006, TEL).rotation_euler.y = math.pi/2
o = cil('Inodoro pie', 10.95, 2.00, Z0, Z0+0.30, 0.13, LOZ, 32); o.scale = (1, 1.45, 1)
o = cil('Inodoro taza', 10.95, 1.93, Z0+0.24, Z0+0.39, 0.18, LOZ, 40); o.scale = (1, 1.45, 1); redondear(o, 0.03)
o = cil('Inodoro asiento', 10.95, 1.93, Z0+0.39, Z0+0.41, 0.185, LOZ, 40); o.scale = (1, 1.45, 1); redondear(o, 0.008, 2)
caja('Inodoro union', 10.83, 2.06, Z0+0.24, 11.07, 2.14, Z0+0.40, LOZ)
caja('Mueble bano', 9.675, 0.075, Z0+0.15, 11.475, 0.525, Z0+0.82, MUE); caja('Mueble bano tapa', 9.675, 0.075, Z0+0.82, 11.475, 0.525, Z0+0.85, TAPA)
cil('Bacha bano', 10.575, 0.30, Z0+0.85, Z0+0.99, 0.17, LOZ); caja('Espejo', 10.15, 0.076, Z0+1.10, 11.0, 0.085, Z0+1.90, ESP)
for k in range(8): caja('Toallero barra', 11.72, 0.10, Z0+0.40+0.12*k, 12.28, 0.12, Z0+0.42+0.12*k, INOX)
# dormitorio: cama centrada en el eje 4,35 con cabecera al este, mesas de luz y placard corredizo
caja('Cama base', 10.625, 3.675, Z0, 12.525, 5.025, Z0+0.30, MUE); caja('Cama colchon', 10.65, 3.70, Z0+0.30, 12.45, 5.00, Z0+0.52, TEL)
caja('Cama manta', 10.62, 3.67, Z0+0.50, 11.80, 5.03, Z0+0.545, MAN); caja('Cama respaldo', 12.45, 3.675, Z0, 12.525, 5.025, Z0+1.05, MUE)
for ya in (3.80, 4.40): caja('Almohada', 12.00, ya, Z0+0.52, 12.42, ya+0.55, Z0+0.64, TEL)
def esfera(r, loc):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=16, ring_count=10); return bpy.context.object
# puertas interiores PI1 (pasillo-baño) y PI2 (pasillo-dormitorio), 2026-12-31: placa de 0,70 x 2,00 con marco y tapa arriba hasta el encadenado,
# bisagra del lado del muro x = 9,60, abiertas 80° hacia el baño y hacia el dormitorio
PLA = mat('Puerta placa', (0.80, 0.70, 0.56), 0.45)
def puerta_placa(n, yw, x0, x1, sg, ang=80):
    caja(n+' marco', x0, yw-E, Z0, x0+0.03, yw+E, Z0+2.03, PLA); caja(n+' marco', x1-0.03, yw-E, Z0, x1, yw+E, Z0+2.03, PLA)
    caja(n+' marco', x0, yw-E, Z0+2.00, x1, yw+E, Z0+2.03, PLA); caja(n+' tapa', x0, yw-0.02, Z0+2.03, x1, yw+0.02, 2.485, PLA)
    caja(n+' dintel', x0, yw-E, 2.485, x1, yw+E, 2.80, REV)
    a = math.radians(ang); hx, hy = x0+0.035, yw+sg*(E-0.02); L = x1-x0-0.07
    ux, uy = math.cos(a), sg*math.sin(a)
    o = caja(n+' hoja', 0, 0, Z0+0.005, L, 0.04, Z0+1.995, PLA)
    o.location = (hx+ux*L/2, hy+uy*L/2, Z0+1.0); o.rotation_euler.z = math.atan2(uy, ux)
    mx, my = hx+ux*(L-0.07), hy+uy*(L-0.07)
    for k in (-1, 1): caja(n+' picaporte', mx-k*uy*0.035-0.06*ux, my+k*ux*0.035-0.06*uy, Z0+0.99, mx-k*uy*0.035+0.06*ux, my+k*ux*0.035+0.06*uy, Z0+1.01, INOX)
puerta_placa('PI1', 1.80, *VA['PI1'], -1); puerta_placa('PI2', 3.00, *VA['PI2'], 1)
# dormitorio (2026-12-31, rehecho): tele colgada del muro, bajo flotante con 3 cajones y luz cálida abajo,
# y un estante flotante a la derecha. Del borde de la puerta (y 3,85) al rincón del fondo; tele centrada en la cama (eje 4,35).
DX0, DY0, DY1 = 9.675, 3.85, 5.55
BX = DX0                                                               # 2026-12-31: sin los listones (pedido del usuario): todo va contra el muro
caja('Mueble dormitorio bajo', BX, DY0+0.05, Z0+0.22, BX+0.40, DY1-0.05, Z0+0.62, MUE)
for k in range(3):                                                     # 3 frentes de cajón con una ranura arriba como tirador
    a = DY0+0.05+k*(DY1-DY0-0.10)/3
    caja('Mueble dormitorio cajon', BX+0.40, a+0.004, Z0+0.225, BX+0.418, a+(DY1-DY0-0.10)/3-0.004, Z0+0.585, MUE)
    caja('Mueble dormitorio tirador', BX+0.405, a+0.06, Z0+0.585, BX+0.419, a+(DY1-DY0-0.10)/3-0.06, Z0+0.598, NEG)
LED = bpy.data.materials.new('Luz LED calida'); LED.use_nodes = True; _n = LED.node_tree.nodes['Principled BSDF']
_n.inputs['Emission Color' if 'Emission Color' in _n.inputs else 'Emission'].default_value = (1.0, 0.72, 0.42, 1); _n.inputs['Emission Strength'].default_value = 6.0
caja('Mueble dormitorio luz', BX+0.05, DY0+0.08, Z0+0.214, BX+0.35, DY1-0.08, Z0+0.22, LED)
caja('Mueble dormitorio estante', BX, 4.98, Z0+1.55, BX+0.26, DY1-0.06, Z0+1.585, MUE)
random.seed(11); y = 5.02
while y < 5.30:
    w = random.uniform(0.025, 0.045); caja('Libro', BX+0.03, y, Z0+1.585, BX+random.uniform(0.17, 0.22), y+w, Z0+1.585+random.uniform(0.18, 0.26), random.choice(LIB)); y += w+0.003
cil('Maceta', BX+0.13, 5.40, Z0+1.585, Z0+1.72, 0.06, TEL)
for k in range(7):
    o = esfera(0.05, (BX+0.13+0.05*math.cos(k), 5.40+0.05*math.sin(k), Z0+1.76+0.02*(k % 3))); o.name = 'Planta'; o.data.materials.append(PAS)
cil('Velador bajo', BX+0.20, 5.25, Z0+0.62, Z0+0.80, 0.05, NEG); cil('Velador pantalla', BX+0.20, 5.25, Z0+0.80, Z0+0.95, 0.09, TEL)
tele('Tele dormitorio', 'y', BX, 4.35, Z0+1.20, 1.10, 0.64)                                   # 49" colgada del muro, frente a la cama
for ym in (3.30, 5.10): caja('Mesa de luz', 12.20, ym, Z0, 12.50, ym+0.30, Z0+0.50, MUE); cil('Velador', 12.35, ym+0.15, Z0+0.50, Z0+0.80, 0.08, TEL)
caja('Placard', 10.575, 2.475, Z0, 12.525, 3.02, Z0+2.05, MUE)                                              # cuerpo
caja('Placard puerta corrediza', 10.575, 3.02, Z0+0.02, 11.60, 3.045, Z0+2.03, MUE); caja('Placard puerta corrediza', 11.50, 3.048, Z0+0.02, 12.525, 3.073, Z0+2.03, MUE)
caja('Placard riel', 10.575, 3.02, Z0+2.03, 12.525, 3.075, Z0+2.05, NEG)
for x0, y0 in ((11.52, 3.045), (11.53, 3.073)): caja('Placard tirador', x0, y0, Z0+0.80, x0+0.03, y0+0.012, Z0+1.40, NEG)
# decks (+0,33 -> 0,03), escalones de la entrada (+0,17), parrilla, banco del patio y pérgola baja al oeste (+2,55)
FD, ND = -0.075, 5.775
def deck(n, x0, y0, x1, y1, z, tablas='y'):
    caja(n+' base', x0, y0, z-0.15, x1, y1, z-0.025, MAD)
    if tablas == 'y':
        k = 0; x = x0
        while x < x1-1e-6: caja(n+' tabla', x+0.005, y0, z-0.025, min(x+0.145, x1), y1, z, DEC); x += 0.15; k += 1
    else:
        y = y0
        while y < y1-1e-6: caja(n+' tabla', x0, y+0.005, z-0.025, x1, min(y+0.145, y1), z, DEC); y += 0.15
deck('Deck oeste', -5.1, FD, -E, ND, 0.03, 'x'); deck('Deck norte', -E, ND, 9.525, 6.9, 0.03, 'x'); deck('Deck patio', 7.275, 3.075, 9.525, ND, 0.03, 'x')
deck('Escalon alto', 6.0, -1.5, 10.8, FD, 0.03, 'x'); deck('Escalon bajo', 5.7, -2.7, 11.1, -1.5, -0.13, 'x'); deck('Entrada', 7.275, FD, 9.525, 1.725, Z0, 'x')
caja('Parrilla', -3.15, 0.15, 0.03, -1.95, 1.2, 0.93, mat('Ladrillo', (0.55, 0.25, 0.15), 0.9))   # el banco del patio se sacó (2026-12-28)
PZ = 2.25; PX0, PX1 = -5.05, -0.125
for y in [0.6*k for k in range(10)]+[ND-0.05]: caja('Pergola tirante', PX0, y-0.025, PZ, PX1, y+0.025, PZ+0.15, MAD)
caja('Pergola carrera', PX0-0.05, FD, PZ, PX0, ND, PZ+0.15, MAD); caja('Pergola solera', PX1, FD, PZ, PX1+0.05, ND, PZ+0.15, MAD)
for py in (0, 1.9, 3.8, ND-0.05): caja('Pergola poste', PX0-0.10, py-0.05, -0.33, PX0, py+0.05, PZ, MAD)
for i in range(50): caja('Pergola liston', PX1-0.05-0.10*i, FD, PZ+0.15, PX1-0.10*i, ND, PZ+0.175, MAD)
# luz y cámaras
w = bpy.data.worlds.new('Cielo'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception: pass
sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(-150)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.08
# personas de 1,85 m para ver la escala (pedido del 2026-12-29): una en la puerta de entrada y otra junto a la ventana del dormitorio
PIEL = mat('Piel', (0.62, 0.44, 0.33), 0.6); REM = mat('Ropa remera', (0.16, 0.30, 0.50), 0.9); PAN = mat('Ropa pantalon', (0.10, 0.11, 0.14), 0.9); ZAP = mat('Ropa zapatillas', (0.85, 0.85, 0.83), 0.7)
def persona(n, x, y, z, mira=0.0, H=1.85):
    """Figura de H de alto parada en (x, y, z), mirando hacia el ángulo mira (0 = hacia +y). Proporciones de un adulto: piernas 0,52 H, cabeza 0,13 H."""
    k = H/1.85; partes = []
    def pieza(o): partes.append(o)
    for lado in (-1, 1):
        pieza(caja(n, lado*0.10-0.05, -0.06, 0, lado*0.10+0.05, 0.16, 0.07*k, ZAP))                 # zapatilla, la punta hacia adelante
        pieza(cil(n, lado*0.10, 0, 0.07*k, 0.96*k, 0.075*k, PAN, 16))                               # pierna
        o = cil(n, lado*0.235*k, 0, 0.82*k, 1.47*k, 0.045*k, REM, 12); pieza(o)                     # brazo
        pieza(esfera(0.05*k, (lado*0.235*k, 0, 0.80*k)))   # mano
        partes[-1].data.materials.append(PIEL)
    o = cil(n, 0, 0, 0.92*k, 1.50*k, 0.17*k, REM, 24); o.scale = (1.15, 0.70, 1); pieza(o)        # torso
    pieza(esfera(0.185*k, (0, 0, 1.47*k))); partes[-1].scale = (1.25, 0.65, 0.35); partes[-1].data.materials.append(REM)   # hombros
    pieza(cil(n, 0, 0, 1.50*k, 1.62*k, 0.055*k, PIEL, 12))                                          # cuello
    pieza(esfera(0.115*k, (0, 0.01, 1.735*k))); partes[-1].scale = (0.85, 1.0, 1.0); partes[-1].data.materials.append(PIEL)   # cabeza: arriba justo a H
    bpy.ops.object.select_all(action='DESELECT')
    for o in partes: o.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); bpy.ops.object.join()
    o = bpy.context.object; bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); o.name = n; o.rotation_euler.z = mira; o.location = (x, y, z); return o
persona('Persona 1,85 entrada', 8.25, 1.35, Z0, math.pi)                 # parada frente a la puerta de entrada, mirando al frente
persona('Persona 1,85 dormitorio', 11.95, 5.3, Z0, 0.0)                  # junto a la ventana de 3 hojas, mirando afuera
for o in bpy.data.objects:                                                # quedan en el visor 3D (capa 'Personas'), no en los renders (usuario, 2026-12-31)
    if o.name.startswith('Persona'): o.hide_render = True

def cam(n, pos, mira, lente):
    c = bpy.data.cameras.new(n); c.lens = lente; o = bpy.data.objects.new(n, c); bpy.context.collection.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(mira)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); return o
CAMS = {'01_frente': cam('Cam frente', (6.3, -11.5, 1.55), (6.3, 0, 2.05), 26), '02_frente_alero': cam('Cam alero', (10.4, -4.6, 1.5), (10.9, 0, 2.7), 24),
        '03_esquina_este': cam('Cam esquina', (15.4, -3.6, 1.1), (12.75, -0.2, 2.85), 32), '04_costado_este': cam('Cam costado', (20.5, 2.9, 1.55), (12.6, 2.9, 2.1), 28),
        '05_interior_esquina': cam('Cam interior', (4.6, 4.3, 1.45), (0.3, 0.6, 2.75), 22), '06_interior_muro_oeste': cam('Cam interior oeste', (5.2, 2.9, 1.3), (0.0, 2.9, 2.7), 20),
        '08_esquina_adentro': cam('Cam esquina adentro', (10.6, 2.0, 1.2), (12.35, 0.25, 2.95), 22), '09_esquina_afuera': cam('Cam esquina afuera', (14.9, -2.9, 1.3), (12.75, -0.1, 2.85), 45),
        '10_noroeste': cam('Cam noroeste', (-6.5, 12.5, 1.6), (3.4, 4.0, 1.9), 28), '11_noreste': cam('Cam noreste', (18.5, 11.5, 1.6), (9.5, 4.0, 1.9), 28),
        '07_entrada': cam('Cam entrada', (8.4, -3.6, 1.5), (8.4, 1.0, 2.75), 22)}
# las mismas vistas que los renders del 2026-12-03 (renders/*.jpg), para comparar en la línea de tiempo de la página
VISTAS = {'01_frente': ((6.3, -13.0, 1.6), (6.3, 1.0, 1.4), 30), '02_noroeste': ((-9.0, 13.0, 2.0), (3.5, 3.0, 1.2), 28), '03_contrafrente': ((5.0, 16.0, 1.6), (5.6, 3.0, 1.4), 28),
          '04_este': ((22.0, 2.0, 1.6), (6.0, 2.9, 1.4), 30), '05_patio': ((8.4, 6.6, 1.5), (8.4, 2.0, 1.2), 18), '06_cocina_barra': ((5.6, 3.6, 1.55), (2.6, 1.0, 0.95), 20),
          '07_estar_desde_comedor': ((6.6, 4.9, 1.5), (1.0, 3.4, 1.1), 20), '08_living': ((3.6, 1.7, 1.45), (1.5, 4.8, 1.0), 20), '09_comedor': ((2.4, 1.9, 1.5), (5.6, 4.6, 0.9), 22),
          '10_pasillo': ((7.5, 2.4, 1.5), (12.0, 2.4, 1.4), 20), '11_dormitorio': ((10.15, 5.50, 1.65), (12.4, 3.6, 0.7), 16), '12_dormitorio_al_patio': ((12.3, 3.4, 1.5), (9.6, 4.4, 1.2), 18),
          '13_bano_ducha': ((11.95, 0.40, 1.60), (12.0, 2.20, 1.05), 18), '14_bano_inodoro': ((10.85, 0.62, 1.45), (10.95, 2.10, 0.45), 20),
          '15_bano_bacha': ((11.9, 1.30, 1.55), (10.35, 0.25, 0.95), 18)}             # una vista a cada cosa (2026-12-31)
ANTERIORES = {n: cam('Vista ' + n, *v) for n, v in VISTAS.items()}     # siempre en el .blend; se renderizan con VISTAS=anteriores
if os.environ.get('VISTAS') == 'anteriores': CAMS = ANTERIORES
lz = bpy.data.lights.new('Luz dormitorio', 'POINT'); lz.energy = 50; lz.shadow_soft_size = 0.6   # el dormitorio todavía no tiene ventanas en la maqueta
lo = bpy.data.objects.new('Luz dormitorio', lz); lo.location = (10.6, 1.4, 0.9); bpy.context.collection.objects.link(lo)
EXP = {'08_esquina_adentro': 0.0, '05_interior_esquina': 2.2, '06_interior_muro_oeste': 2.2, '07_entrada': 0.4}
EXP.update({n: 0.5 for n in ('06_cocina_barra', '07_estar_desde_comedor', '08_living', '09_comedor', '10_pasillo', '11_dormitorio', '12_dormitorio_al_patio', '13_bano_ducha', '14_bano_inodoro', '15_bano_bacha')} if os.environ.get('VISTAS') == 'anteriores' else {})
if os.environ.get('VISTAS') == 'anteriores' and os.environ.get('MOTOR') != 'eevee':      # en Cycles los interiores salen más oscuros (2026-12-29)
    EXP.update({n: 1.5 for n in ('06_cocina_barra', '07_estar_desde_comedor', '08_living', '09_comedor', '10_pasillo', '11_dormitorio', '12_dormitorio_al_patio')}); EXP['05_patio'] = 0.8
SOLO = sys.argv[sys.argv.index('--')+2].split(',') if '--' in sys.argv and len(sys.argv) > sys.argv.index('--')+2 else None
_pc = bpy.context.preferences.addons['cycles'].preferences          # sin esto Cycles usaba el procesador aunque dijera GPU (2026-12-31)
for _t in ('OPTIX', 'CUDA'):
    try:
        _pc.compute_device_type = _t; _pc.get_devices()
        for _d in _pc.devices: _d.use = _d.type == _t
        break
    except Exception: pass
print('CYCLES DISPOSITIVO', _pc.compute_device_type, [d.name for d in _pc.devices if d.use])
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'; s.cycles.samples = 64; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.08
s.cycles.use_denoising = True
try: s.cycles.denoiser = 'OPTIX'
except Exception: pass
s.render.resolution_x, s.render.resolution_y = 1600, 1000; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 90
s.view_settings.exposure = -0.3
if os.environ.get('MOTOR') == 'eevee':
    s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = 32
    try: s.eevee.use_raytracing = True
    except Exception: pass
for n, c in CAMS.items():
    s.camera = c; s.render.filepath = f'//{SAL}/{n}.jpg'
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath('//estudio_alero.blend') if bpy.data.filepath else 'estudio_alero.blend')
import os
for n, c in CAMS.items():
    if SOLO and n[:2] not in SOLO: continue
    s.view_settings.exposure = EXP.get(n, -0.3) + (0.9 if os.environ.get('MOTOR') == 'eevee' else 0)
    s.camera = c; s.render.filepath = os.path.join(os.getcwd(), SAL, n+'.jpg'); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_mainfile()
