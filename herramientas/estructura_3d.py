"""Modelo 3D de la ESTRUCTURA de Casa Campito para despiece: cada pilotín, viga, columna, tramo de encadenado y pieza del techo es un objeto
con su nombre (P1, VF-frente-oeste, C1, ENC-..., T-x0.60, VM-entrada), agrupados en colecciones por etapa de obra. Sin muros, muebles ni terminaciones.
La geometría sale de herramientas/geometria.py (la misma de los planos E1 a E4).
    blender -b --python herramientas/estructura_3d.py
Deja estructura_3d.blend (armado), estructura_3d_despiece.blend (etapas separadas en altura) y los renders en renders/estructura/."""
import bpy, sys, os, math, mathutils
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); sys.path.insert(0, AQUI)
from geometria import *
bpy.ops.wm.read_factory_settings(use_empty=True)
def material(nombre, rgb):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 0.8; m.diffuse_color = (*rgb, 1); return m
MAT = {"1 Pilotines": material("pilotin", (0.75, 0.12, 0.10)), "2 Vigas de fundacion": material("viga fundacion", (0.85, 0.45, 0.10)),
       "3 Columnas": material("columna", (0.10, 0.35, 0.80)), "4 Encadenado": material("encadenado", (0.10, 0.55, 0.25)), "5 IPN": material("ipn", (0.25, 0.60, 0.65)),
       "6 Techo de madera": material("madera", (0.50, 0.30, 0.14)), "0 Terreno": material("terreno", (0.55, 0.60, 0.45))}
SUBE = {"0 Terreno": 0.0, "1 Pilotines": 0.0, "2 Vigas de fundacion": 1.0, "3 Columnas": 2.0, "4 Encadenado": 3.2, "5 IPN": 4.2, "6 Techo de madera": 5.4}     # separación del despiece
COLS = {}
for n in MAT:
    c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); COLS[n] = c
def poner(o, col, nombre):
    o.name = nombre; o.data.name = nombre; o.data.materials.append(MAT[col])
    for c in list(o.users_collection): c.objects.unlink(o)
    COLS[col].objects.link(o); o["etapa"] = col; return o
