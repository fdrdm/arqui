"""Mapa de profundidad (y normales) de una cámara de estudio_alero.blend, para ControlNet depth.

Uso (desde la carpeta del proyecto):

    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 \
    blender -b --python herramientas/exportar_profundidad.py -- \
        --camara 'Cam esquina afuera' --salida renders/estudio/profundidad --normales

Opciones (todas después del `--`):
    --camara NOMBRE     cámara del .blend (por defecto la activa); `--camara todas` las hace todas;
                        `--listar` solo muestra los nombres
    --salida CARPETA    por defecto renders/estudio/profundidad
    --blend ARCHIVO     por defecto estudio_alero.blend en la raíz del proyecto
    --normales          guarda también el pase de normales (espacio de cámara, como ControlNet normal)
    --motor cycles|eevee   por defecto cycles, 1 muestra, solo en la placa de CUDA_VISIBLE_DEVICES (la 0 si no
                        se indica). eevee no se probó: elige la placa por OpenGL/Vulkan, no por esa variable
    --ancho / --alto    tamaño final; por defecto el del .blend
    --escala N          renderiza N veces más grande y promedia (suaviza bordes); por defecto 2
    --modo inversa|lineal  inversa = 1/distancia, lo que dan MiDaS / Depth Anything (por defecto)
    --recorte P         percentil que se descarta en cada extremo al normalizar; por defecto 0.5

Salida, con el nombre de la cámara en minúsculas (`cam_esquina_afuera_...`):
    ..._profundidad.png        gris de 16 bits, cerca = blanco, cielo = negro
    ..._profundidad_8bit.png   lo mismo en RGB de 8 bits (ComfyUI `LoadImage` lee mal los PNG de 16 bits)
    ..._normales.png           RGB de 16 bits: R = derecha, G = arriba, B = hacia la cámara

No guarda ni modifica el .blend. Blender 5.x (el compositor se arma con `scene.compositing_node_group`).
"""
import argparse
import os
import re
import struct
import subprocess
import sys
import tempfile
import zlib

# La placa 1 es de otro servicio: si nadie eligió placa, se usa la 0 (ver preparar_motor).
os.environ.setdefault('CUDA_DEVICE_ORDER', 'PCI_BUS_ID')
os.environ.setdefault('CUDA_VISIBLE_DEVICES', '0')

import bpy
import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def argumentos():
    p = argparse.ArgumentParser(prog='exportar_profundidad.py')
    p.add_argument('--camara')
    p.add_argument('--listar', action='store_true')
    p.add_argument('--salida', default=os.path.join(RAIZ, 'renders', 'estudio', 'profundidad'))
    p.add_argument('--blend', default=os.path.join(RAIZ, 'estudio_alero.blend'))
    p.add_argument('--normales', action='store_true')
    p.add_argument('--motor', choices=('cycles', 'eevee'), default='cycles')
    p.add_argument('--ancho', type=int)
    p.add_argument('--alto', type=int)
    p.add_argument('--escala', type=int, default=2)
    p.add_argument('--modo', choices=('inversa', 'lineal'), default='inversa')
    p.add_argument('--recorte', type=float, default=0.5)
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def guardar_png(ruta, a, bits=16):
    """a: (alto, ancho) o (alto, ancho, 3) en 0..1, fila 0 arriba."""
    a = np.clip(a, 0.0, 1.0)
    if a.ndim == 2:
        a = a[:, :, None]
    alto, ancho, canales = a.shape
    maximo = (1 << bits) - 1
    datos = np.rint(a * maximo).astype('>u2' if bits == 16 else 'u1')
    filas = np.concatenate([np.zeros((alto, 1), 'u1'), datos.view('u1').reshape(alto, -1)], axis=1)

    def trozo(tipo, contenido):
        return struct.pack('>I', len(contenido)) + tipo + contenido + struct.pack('>I', zlib.crc32(tipo + contenido))

    cabecera = struct.pack('>IIBBBBB', ancho, alto, bits, 0 if canales == 1 else 2, 0, 0, 0)
    with open(ruta, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + trozo(b'IHDR', cabecera) + trozo(b'IDAT', zlib.compress(filas.tobytes(), 6)) + trozo(b'IEND', b''))


def achicar(a, n):
    if n == 1:
        return a
    alto, ancho = a.shape[0] // n, a.shape[1] // n
    return a[:alto * n, :ancho * n].reshape(alto, n, ancho, n, -1).mean(axis=(1, 3)).reshape((alto, ancho) + a.shape[2:])


