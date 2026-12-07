"""Modelo 3D de la ESTRUCTURA de Casa Campito para despiece: cada pilotín, viga, columna y tramo de encadenado es un objeto
con su nombre (P1, VF-frente-oeste, C1, ENC-...), agrupados en colecciones por etapa de obra. Sin muros, muebles ni terminaciones.
La geometría sale de herramientas/geometria.py (la misma de los planos E1 a E4).
    blender -b --python herramientas/estructura_3d.py
Deja estructura_3d.blend (armado), estructura_3d_despiece.blend (etapas separadas en altura) y los renders en renders/estructura/."""
import bpy, sys, os, math
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); sys.path.insert(0, AQUI)
from geometria import *
bpy.ops.wm.read_factory_settings(use_empty=True)
def material(nombre, rgb):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 0.8; m.diffuse_color = (*rgb, 1); return m
MAT = {"1 Pilotines": material("pilotin", (0.75, 0.12, 0.10)), "2 Vigas de fundacion": material("viga fundacion", (0.85, 0.45, 0.10)),
       "3 Columnas": material("columna", (0.10, 0.35, 0.80)), "4 Encadenado": material("encadenado", (0.10, 0.55, 0.25)), "5 IPN": material("ipn", (0.25, 0.60, 0.65)),
       "0 Terreno": material("terreno", (0.55, 0.60, 0.45))}
SUBE = {"0 Terreno": 0.0, "1 Pilotines": 0.0, "2 Vigas de fundacion": 1.0, "3 Columnas": 2.0, "4 Encadenado": 3.2, "5 IPN": 4.2}     # separación del despiece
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
for v in VF+[VC, VOL]: viga("2 Vigas de fundacion", "VF", v, *Z_VF)
for n, (x, y) in enumerate(sorted(COL, key=lambda p: (-p[1], p[0])), 1):
    caja("3 Columnas", f"C{n}", x-E, y-E, Z_VF[1], x+E, y+E, Z_IPN[0] if (x, y) in COL_IPN else Z_ENC[0])
for v in VF: viga("4 Encadenado", "ENC", v, *Z_ENC)
caja("5 IPN", "IPN 220 de 7,35 m", IPN[1], IPN[0]-0.049, Z_IPN[0], IPN[2], IPN[0]+0.049, Z_IPN[1])
bpy.ops.mesh.primitive_plane_add(size=1, location=(6.3, 2.85, -0.002)); t = bpy.context.object; t.scale = (22, 15, 1); poner(t, "0 Terreno", "terreno 0,00")
mt = MAT["0 Terreno"]; mt.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35      # terreno translúcido: se ven los pilotines enterrados
try: mt.surface_render_method = 'BLENDED'
except Exception: mt.blend_method = 'BLEND'
t.visible_shadow = False
# luz, cámara y render
s = bpy.context.scene; s.unit_settings.system = 'METRIC'
bpy.ops.object.light_add(type='SUN', location=(0, 0, 10), rotation=(math.radians(50), 0, math.radians(-35))); bpy.context.object.data.energy = 2.2
w = bpy.data.worlds.new("cielo"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.93, 0.95, 0.98, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.45
def camara(nombre, pos, mira, lente=35):
    bpy.ops.object.camera_add(location=pos); c = bpy.context.object; c.name = nombre; c.data.lens = lente
    d = [m-p for m, p in zip(mira, pos)]; import mathutils
    c.rotation_euler = mathutils.Vector(d).to_track_quat('-Z', 'Y').to_euler(); return c
CAM = {"suroeste": camara("cam suroeste", (-9.5, -12.5, 8.5), (6.3, 2.85, 0.6)), "noreste": camara("cam noreste", (22.0, 17.5, 8.5), (6.3, 2.85, 0.6))}
s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x, s.render.resolution_y = 1920, 1200; s.view_settings.view_transform = 'Standard'
try: s.eevee.taa_render_samples = 32
except Exception: pass
SAL = os.path.join(RAIZ, "renders", "estructura"); os.makedirs(SAL, exist_ok=True)
def sacar(sufijo):
    for n, c in CAM.items():
        s.camera = c; s.render.filepath = os.path.join(SAL, f"estructura_{sufijo}_{n}.png"); bpy.ops.render.render(write_still=True)
s.camera = CAM["suroeste"]; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAIZ, "estructura_3d.blend")); sacar("armada")
for o in bpy.data.objects:
    if "etapa" in o: o.location.z += SUBE[o["etapa"]]
bpy.data.objects["terreno 0,00"].hide_render = True; bpy.data.objects["terreno 0,00"].hide_viewport = True
for o in bpy.data.objects:
    if "etapa" in o: o.location.z += PROF                # todo sube lo que mide el pilotín, para verlo entero
for c in CAM.values(): c.location.z += 3.0; c.location.x += (c.location.x-6.3)*0.25; c.location.y += (c.location.y-2.85)*0.25
import mathutils
for c in CAM.values(): c.rotation_euler = (mathutils.Vector((6.3, 2.85, 2.6))-c.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAIZ, "estructura_3d_despiece.blend")); sacar("despiece")
print("OBJETOS", {n: len(c.objects) for n, c in COLS.items()})
