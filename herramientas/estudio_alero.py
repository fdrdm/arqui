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
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal; return m
REV = mat('Revoque', (0.86, 0.85, 0.82), 0.85); HOR = mat('Hormigon', (0.52, 0.52, 0.50), 0.8); MAD = mat('Madera', (0.36, 0.20, 0.09), 0.55)
MAC = mat('Machimbre', (0.62, 0.42, 0.22), 0.5); CHA = mat('Chapa', (0.55, 0.57, 0.58), 0.35, 0.9); PAS = mat('Pasto', (0.16, 0.26, 0.09), 0.95); ACE = mat('Acero', (0.18, 0.18, 0.19), 0.5, 0.8)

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
rajas = [(1.2+1.2*i, 1.8+1.2*i, 2.25) for i in range(4)]            # un vano entre tirantes sí, uno no
muro_x('Frente estar', 0, E, 7.125, rajas, ante=0.40)
muro_x('Frente dormitorio', 0, 9.675, 12.525)
muro_x('Fondo estar', 5.70, E, 7.125, [(0.6, 1.8, 2.25), (2.4, 3.6, 2.25), (4.2, 6.6, 2.25)]); muro_x('Fondo dormitorio', 5.70, 9.675, 12.525)
muro_x('Entrada', 1.80, 7.275, 9.525, [(7.276, 9.524, 2.25)]); muro_x('Pasillo-patio', 3.00, 7.275, 9.525, [(7.276, 9.524, 2.25)])
muro_x('Heladera', 1.80, 6.3, 7.125); muro_x('Alacena', 0.45, 6.3, 7.125)
muro_x('Tabique bano', 2.40, 10.575, 12.525)
muro_y('Oeste', 0, -E, T, [(1.8, 3.0, 2.25)]); muro_y('Este', 12.60, -E, T, [(0.3, 2.1, 2.25), (3.45, 5.25, 2.25)])
caja('Antepecho bano', 12.6-E, 0.3, 0.20, 12.6+E, 2.1, 0.40, REV); caja('Antepecho dormitorio', 12.6-E, 3.45, 0.20, 12.6+E, 5.25, 0.40, REV); caja('Antepecho comedor', 4.2, 5.70-E, 0.20, 6.6, 5.70+E, 1.10, REV)
muro_y('Estar-entrada frente', 7.20, -E, 1.875); muro_y('Estar-patio', 7.20, 2.925, T, [(3.75, 4.95, 2.25)])
muro_y('Dormitorio-entrada frente', 9.60, -E, 1.875); muro_y('Dormitorio-patio', 9.60, 2.925, T, [(3.15, 3.75, 2.25), (4.95, 5.55, 2.25)])
muro_y('Tabique hall', 10.50, 1.725, 3.075)
for x in (7.20, 9.60): caja('Dintel pasillo', x-E, 1.875, 2.25, x+E, 2.925, 2.80, REV); cierre_y('Cierre pasillo', x, 1.875, 2.925)
# carpinterías de vidrio repartido: vidrio opaco al medio del muro + marco y parteluces
VID = mat('Vidrio', (0.05, 0.07, 0.08), 0.05); CAR = mat('Carpinteria', (0.03, 0.03, 0.03), 0.5)
def vent(eje, c, a, b, z0, z1, paños, filas, rep=True):       # eje 'x': muro paralelo al frente en y=c, de a a b; eje 'y': muro hacia el fondo en x=c
    def pieza(n, u0, u1, w0, w1, e, m):
        if eje == 'x': caja(n, u0, c-e, w0, u1, c+e, w1, m)
        else: caja(n, c-e, u0, w0, c+e, u1, w1, m)
    pieza('Vidrio', a, b, z0, z1, 0.004, VID)
    for i in range(paños+1):
        u = a+(b-a)*i/paños; g = 0.05 if i in (0, paños) or (b-a)/paños > 0.5 else 0.025
        pieza('Marco', max(a, u-g/2-(g/2 if i == paños else 0)), min(b, u+g/2+(g/2 if i == 0 else 0)), z0, z1, 0.03, CAR)
        if rep and i < paños and (b-a)/paños > 0.45:          # cada hoja se parte al medio
            um = u+(b-a)/paños/2; pieza('Parteluz', um-0.0125, um+0.0125, z0, z1, 0.02, CAR)
    for k in range(filas+1):
        w = z0+(z1-z0)*k/filas; g = 0.05 if k in (0, filas) else 0.025
        pieza('Travesaño', a, b, max(z0, w-g/2-(g/2 if k == filas else 0)), min(z1, w+g/2+(g/2 if k == 0 else 0)), 0.02 if 0 < k < filas else 0.03, CAR)
