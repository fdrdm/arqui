import bpy, sys, math, time
from mathutils import Vector
s=bpy.context.scene; D=bpy.data
OX,OY=4.492,1.61; F=0.205
args=sys.argv[sys.argv.index('--')+1:]; modo=args[0]; out=args[1]; vistas=args[2].split(',') if len(args)>2 else None
def principled(m):
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0],o.inputs[0]); return nt,b
def madera(n,rgb,eje='x',tablas=None,rough=0.45):
    m=D.materials.get(n) or D.materials.new(n); m.diffuse_color=(*rgb,1); nt,b=principled(m); L=nt.links.new
    g=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); L(g.outputs['Position'],mp.inputs['Vector'])
    sc=[14,14,14]; sc['xyz'.index(eje)]=0.9; mp.inputs['Scale'].default_value=sc
    no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.0; no.inputs['Detail'].default_value=8; no.inputs['Roughness'].default_value=0.65; L(mp.outputs[0],no.inputs['Vector'])
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.30; cr.color_ramp.elements[1].position=0.75
    cr.color_ramp.elements[0].color=(*[c*0.62 for c in rgb],1); cr.color_ramp.elements[1].color=(*[min(1,c*1.12) for c in rgb],1); L(no.outputs[0],cr.inputs[0]); col=cr.outputs[0]
    if tablas:
        largo,ancho=tablas; br=nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value=1; br.inputs['Brick Width'].default_value=largo; br.inputs['Row Height'].default_value=ancho
        br.inputs['Mortar Size'].default_value=0.0025; br.inputs['Color1'].default_value=(1,1,1,1); br.inputs['Color2'].default_value=(0.80,0.80,0.80,1); br.inputs['Mortar'].default_value=(0.12,0.10,0.08,1); br.offset=0.37
        L(g.outputs['Position'],br.inputs['Vector']); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1
        L(col,mx.inputs['A']); L(br.outputs['Color'],mx.inputs['B']); col=mx.outputs['Result']
    L(col,b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; return m
def moteado(n,rgb,esc,var,rough):
    m=D.materials.get(n) or D.materials.new(n); m.diffuse_color=(*rgb,1); nt,b=principled(m); L=nt.links.new
    g=nt.nodes.new('ShaderNodeNewGeometry'); no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=esc; no.inputs['Detail'].default_value=6; L(g.outputs['Position'],no.inputs['Vector'])
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.3; cr.color_ramp.elements[1].position=0.7
    cr.color_ramp.elements[0].color=(*[c*(1-var) for c in rgb],1); cr.color_ramp.elements[1].color=(*[min(1,c*(1+var)) for c in rgb],1); L(no.outputs[0],cr.inputs[0]); L(cr.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=rough; return m
def vidrio(n,tinte):
    m=D.materials[n]; m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new
    o=nt.nodes.new('ShaderNodeOutputMaterial'); mx=nt.nodes.new('ShaderNodeMixShader'); fr=nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.5
    t=nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs['Color'].default_value=(*tinte,1); gl=nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=0.0
    L(fr.outputs[0],mx.inputs[0]); L(t.outputs[0],mx.inputs[1]); L(gl.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0])
def cambiar(viejo,nuevo,objs=None):
    for o in (objs or D.objects):
        if o.type=='MESH':
            for sl in o.material_slots:
                if sl.material and sl.material.name==viejo: sl.material=nuevo
def apuntar(o,pos,tgt):
    o.location=(pos[0]+OX,pos[1]+OY,pos[2]); t=Vector((tgt[0]+OX,tgt[1]+OY,tgt[2])); o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler()
def camara(n,pos,tgt,lens):
    o=D.objects.get(n)
    if not o: c=D.cameras.new(n); o=D.objects.new(n,c); s.collection.objects.link(o)
    o.data.lens=lens; o.data.clip_start=0.05; apuntar(o,pos,tgt); return o
def luz(n,pos,w,tam,rgb=(1.0,0.82,0.62)):
    if D.objects.get(n): return
    l=D.lights.new(n,'AREA'); l.energy=w; l.size=tam; l.color=rgb; o=D.objects.new(n,l); col_l.objects.link(o); o.location=(pos[0]+OX,pos[1]+OY,pos[2])
if modo=='armar':
    # ----- materiales elegidos
    cambiar('Piso hormigon alisado',madera('Piso madera',(0.60,0.38,0.19),'x',(1.6,0.12),0.35))
    madera('Machimbre cielorraso',(0.70,0.50,0.29),'x',(3.0,0.10),0.55)
    est=D.collections['Estructura (SketchUp)']; tm=madera('Tirante madera',(0.58,0.38,0.20),'y',None,0.5); MURO=D.materials['Muro revoque blanco']
    for o in est.objects:
        w=[o.matrix_world@Vector(c) for c in o.bound_box]; zmax=max(v.z for v in w); dy=max(v.y for v in w)-min(v.y for v in w); dx=max(v.x for v in w)-min(v.x for v in w)
        if dy>6 and dx<0.2: nuevo=tm
        elif zmax>1: nuevo=MURO
        else: continue
        for sl in o.material_slots: sl.material=nuevo
    moteado('Barra tapa',(0.52,0.52,0.50),3.0,0.12,0.45)
    madera('Barra mueble madera',(0.55,0.36,0.18),'x'); madera('Barra puertas',(0.55,0.36,0.18),'x')
    madera('Deck madera',(0.50,0.34,0.19),'x',None,0.6); madera('Mesa madera',(0.62,0.43,0.24),'y'); madera('Mesa ratona',(0.48,0.32,0.18),'y'); madera('Mueble TV',(0.45,0.30,0.17),'y')
    madera('Cama base madera',(0.50,0.33,0.18),'y'); madera('Puerta madera',(0.58,0.39,0.21),'z'); madera('Marco puerta',(0.45,0.29,0.15),'z'); madera('Placard',(0.72,0.60,0.44),'z',None,0.5)
    madera('Silla madera',(0.30,0.20,0.12),'z'); madera('Banqueta asiento madera',(0.62,0.43,0.24),'x'); madera('Clavaderas madera',(0.62,0.45,0.26),'x')
    moteado('Muro revoque blanco',(0.86,0.85,0.82),18,0.03,0.9); moteado('Terreno pasto',(0.16,0.27,0.07),1.2,0.35,1.0); moteado('Alfombra',(0.74,0.70,0.62),60,0.10,1.0)
    moteado('Sillon tapizado',(0.58,0.56,0.51),90,0.08,1.0); moteado('Mesada bano',(0.52,0.52,0.50),3.0,0.12,0.45); moteado('Piso ducha',(0.45,0.45,0.44),3.0,0.12,0.5)
    vidrio('Vidrio',(0.96,0.98,0.97)); vidrio('Vidrio mampara',(0.93,0.97,0.96))
    lc=D.materials['Luz calida']; nt,b=principled(lc); b.inputs['Base Color'].default_value=(1,0.85,0.65,1); b.inputs['Emission Color'].default_value=(1,0.72,0.42,1); b.inputs['Emission Strength'].default_value=12
    if D.objects.get('Sol'): D.objects.remove(D.objects['Sol'],do_unlink=True)
    # ----- luces interiores y camaras nuevas
    col_l=D.collections.get('Luces') or D.collections.new('Luces')
    if col_l.name not in s.collection.children: s.collection.children.link(col_l)
    luz('Luz bano',(10.9,1.0,2.60),55,0.35); luz('Luz hall',(10.1,2.0,2.60),25,0.3); luz('Luz dormitorio',(11.2,3.9,2.75),45,0.5); luz('Luz pasillo',(8.4,2.0,2.70),25,0.4)
    camara('Cam pasillo',(6.5,2.02,F+1.55),(10.6,2.05,F+1.15),18); camara('Cam dormitorio al patio',(12.35,5.0,F+1.55),(9.9,3.6,F+0.9),16)
    camara('Cam bano toallero',(10.0,0.75,F+1.55),(11.9,1.9,F+1.0),15); camara('Cam contrafrente',(4.5,14.5,2.4),(6.4,3.0,1.4),26)
    apuntar(D.objects['Cam bano'],(9.95,1.25,F+1.55),(12.5,0.7,F+1.0)); D.objects['Cam bano'].data.lens=14
    bpy.ops.wm.save_as_mainfile(filepath="/home/fede/Casa Campito/casa_3d_render.blend"); print('OBJ armado')
    raise SystemExit
# ----- arreglos (siempre): terreno hasta el horizonte e hilada revocada
tr=D.objects['Terreno']; tr.dimensions=(900,900,tr.dimensions.z)
for o in D.collections['Estructura (SketchUp)'].objects:
    for sl in o.material_slots:
        if sl.material and sl.material.name.startswith('Brick'): sl.material=D.materials['Muro revoque blanco']
# ----- cielo y motor (siempre)
w=D.worlds.get('Cielo') or D.worlds.new('Cielo'); s.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
o=nt.nodes.new('ShaderNodeOutputWorld'); bg=nt.nodes.new('ShaderNodeBackground'); sk=nt.nodes.new('ShaderNodeTexSky'); sk.sky_type='MULTIPLE_SCATTERING'
sk.sun_elevation=math.radians(48); sk.sun_rotation=math.radians(float(args[3]) if len(args)>3 else -45); sk.sun_intensity=1.0
nt.links.new(sk.outputs[0],bg.inputs[0]); nt.links.new(bg.outputs[0],o.inputs[0]); bg.inputs['Strength'].default_value=0.08
s.render.engine='CYCLES'; cp=bpy.context.preferences.addons['cycles'].preferences; cp.compute_device_type='OPTIX'; cp.get_devices()
for d in cp.devices: d.use=(d.type=='OPTIX')
print('OBJ dispositivos',[(d.name,d.use) for d in cp.devices])
c=s.cycles; c.device='GPU'; c.use_denoising=True; c.max_bounces=8; c.diffuse_bounces=5; c.glossy_bounces=4; c.transmission_bounces=8; c.transparent_max_bounces=16; c.sample_clamp_indirect=6
try: c.denoiser='OPTIX'
except Exception as ex: print('OBJ denoiser',ex)
final=(modo=='final'); c.samples={'final':320,'rapido':64,'prueba':40}.get(modo,64); c.use_adaptive_sampling=True
c.adaptive_threshold=0.01 if final else 0.08; s.render.use_persistent_data=True
if modo=='eevee':
    s.render.engine='BLENDER_EEVEE'; ee=s.eevee; ee.taa_render_samples=48
    for k,v in (('use_raytracing',True),('use_shadows',True),('use_gtao',True)):
        if hasattr(ee,k): setattr(ee,k,v)
s.render.resolution_x,s.render.resolution_y=(900,562) if modo=='prueba' else (1800,1125); s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=93
try: s.view_settings.look='AgX - Medium High Contrast'
except Exception: pass
V={ '01_frente':('Cam frente',-0.3),'02_noroeste':('Cam noroeste',-0.3),'03_contrafrente':('Cam contrafrente',-0.3),'04_este':('Cam este',-0.3),'05_patio':('Cam patio',0.6),
    '06_cocina_barra':('Cam barra',2.6),'07_estar_desde_comedor':('Cam estar',2.6),'08_living':('Cam living',2.6),'09_comedor':('Cam comedor',2.6),'10_pasillo':('Cam pasillo',1.3),
    '11_dormitorio':('Cam dormitorio',0.6),'12_dormitorio_al_patio':('Cam dormitorio al patio',0.6),'13_bano':('Cam bano',0.2),'14_bano_toallero':('Cam bano toallero',0.2)}
for k,(cam,ex) in V.items():
    if vistas and not any(k.startswith(v) for v in vistas): continue
    t0=time.time(); s.camera=D.objects[cam]; s.view_settings.exposure=ex; s.render.filepath=f'{out}/{k}.jpg'; bpy.ops.render.render(write_still=True); print('OBJ render',k,'%.1f s'%(time.time()-t0))
if final: bpy.ops.wm.save_mainfile()