def preparar_motor(escena, motor):
    if motor == 'eevee':
        escena.render.engine = 'BLENDER_EEVEE'
        escena.eevee.taa_render_samples = 1
        return 'Eevee'
    escena.render.engine = 'CYCLES'
    c = escena.cycles
    c.samples = 1
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.max_bounces = 0
    # Blender lista las dos placas aunque CUDA_VISIBLE_DEVICES diga otra cosa (medido en 5.2.2),
    # así que la placa se elige por su dirección PCI, que es parte del id del dispositivo de Cycles.
    pci = direccion_pci(os.environ['CUDA_VISIBLE_DEVICES'].split(',')[0])
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for tipo in ('OPTIX', 'CUDA'):
        if not pci:
            break
        try:
            prefs.compute_device_type = tipo
            prefs.refresh_devices()
        except Exception:
            continue
        if any(d.type == tipo and pci in d.id for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == tipo and pci in d.id
            c.device = 'GPU'
            return f"Cycles {tipo}: " + ', '.join(d.id for d in prefs.devices if d.use)
    c.device = 'CPU'
    return 'Cycles CPU (no se pudo identificar la placa permitida)'


def direccion_pci(indice):
    """'0' -> '0000:01:00', como aparece en los ids de Cycles. '' si no se puede saber."""
    try:
        txt = subprocess.run(['nvidia-smi', '--query-gpu=index,pci.bus_id', '--format=csv,noheader'],
                             capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ''
    for linea in txt.splitlines():
        i, _, bus = linea.partition(',')
        if i.strip() == indice.strip():
            return bus.strip()[-12:-2].lower()      # 00000000:01:00.0 -> 0000:01:00
    return ''


def armar_compositor(escena):
    """Compositor mínimo: el pase elegido va directo a la salida del render."""
    arbol = bpy.data.node_groups.new('Exportar profundidad', 'CompositorNodeTree')
    arbol.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    capas = arbol.nodes.new('CompositorNodeRLayers')
    capas.scene = escena
    salida = arbol.nodes.new('NodeGroupOutput')
    escena.compositing_node_group = arbol
    escena.render.use_compositing = True
    escena.render.use_sequencer = False

    def conectar(pase):
        for enlace in list(arbol.links):
            arbol.links.remove(enlace)
        arbol.links.new(capas.outputs[pase], salida.inputs[0])
    return conectar


def renderizar(escena, ruta):
    escena.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(ruta)
    img.colorspace_settings.name = 'Non-Color'
    ancho, alto = img.size
    a = np.empty(ancho * alto * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(alto, ancho, 4)[::-1, :, :3].astype(np.float64)   # fila 0 arriba


def normalizar(z, cam, modo, recorte):
    """Devuelve (mapa 0..1 con cerca = 1, cerca en m, lejos en m). El fondo queda en 0."""
    fondo = ~np.isfinite(z) | (z >= cam.data.clip_end * 0.99) | (z <= 0)
    if fondo.all():
        raise SystemExit('La cámara no ve ninguna geometría.')
    cerca, lejos = np.percentile(z[~fondo], [recorte, 100 - recorte])
    lejos = max(lejos, cerca + 1e-6)
    zc = np.clip(np.where(fondo, lejos, z), cerca, lejos)
    if modo == 'inversa':
        v = (1 / zc - 1 / lejos) / (1 / cerca - 1 / lejos)
    else:
        v = (lejos - zc) / (lejos - cerca)
    # el punto visible más lejano queda apenas sobre el negro, para que no se confunda con el cielo
    return np.where(fondo, 0.0, 0.04 + 0.96 * v), cerca, lejos, fondo


def exportar(escena, cam, a, conectar, tmp):
    escena.camera = cam
    nombre = re.sub(r'[^a-z0-9]+', '_', cam.name.lower()).strip('_')
    z = renderizar(escena, os.path.join(tmp, nombre + '_z.exr'))[:, :, 0]
    mapa, cerca, lejos, fondo = normalizar(z, cam, a.modo, a.recorte)
    mapa = achicar(mapa, a.escala)
    hechos = [os.path.join(a.salida, nombre + '_profundidad.png'), os.path.join(a.salida, nombre + '_profundidad_8bit.png')]
    guardar_png(hechos[0], mapa, 16)
    guardar_png(hechos[1], np.repeat(mapa[:, :, None], 3, axis=2), 8)
    if a.normales:
        conectar('Normal')
        n = renderizar(escena, os.path.join(tmp, nombre + '_n.exr'))
        conectar('Depth')
        giro = np.array(cam.matrix_world.to_3x3().inverted())          # mundo -> cámara (X derecha, Y arriba, Z hacia la cámara)
        n = n @ giro.T
        largo = np.linalg.norm(n, axis=2, keepdims=True)
        n = np.where(largo > 1e-6, n / np.maximum(largo, 1e-6), [0.0, 0.0, 1.0])
        n[fondo] = [0.0, 0.0, 1.0]
        n = achicar(n, a.escala)
        hechos.append(os.path.join(a.salida, nombre + '_normales.png'))
        guardar_png(hechos[-1], n * 0.5 + 0.5, 16)
    print(f'[profundidad] {cam.name}: {mapa.shape[1]}x{mapa.shape[0]}, de {cerca:.2f} m a {lejos:.2f} m ({a.modo}), '
          f'fondo {100 * fondo.mean():.0f} %')
    for h in hechos:
        print('[profundidad]   ' + h)


def main():
    a = argumentos()
    a.salida = os.path.abspath(a.salida)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
    escena = bpy.context.scene
    camaras = sorted(o.name for o in bpy.data.objects if o.type == 'CAMERA')
    if a.listar:
        print('[profundidad] cámaras: ' + ', '.join(repr(c) for c in camaras))
        return
    if a.camara == 'todas':
        elegidas = camaras
    else:
        elegidas = [a.camara or (escena.camera.name if escena.camera else '')]
        if elegidas[0] not in camaras:
            raise SystemExit(f'No existe la cámara {elegidas[0]!r}. Hay: ' + ', '.join(repr(c) for c in camaras))
    os.makedirs(a.salida, exist_ok=True)

    print('[profundidad] motor: ' + preparar_motor(escena, a.motor))
    r = escena.render
    r.resolution_x = (a.ancho or r.resolution_x) * a.escala
    r.resolution_y = (a.alto or r.resolution_y) * a.escala
    r.resolution_percentage = 100
    r.film_transparent = False
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '32'
    capa = bpy.context.view_layer
    capa.use_pass_z = True
    capa.use_pass_normal = a.normales
    conectar = armar_compositor(escena)
    conectar('Depth')
    with tempfile.TemporaryDirectory(prefix='profundidad_') as tmp:
        for nombre in elegidas:
            exportar(escena, bpy.data.objects[nombre], a, conectar, tmp)


main()