for a, b, zh in rajas: vent('x', 0, a, b, 0.40, 2.25, 1, 1, False)
vent('x', 1.80, 7.275, 9.525, 0.20, 2.25, 4, 5); vent('x', 3.00, 7.275, 9.525, 0.20, 2.25, 4, 5)
for a in (0.6, 2.4): vent('x', 5.70, a, a+1.2, 0.20, 2.25, 2, 5)
vent('x', 5.70, 4.2, 6.6, 1.10, 2.25, 4, 1, False)
vent('y', 0, 1.8, 3.0, 0.20, 2.25, 2, 5); vent('y', 7.20, 3.75, 4.95, 0.20, 2.25, 2, 5)
vent('y', 9.60, 3.15, 3.75, 0.20, 2.25, 1, 5); vent('y', 9.60, 4.95, 5.55, 0.20, 2.25, 1, 5)
vent('y', 12.60, 0.3, 2.1, 0.40, 2.25, 3, 1, False); vent('y', 12.60, 3.45, 5.25, 0.40, 2.25, 3, 1, False)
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
caja('IPN 220', -E, 1.80-0.049, zb(1.80)-0.22, 7.275, 1.80+0.049, zb(1.80), ACE)
# luz y cámaras
w = bpy.data.worlds.new('Cielo'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception: pass
sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(-150)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.08
def cam(n, pos, mira, lente):
    c = bpy.data.cameras.new(n); c.lens = lente; o = bpy.data.objects.new(n, c); bpy.context.collection.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(mira)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); return o
CAMS = {'01_frente': cam('Cam frente', (6.3, -11.5, 1.55), (6.3, 0, 2.05), 26), '02_frente_alero': cam('Cam alero', (10.4, -4.6, 1.5), (10.9, 0, 2.7), 24),
        '03_esquina_este': cam('Cam esquina', (15.4, -3.6, 1.1), (12.75, -0.2, 2.85), 32), '04_costado_este': cam('Cam costado', (20.5, 2.9, 1.55), (12.6, 2.9, 2.1), 28),
        '05_interior_esquina': cam('Cam interior', (4.6, 4.3, 1.45), (0.3, 0.6, 2.75), 22), '06_interior_muro_oeste': cam('Cam interior oeste', (5.2, 2.9, 1.3), (0.0, 2.9, 2.7), 20),
        '08_esquina_adentro': cam('Cam esquina adentro', (10.6, 2.0, 1.2), (12.35, 0.25, 2.95), 22), '09_esquina_afuera': cam('Cam esquina afuera', (14.9, -2.9, 1.3), (12.75, -0.1, 2.85), 45),
        '10_noroeste': cam('Cam noroeste', (-6.5, 12.5, 1.6), (3.4, 4.0, 1.9), 28), '11_noreste': cam('Cam noreste', (18.5, 11.5, 1.6), (9.5, 4.0, 1.9), 28),
        '07_entrada': cam('Cam entrada', (8.4, -3.6, 1.5), (8.4, 1.0, 2.75), 22)}
lz = bpy.data.lights.new('Luz dormitorio', 'POINT'); lz.energy = 50; lz.shadow_soft_size = 0.6   # el dormitorio todavía no tiene ventanas en la maqueta
lo = bpy.data.objects.new('Luz dormitorio', lz); lo.location = (10.6, 1.4, 0.9); bpy.context.collection.objects.link(lo)
EXP = {'08_esquina_adentro': 0.0, '05_interior_esquina': 2.2, '06_interior_muro_oeste': 2.2, '07_entrada': 0.4}
SOLO = sys.argv[sys.argv.index('--')+2].split(',') if '--' in sys.argv and len(sys.argv) > sys.argv.index('--')+2 else None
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