def caja(col, nombre, x0, y0, z0, x1, y1, z1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = bpy.context.object
    o.scale = (x1-x0, y1-y0, z1-z0); bpy.ops.object.transform_apply(scale=True); o["medidas_cm"] = f"{(x1-x0)*100:.0f} x {(y1-y0)*100:.0f} x {(z1-z0)*100:.0f}"; return poner(o, col, nombre)
def lado(v): return ("frente" if v[1] == 0 else "fondo" if v[1] == 5.7 else f"y{v[1]:.2f}") if v[0] == "y" else ("oeste" if v[1] == 0 else "este" if v[1] == 12.6 else f"x{v[1]:.2f}")
def viga(col, pref, v, z0, z1):
    k, c, a, b = v; n = f"{pref}-{lado(v)}-{a:.2f}a{b:.2f}"
    return caja(col, n, a-E, c-E, z0, b+E, c+E, z1) if k == "y" else caja(col, n, c-E, a-E, z0, c+E, b+E, z1)
for n, (x, y) in enumerate(sorted(PIL, key=lambda p: (-p[1], p[0])), 1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.125, depth=PROF, location=(x, y, -PROF/2)); o = poner(bpy.context.object, "1 Pilotines", f"P{n}"); o["medidas_cm"] = f"diametro 25 x {PROF*100:.0f}"
for v in VF+[VC, VOL]+VCORTAS: viga("2 Vigas de fundacion", "VF", v, *Z_VF)
for k, c, a, b in TORSION:                           # tramos de 25 x 30 que sostienen un tabique en voladizo (se superponen a la viga de 15)
    w = ANCHO_TORSION/2; n = f"VF-torsion-{lado((k, c, a, b))}-{a:.2f}a{b:.2f} ({ANCHO_TORSION*100:.0f}x30)"
    caja("2 Vigas de fundacion", n, a-E, c-w, Z_VF[0], b+E, c+w, Z_VF[1]) if k == "y" else caja("2 Vigas de fundacion", n, c-w, a-E, Z_VF[0], c+w, b+E, Z_VF[1])
for n, (x, y) in enumerate(sorted(COL, key=lambda p: (-p[1], p[0])), 1):
    caja("3 Columnas", f"C{n}", x-E, y-E, Z_VF[1], x+E, y+E, Z_IPN[0] if (x, y) in COL_IPN else Z_ENC[0])
for v in ENC:                                        # recorrido propio (sigue los muros, no las vigas de fundación); el tramo de ENC_ALTO crece hacia arriba
    h = ENC_ALTO.get(v, Z_ENC[1]-Z_ENC[0]); o = viga("4 Encadenado", "ENC", v, Z_ENC[0], Z_ENC[0]+h)
    if v in ENC_ALTO: o.name += f" 15x{h*100:.0f}"; o.data.name = o.name
caja("5 IPN", "IPN 220 de 7,35 m", IPN[1], IPN[0]-0.049, Z_IPN[0], IPN[2], IPN[0]+0.049, Z_IPN[1])
# techo de madera, todo de 2x6" (5 x 15): tirantes inclinados, colas sobre los muros norte-sur, canes de los aleros este y oeste, testeros y, tocando los tirantes por debajo, las vigas de la entrada y del patio
TECHO = "6 Techo de madera"
def zt(y): return Z_TIR+PEND*(y+E)                   # cara de abajo de los tirantes (Z_TIR se mide en la cara de afuera del muro del frente, y = -E)
def tirante(nombre, x, y0, y1):                      # pieza inclinada con las puntas a plomo: una caja a la que se le sube cada vértice hasta zt(y)
    o = caja(TECHO, nombre, x-0.025, y0, 0, x+0.025, y1, 0.15); o["medidas_cm"] = f"5 x {(y1-y0)*math.hypot(1, PEND)*100:.0f} x 15"      # el largo real, siguiendo la pendiente
    for v in o.data.vertices: v.co.z += zt(v.co.y)
    o.data.update()
for x in sorted(TIR_X+list(TIR_BORDE)): tirante(f"T-x{x:.2f}", x, *TIR_Y)
for x in TIR_COLAS: tirante(f"Cola-frente-x{x:.2f}", x, TIR_Y[0], -0.025); tirante(f"Cola-fondo-x{x:.2f}", x, 5.725, TIR_Y[1])      # de la punta al can de la esquina
for (x0, x1), n in zip(CANES_X, ("oeste", "este")):
    for y in CANES_Y: caja(TECHO, f"Can-{n}-y{y:.2f}", x0, y-0.025, zt(y), x1, y+0.025, zt(y)+0.15)
for n, y, d in (("frente", TIR_Y[0], -0.05), ("fondo", TIR_Y[1], 0.05)): caja(TECHO, f"Testero-{n}", TESTEROS[0], min(y, y+d), zt(y), TESTEROS[1], max(y, y+d), zt(y)+0.15)      # pegados a las puntas
for k, y, a, b in VIGAS_MADERA: caja(TECHO, f"VM-{'entrada' if y == 0 else 'patio'} (2 de 2x6 juntos)", a+E-APOYO_VM, y-0.05, zt(y)-0.15, b-E+APOYO_VM, y+0.05, zt(y))
for o in COLS[TECHO].objects: o.visible_shadow = False   # el techo no proyecta sombra: las rayas de los tirantes tapaban el encadenado, el IPN y el terreno
print(f"APOYO de los tirantes en y = {IPN[0]:.2f}: bajo tirante {zt(IPN[0]):.3f}, cara de arriba del IPN {Z_IPN[1]:.3f}, diferencia {(zt(IPN[0])-Z_IPN[1])*1000:+.0f} mm")
# terreno y suelo firme: planos translúcidos que no proyectan sombra, para ver los pilotines enterrados y cuánto entra cada uno en el firme
FIR = material("suelo firme", (0.62, 0.40, 0.20)); b = FIR.node_tree.nodes["Principled BSDF"]      # el firme tiene luz propia, así no recibe sombras: la de la estructura se confundía con la que cae sobre el terreno
b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value; b.inputs["Emission Strength"].default_value = 1; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Specular IOR Level"].default_value = 0
for nombre, z, mt in (("terreno 0,00", -0.002, MAT["0 Terreno"]), (f"suelo firme -{FIRME:.2f} (a verificar en cada pozo)".replace(".", ","), -FIRME, FIR)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(6.3, 2.85, z)); t = bpy.context.object; t.scale = (22, 15, 1); poner(t, "0 Terreno", nombre)
    t.data.materials[0] = mt; t.visible_shadow = False; mt.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35
    try: mt.surface_render_method = 'BLENDED'
    except Exception: mt.blend_method = 'BLEND'
# luz, cámara y render
s = bpy.context.scene; s.unit_settings.system = 'METRIC'
bpy.ops.object.light_add(type='SUN', location=(0, 0, 10), rotation=(math.radians(50), 0, math.radians(-35))); bpy.context.object.data.energy = 2.2
w = bpy.data.worlds.new("cielo"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.93, 0.95, 0.98, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
def camara(nombre, pos, mira, lente=35):
    bpy.ops.object.camera_add(location=pos); c = bpy.context.object; c.name = nombre; c.data.lens = lente
    d = [m-p for m, p in zip(mira, pos)]
    c.rotation_euler = mathutils.Vector(d).to_track_quat('-Z', 'Y').to_euler(); return c
def encuadrar(margen=1.06):                          # cada cámara, sin girar, se ubica donde entra todo lo que se ve
    for c in CAM.values(): c.data.lens *= margen     # se encuadra con un lente algo más largo y se vuelve al de siempre: queda un margen parejo
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    P = [k for o in bpy.data.objects if "etapa" in o and not o.hide_render for q in o.bound_box for k in o.matrix_world @ mathutils.Vector(q)]
    for c in CAM.values(): c.location = c.camera_fit_coords(dg, P)[0]; c.data.lens /= margen
# miran 30° hacia abajo: entre los tirantes se ve lo que hay debajo, y cada pilotín se ve entero a través del terreno. encuadrar() las ubica
CAM = {"suroeste": camara("cam suroeste", (-9.5, -12.5, 13.3), (6.3, 2.85, 0.6)), "noreste": camara("cam noreste", (22.0, 17.5, 13.3), (6.3, 2.85, 0.6))}
s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x, s.render.resolution_y = 1920, 1200; s.view_settings.view_transform = 'Standard'
try: s.eevee.taa_render_samples = 32
except Exception: pass
SAL = os.path.join(RAIZ, "renders", "estructura"); os.makedirs(SAL, exist_ok=True)
def sacar(sufijo):
    for n, c in CAM.items():
        s.camera = c; s.render.filepath = os.path.join(SAL, f"estructura_{sufijo}_{n}.png"); bpy.ops.render.render(write_still=True)
encuadrar(); s.camera = CAM["suroeste"]; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAIZ, "estructura_3d.blend")); sacar("armada")
for o in bpy.data.objects:
    if "etapa" in o: o.location.z += SUBE[o["etapa"]]+PROF      # las etapas se separan y todo sube lo que mide el pilotín, para verlo entero
for t in COLS["0 Terreno"].objects: t.hide_render = t.hide_viewport = True
encuadrar(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAIZ, "estructura_3d_despiece.blend")); sacar("despiece")
print("OBJETOS", {n: len(c.objects) for n, c in COLS.items()})
