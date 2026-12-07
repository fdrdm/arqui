#!/usr/bin/env python3
"""Imagen fotorrealista a partir de un render de la maqueta: FLUX 3 Image Klein en modo edición.

Hermano de `generar_imagen_ia.py` (Qwen-Image-2.1): usa su misma forma de arrancar y cerrar el ComfyUI del
sistema (/opt/comfyui 0.45.0, nodos nativos) y su mismo chequeo de la placa 1. El flujo es el de las plantillas
oficiales `flux3_klein[_base]_int8_i2i/mi2i.json` sin el mejorador de prompt (que pide otro modelo de 9B).

Modelos (en "/run/media/fede/Datos SSD/comfyui/models", de black-forest-labs/flux-3-image-klein-comfy):
    diffusion_models/flux3-image-klein-int8-convrot.safetensors        "klein": destilado, 16 pasos, sin CFG
    diffusion_models/flux3-image-klein-base-int8-convrot.safetensors   "base": 50 pasos, CFG 4
    text_encoders/qwen3vl_4b_int8_convrot.safetensors
    vae/flux2-vae.safetensors

Placas: por defecto todo en la placa 0 (el modelo entra; ComfyUI turna codificador de texto y difusión).
Con --placas auto o 0,1 se usa además la placa 1 si Loop Studio no la necesita (mismo criterio que el otro script).

Uso (con cualquier python 3, no necesita paquetes):

    python3 herramientas/generar_imagen_flux.py renders/estudio/profundidad/cam_frente_render.png
    python3 herramientas/generar_imagen_flux.py cam_frente_render.png --modelo base --semilla 1 2
    python3 herramientas/generar_imagen_flux.py cam_frente_render.png --profundidad cam_frente_profundidad_8bit.png
    python3 herramientas/generar_imagen_flux.py cam_frente_render.png --ancho 1920 --alto 1200

Opciones:
    --prompt TEXTO       instrucción de edición en inglés; las imágenes se nombran "the first image", "the second image"
    --modelo klein|base  klein = 16 pasos sin CFG (por defecto); base = 50 pasos con CFG 4
    --semilla N [N ...]  una imagen por semilla (por defecto 1)
    --pasos N            por defecto 16 (klein) o 50 (base)
    --cfg X              por defecto 1 (klein) o 4 (base)
    --negativo TEXTO     qué evitar; solo actúa con cfg mayor que 1, es decir, con base
    --alfa X             corrimiento de tiempos de la plantilla (por defecto 16)
    --ancho N --alto N   tamaño de salida, múltiplos de 16; por defecto el del render
    --mp-referencia X    megapíxeles a los que se lleva cada referencia (por defecto 1, como la plantilla)
    --profundidad MAPA   mapa de profundidad de la misma vista como segunda referencia; uno por render
    --salida CARPETA     por defecto la carpeta del render
    --etiqueta TEXTO     se agrega al nombre, para distinguir variantes
    --placas 0|auto|0,1  por defecto 0
    --url URL            ComfyUI a usar (por defecto http://127.0.0.1:8199)
    --dejar-abierto      no cerrar el ComfyUI que arrancó este script

Salida: <vista>_flux3klein[base][_prof][_<etiqueta>]_s<semilla>.png junto al render.
"""
import argparse
import json
import math
import os
import re
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_imagen_ia as ia  # noqa: E402

MODELOS = {
    'klein': 'flux3-image-klein-int8-convrot.safetensors',
    'base': 'flux3-image-klein-base-int8-convrot.safetensors',
}
TEXTO = 'qwen3vl_4b_int8_convrot.safetensors'
VAE = 'flux2-vae.safetensors'
# Texto corto de edición: en las pruebas (2026-12-07) respetó el canto del techo en la vista de frente en 4 de 6
# intentos con klein; una descripción larga de la casa (como la del script de Qwen) hizo aparecer un faldón de chapa en 6 de 6.
PROMPT = (
    'Make the first image a real photograph, changing only the materials and the surroundings and keeping every '
    'outline, edge and opening exactly where it is. The thin light-grey band along the top of the building is the '
    'edge of a corrugated galvanized steel roof seen exactly edge-on, at its own height: keep it as that same thin band with the '
    'sky directly above it, and do not show any roof surface above it. Under it, keep the dark timber rafters of '
    'the eave exactly as they are. Walls: clean white lime stucco down to the grass, no base band. Windows: '
    'slender black steel frames with small divided glass panes reflecting the sky. Ground: green natural pasture '
    'of the Argentine pampa, flat horizon, distant eucalyptus trees, clear sky with thin clouds. Unretouched '
    'architectural photograph, 35 mm lens, f/8, late-afternoon sun, muted true-to-life colours.'
)
# Solo actúa con el modelo base (CFG 4). Sin él, base puso una chapa enorme flotando en el cielo en la vista de frente.
NEGATIVO = ('roof surface seen from above, sloping roof plane, hip roof, gable roof, canopy, awning, corrugated sheet in '
            'the sky, object in the foreground, plinth, base band, pavement, 3D render, illustration')
