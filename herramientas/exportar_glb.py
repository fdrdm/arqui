"""Exporta casa_3d_render.blend a docs/modelo/casa.glb para el visor web.
Se corre con:  blender -b casa_3d_render.blend --python herramientas/exportar_glb.py -- docs/modelo/casa.glb
No guarda el .blend: los cambios (materiales planos, agrupado por colección) son solo para la exportación."""
import bpy, sys
D = bpy.data
salida = sys.argv[sys.argv.index('--') + 1]

# Materiales planos: el visor no entiende las texturas procedurales de Cycles.
ESPECIALES = {  # nombre: (rgb, rugosidad, metal, alfa, emisión)
    'Vidrio': ((0.72, 0.86, 0.90), 0.05, 0.0, 0.22, 0),
    'Vidrio mampara': ((0.80, 0.90, 0.92), 0.05, 0.0, 0.25, 0),
    'Espejo': ((0.85, 0.88, 0.90), 0.03, 1.0, 1.0, 0),
    'Acero inoxidable': ((0.75, 0.76, 0.78), 0.25, 1.0, 1.0, 0),
    'Luz calida': ((1.0, 0.85, 0.62), 0.5, 0.0, 1.0, 2.0),
    'Chapa negra': ((0.07, 0.07, 0.08), 0.45, 0.6, 1.0, 0),
    'Hierro negro': ((0.04, 0.04, 0.045), 0.5, 0.5, 1.0, 0),
    'Pantalla TV': ((0.02, 0.02, 0.025), 0.1, 0.0, 1.0, 0),
}
for m in D.materials:
    if m.name.startswith('Concrete'):
        rgb, rug, met, alfa, emi = (0.58, 0.58, 0.56), 0.9, 0.0, 1.0, 0
    elif m.name in ESPECIALES:
        rgb, rug, met, alfa, emi = ESPECIALES[m.name]
    else:
        rgb, rug, met, alfa, emi = tuple(m.diffuse_color[:3]), 0.7, 0.0, 1.0, 0
        pb = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes and m.node_tree else None
        if pb and not pb.inputs['Base Color'].is_linked:                       # la maqueta pone el color en el nodo, no en diffuse_color
            rgb = tuple(pb.inputs['Base Color'].default_value[:3]); rug = pb.inputs['Roughness'].default_value; met = pb.inputs['Metallic'].default_value
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rug
    b.inputs['Metallic'].default_value = met
    b.inputs['Alpha'].default_value = alfa
    if emi:
        b.inputs['Emission Color'].default_value = (*rgb, 1)
        b.inputs['Emission Strength'].default_value = emi
    if alfa < 1:
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass

# El terreno llega hasta el horizonte para los renders; para el visor alcanza con un parche.
t = D.objects.get('Terreno')
if t: t.dimensions = (70, 70, t.dimensions.z)

# Un nodo por colección, para poder prender y apagar capas en el visor.
esc = bpy.context.scene
for c in list(D.collections):
    if c.name == 'Luces':
        for o in list(c.objects): D.objects.remove(o, do_unlink=True)
        continue
    objs = [o for o in c.objects if o.parent is None]
    if not objs: continue
    e = D.objects.new('capa:' + c.name, None)
    esc.collection.objects.link(e)
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
# La maqueta de estudio_alero.py deja todo suelto en la escena: se agrupa por el nombre de cada pieza.
GRUPOS = (('Entorno', ('Terreno',)), ('Aberturas', ('Vidrio', 'Marco', 'Parteluz', 'Travesaño')),
          ('Techo', ('Tirante', 'Cola', 'Can', 'Testero', 'Machimbre', 'Fenolico', 'Junta', 'Clavadera', 'Chapa', 'Cenefa', 'IPN')),
          ('Piso', ('Platea',)), ('Personas de 1,85 m', ('Persona',)))
sueltos = [o for o in esc.collection.objects if o.parent is None and o.type == 'MESH']
for o in [o for o in esc.collection.objects if o.type == 'LIGHT']: D.objects.remove(o, do_unlink=True)
if sueltos:
    nodos = {}
    for o in sueltos:
        g = next((n for n, pref in GRUPOS if o.name.startswith(pref)), 'Muros')
        if g not in nodos: nodos[g] = D.objects.new('capa:' + g, None); esc.collection.objects.link(nodos[g])
        mw = o.matrix_world.copy(); o.parent = nodos[g]; o.matrix_world = mw
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=salida, export_format='GLB', export_cameras=True, export_lights=False,
                          export_apply=True, export_yup=True, export_image_format='NONE')
print('GLB', salida)