CON_PROFUNDIDAD = ('The second image is a depth map of the same view (lighter is closer): use it only to keep the exact '
                   'geometry and outlines of the first image, and never show it in the result.')


def argumentos():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('render', nargs='+')
    p.add_argument('--prompt', default=PROMPT)
    p.add_argument('--modelo', choices=sorted(MODELOS), default='klein')
    p.add_argument('--semilla', type=int, nargs='+', default=[1])
    p.add_argument('--pasos', type=int)
    p.add_argument('--cfg', type=float)
    p.add_argument('--negativo', default=NEGATIVO)
    p.add_argument('--alfa', type=float, default=16.0)
    p.add_argument('--ancho', type=int)
    p.add_argument('--alto', type=int)
    p.add_argument('--mp-referencia', type=float, default=1.0)
    p.add_argument('--profundidad', nargs='+')
    p.add_argument('--salida')
    p.add_argument('--etiqueta', default='')
    p.add_argument('--placas', choices=['auto', '0', '0,1'], default='0')
    p.add_argument('--url', default='http://127.0.0.1:8199')
    p.add_argument('--dejar-abierto', action='store_true')
    a = p.parse_args()
    if a.profundidad and len(a.profundidad) != len(a.render):
        p.error('--profundidad necesita un mapa por render, en el mismo orden')
    if bool(a.ancho) != bool(a.alto):
        p.error('--ancho y --alto van juntos')
    if a.pasos is None:
        a.pasos = 16 if a.modelo == 'klein' else 20      # medido en la vista noroeste con profundidad: 20 pasos 101 s, 28 pasos 137 s, 50 pasos unos 230 s; a la vista 20 y 28 salen iguales
    if a.cfg is None:
        a.cfg = 1.0 if a.modelo == 'klein' else 4.0
    return a


def medida_png(ruta):
    with open(ruta, 'rb') as f:
        cabecera = f.read(24)
    if cabecera[:8] != b'\x89PNG\r\n\x1a\n':
        sys.exit(f'{ruta} no es un PNG; pasar --ancho y --alto')
    return struct.unpack('>II', cabecera[16:24])


def flujo(a, render, profundidad, semilla, ancho, alto, dos_placas):
    corrimiento = math.log(a.alfa)
    g = {
        'modelo': {'class_type': 'UNETLoader', 'inputs': {'unet_name': MODELOS[a.modelo], 'weight_dtype': 'default'}},
        'texto': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': TEXTO, 'type': 'flux3', 'device': 'default'}},
        'vae': {'class_type': 'VAELoader', 'inputs': {'vae_name': VAE}},
        'render': {'class_type': 'LoadImage', 'inputs': {'image': render}},
    }
    modelo, texto, vae = ['modelo', 0], ['texto', 0], ['vae', 0]
    if dos_placas:
        g['modelo_en_1'] = {'class_type': 'SelectModelDevice', 'inputs': {'model': modelo, 'device': 'gpu:1'}}
        g['texto_en_0'] = {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': texto, 'device': 'gpu:0'}}
        g['vae_en_1'] = {'class_type': 'SelectVAEDevice', 'inputs': {'vae': vae, 'device': 'gpu:1'}}
        modelo, texto, vae = ['modelo_en_1', 0], ['texto_en_0', 0], ['vae_en_1', 0]
    g['tiempos'] = {'class_type': 'ModelSamplingFlux', 'inputs': {
        'model': modelo, 'max_shift': corrimiento, 'base_shift': corrimiento, 'width': 1024, 'height': 1024}}
    pedido = a.prompt
    if profundidad and 'second image' not in pedido:
        pedido += ' ' + CON_PROFUNDIDAD
    g['pedido'] = {'class_type': 'CLIPTextEncode', 'inputs': {'clip': texto, 'text': pedido}}
    g['evitar'] = {'class_type': 'CLIPTextEncode', 'inputs': {'clip': texto, 'text': a.negativo if a.cfg > 1 else ''}}
    referencias = {'positive': ['pedido', 0], 'negative': ['evitar', 0], 'vae': vae, 'resolution': 'resize',
                   'resolution.megapixels': a.mp_referencia, 'images.image0': ['render', 0]}
    if profundidad:
        g['profundidad'] = {'class_type': 'LoadImage', 'inputs': {'image': profundidad}}
        referencias['images.image1'] = ['profundidad', 0]
    g['referencias'] = {'class_type': 'ReferenceMultiLatent', 'inputs': referencias}
    g['lienzo'] = {'class_type': 'EmptyFlux2LatentImage', 'inputs': {'width': ancho, 'height': alto, 'batch_size': 1}}
    g['generar'] = {'class_type': 'KSampler', 'inputs': {
        'model': ['tiempos', 0], 'positive': ['referencias', 0], 'negative': ['referencias', 1],
        'latent_image': ['lienzo', 0], 'seed': semilla, 'steps': a.pasos, 'cfg': a.cfg,
        'sampler_name': 'euler', 'scheduler': 'simple', 'denoise': 1.0}}
    g['imagen'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['generar', 0], 'vae': vae}}
    g['guardar'] = {'class_type': 'SaveImage', 'inputs': {'images': ['imagen', 0], 'filename_prefix': 'imagen_ia/flux3'}}
    return g


def main():
    a = argumentos()
    renders = [os.path.abspath(r) for r in a.render]
    mapas = [os.path.abspath(m) for m in a.profundidad] if a.profundidad else [None] * len(renders)
    for ruta in renders + [m for m in mapas if m]:
        if not os.path.isfile(ruta):
            sys.exit(f'No existe {ruta}')
    necesarios = (('diffusion_models', MODELOS[a.modelo]), ('text_encoders', TEXTO), ('vae', VAE))
    for carpeta, archivo in necesarios:
        if not os.path.exists(os.path.join(ia.BASE, 'models', carpeta, archivo)):
            sys.exit(f'Falta {carpeta}/{archivo} en {ia.BASE}/models (¿está montado el disco "Datos SSD"?)')

    url = a.url.rstrip('/')
    proceso = None
    if ia.responde(url):
        dos_placas = len(json.loads(ia.pedir(url + '/system_stats')).get('devices', [])) > 1
        print(f'[flux3] uso el ComfyUI que ya está en {url}', flush=True)
    else:
        dos_placas = False
        if a.placas != '0':
            dos_placas, motivo = ia.placa1_libre()
            if not dos_placas:
                if a.placas == '0,1':
                    sys.exit(f'La placa 1 no está libre ({motivo}); probar más tarde o usar --placas 0')
                print(f'[flux3] placa 1 ocupada ({motivo}): todo en la placa 0', flush=True)
        proceso = ia.arrancar(url, '0,1' if dos_placas else '0', necesarios)
    variante = ('base' if a.modelo == 'base' else '') + ('_prof' if a.profundidad else '') + (f'_{a.etiqueta}' if a.etiqueta else '')
    subidas = []
    try:
        for render, mapa in zip(renders, mapas):
            salida = a.salida or os.path.dirname(render)
            os.makedirs(salida, exist_ok=True)
            nombre = re.sub(r'_render$', '', os.path.splitext(os.path.basename(render))[0])
            ancho, alto = (a.ancho, a.alto) if a.ancho else medida_png(render)
            ancho, alto = ancho // 16 * 16, alto // 16 * 16
            en_comfy = ia.subir(url, render)
            subidas.append(en_comfy)
            mapa_en_comfy = ia.subir(url, mapa) if mapa else None
            if mapa_en_comfy:
                subidas.append(mapa_en_comfy)
            for semilla in a.semilla:
                destino = os.path.join(salida, f'{nombre}_flux3klein{variante}_s{semilla}.png')
                segundos, pico = ia.generar(url, flujo(a, en_comfy, mapa_en_comfy, semilla, ancho, alto, dos_placas), destino)
                print(f'[flux3] {a.modelo} {ancho}x{alto}: {segundos:.0f} s (pico {pico}) -> {destino}', flush=True)
    except RuntimeError as e:
        sys.exit(str(e))
    finally:
        for nombre in subidas:      # las copias de los renders en la carpeta input de ComfyUI no hacen falta
            copia = os.path.join(ia.BASE, 'input', nombre)
            if os.path.isfile(copia):
                os.remove(copia)
        if proceso and not a.dejar_abierto:
            proceso.terminate()
            try:
                proceso.wait(30)
            except Exception:
                proceso.kill()
                proceso.wait()
            time.sleep(2)
            print(f'[flux3] ComfyUI cerrado ({ia.memoria_placas()})', flush=True)
        elif proceso:
            print(f'[flux3] ComfyUI sigue abierto en {url} (pid {proceso.pid}); cerrarlo con: kill {proceso.pid}', flush=True)


if __name__ == '__main__':
    main()
