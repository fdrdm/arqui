#!/usr/bin/env python3
"""Imagen realista a partir de un mapa de profundidad: Z-Image Turbo + Fun ControlNet Union 2.1 (lite).

Usa el ComfyUI del sistema (paquete `comfyui`, /opt/comfyui) con los modelos del disco externo
(`--base-directory "/run/media/fede/Datos SSD/comfyui"`). Si no hay un ComfyUI respondiendo en --url,
lo arranca solo en la placa 0, genera y lo cierra al terminar (solo ese proceso).

Uso (con cualquier python 3, no necesita paquetes):

    python3 herramientas/generar_con_profundidad.py \
        renders/estudio/profundidad/cam_frente_profundidad_8bit.png \
        --prompt "casa pequeña de una planta en el campo..." --fuerza 0.6 0.8 1.0

Opciones:
    --prompt TEXTO      descripción (por defecto, la casa en la pampa)
    --fuerza F [F ...]  fuerza del control; una imagen por valor (por defecto 0.8)
    --fin P             fracción de los pasos en que actúa el control, 0..1 (por defecto 1.0)
    --semilla N         por defecto 1
    --pasos N           por defecto 8 (el control lite está destilado para 8)
    --ancho / --alto    por defecto el tamaño del mapa, redondeado a múltiplo de 16
    --salida CARPETA    por defecto la carpeta del mapa
    --nombre BASE       por defecto el nombre del mapa sin "_profundidad..."
    --url URL           ComfyUI a usar (por defecto http://127.0.0.1:8199)
    --dejar-abierto     no cerrar el ComfyUI que arrancó este script (para hacer muchas seguidas)

Usar el mapa `_8bit.png` (LoadImage de ComfyUI lee mal los PNG de 16 bits).
Salida: <nombre>_zimage_f<fuerza>_s<semilla>.png
"""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

COMFY = '/opt/comfyui'
BASE = '/run/media/fede/Datos SSD/comfyui'
MODELO = 'z_image_turbo_bf16.safetensors'
TEXTO = 'qwen_3_4b.safetensors'
VAE = 'ae.safetensors'
CONTROL = 'Z-Image-Turbo-Fun-Controlnet-Union-2.1-lite-2602-8steps.safetensors'
PROMPT = ('Fotografía de arquitectura de una casa pequeña de una sola planta en el campo pampeano argentino. '
          'Muros de ladrillo revocado blanco, techo de chapa de poca pendiente con un alero ancho de tirantes '
          'de madera a la vista, ventanas verticales angostas, una galería de entrada. Pasto alrededor, '
          'horizonte llano, cielo despejado, luz cálida de la tarde. Foto realista, lente de 35 mm.')


def argumentos():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('profundidad')
    p.add_argument('--prompt', default=PROMPT)
    p.add_argument('--fuerza', type=float, nargs='+', default=[0.8])
    p.add_argument('--fin', type=float, default=1.0)
    p.add_argument('--semilla', type=int, default=1)
    p.add_argument('--pasos', type=int, default=8)
    p.add_argument('--ancho', type=int)
    p.add_argument('--alto', type=int)
    p.add_argument('--salida')
    p.add_argument('--nombre')
    p.add_argument('--url', default='http://127.0.0.1:8199')
    p.add_argument('--dejar-abierto', action='store_true')
    return p.parse_args()


def pedir(url, datos=None, cabeceras=None, espera=30):
    with urllib.request.urlopen(urllib.request.Request(url, data=datos, headers=cabeceras or {}), timeout=espera) as r:
        return r.read()


def responde(url):
    try:
        pedir(url + '/system_stats', espera=3)
        return True
    except (urllib.error.URLError, OSError):
        return False


def arrancar(url):
    """Arranca el ComfyUI del sistema solo en la placa 0. Devuelve el proceso."""
    for falta in (os.path.join(BASE, 'models', 'diffusion_models', MODELO),
                  os.path.join(BASE, 'models', 'model_patches', CONTROL)):
        if not os.path.exists(falta):
            sys.exit(f'Falta {falta} (¿está montado el disco "Datos SSD"?)')
    u = urllib.parse.urlparse(url)
    entorno = dict(os.environ, CUDA_DEVICE_ORDER='PCI_BUS_ID', CUDA_VISIBLE_DEVICES='0')
    registro = open('/tmp/comfyui_profundidad.log', 'w')
    proceso = subprocess.Popen(
        [os.path.join(COMFY, 'venv', 'bin', 'python'), os.path.join(COMFY, 'main.py'),
         '--base-directory', BASE, '--listen', u.hostname, '--port', str(u.port), '--disable-auto-launch'],
        env=entorno, stdout=registro, stderr=subprocess.STDOUT, cwd=BASE)
    print(f'[zimage] arrancando ComfyUI (pid {proceso.pid}, registro en {registro.name})...', flush=True)
    for _ in range(180):
        if proceso.poll() is not None:
            sys.exit(f'ComfyUI terminó solo al arrancar; ver {registro.name}')
        if responde(url):
            return proceso
        time.sleep(1)
    proceso.terminate()
    sys.exit(f'ComfyUI no respondió en 3 minutos; ver {registro.name}')


def subir(url, ruta):
    """Sube la imagen a la carpeta input de ComfyUI y devuelve el nombre con que quedó."""
    borde = uuid.uuid4().hex
    nombre = 'profundidad_' + os.path.basename(ruta)
    with open(ruta, 'rb') as f:
        contenido = f.read()
    cuerpo = (f'--{borde}\r\nContent-Disposition: form-data; name="image"; filename="{nombre}"\r\n'
              'Content-Type: image/png\r\n\r\n').encode() + contenido + (
              f'\r\n--{borde}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{borde}--\r\n').encode()
    r = json.loads(pedir(url + '/upload/image', cuerpo, {'Content-Type': f'multipart/form-data; boundary={borde}'}))
    return os.path.join(r.get('subfolder', ''), r['name'])


def flujo(imagen, prompt, fuerza, fin, semilla, pasos, ancho, alto):
    """El de la plantilla oficial image_z_image_turbo_fun_union_controlnet, con el mapa ya hecho."""
    g = {
        'modelo': {'class_type': 'UNETLoader', 'inputs': {'unet_name': MODELO, 'weight_dtype': 'default'}},
        'texto': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': TEXTO, 'type': 'lumina2', 'device': 'default'}},
        'vae': {'class_type': 'VAELoader', 'inputs': {'vae_name': VAE}},
        'control': {'class_type': 'ModelPatchLoader', 'inputs': {'name': CONTROL}},
        'mapa': {'class_type': 'LoadImage', 'inputs': {'image': imagen}},
        'mapa_a_medida': {'class_type': 'ImageScale', 'inputs': {
            'image': ['mapa', 0], 'upscale_method': 'lanczos', 'width': ancho, 'height': alto, 'crop': 'center'}},
        'con_control': {'class_type': 'ZImageFunControlnet', 'inputs': {
            'model': ['modelo', 0], 'model_patch': ['control', 0], 'vae': ['vae', 0],
            'image': ['mapa_a_medida', 0], 'strength': fuerza, 'start_percent': 0.0, 'end_percent': fin}},
        'muestreo': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['con_control', 0], 'shift': 3.0}},
        'positivo': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['texto', 0], 'text': prompt}},
        'negativo': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['positivo', 0]}},
        'latente': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': ancho, 'height': alto, 'batch_size': 1}},
        'generar': {'class_type': 'KSampler', 'inputs': {
            'model': ['muestreo', 0], 'positive': ['positivo', 0], 'negative': ['negativo', 0],
            'latent_image': ['latente', 0], 'seed': semilla, 'steps': pasos, 'cfg': 1.0,
            'sampler_name': 'res_multistep', 'scheduler': 'simple', 'denoise': 1.0}},
        'imagen': {'class_type': 'VAEDecode', 'inputs': {'samples': ['generar', 0], 'vae': ['vae', 0]}},
        'guardar': {'class_type': 'SaveImage', 'inputs': {'images': ['imagen', 0], 'filename_prefix': 'profundidad/zimage'}},
    }
    if os.environ.get('BORDES'):      # BORDES=1: la imagen de entrada es un render y el control son sus bordes (Canny), para que se lean parteluces y tirantes
        g['bordes'] = {'class_type': 'Canny', 'inputs': {'image': ['mapa_a_medida', 0], 'low_threshold': 0.08, 'high_threshold': 0.25}}
        g['con_control']['inputs']['image'] = ['bordes', 0]
    return g



def generar(url, grafo, destino):
    try:
        r = json.loads(pedir(url + '/prompt', json.dumps({'prompt': grafo, 'client_id': 'generar_con_profundidad'}).encode(),
                             {'Content-Type': 'application/json'}))
    except urllib.error.HTTPError as e:
        sys.exit(f'ComfyUI rechazó el flujo: {e.read().decode()[:2000]}')
    pid = r['prompt_id']
    inicio = time.time()
    while True:
        time.sleep(1)
        h = json.loads(pedir(f'{url}/history/{pid}')).get(pid)
        if not h:
            continue
        estado = h.get('status', {})
        if estado.get('status_str') == 'error':
            sys.exit('ComfyUI falló: ' + json.dumps(estado.get('messages', [])[-1:], ensure_ascii=False)[:3000])
        if estado.get('completed'):
            break
    hecho = h['outputs']['guardar']['images'][0]
    datos = pedir(url + '/view?' + urllib.parse.urlencode(
        {'filename': hecho['filename'], 'subfolder': hecho['subfolder'], 'type': hecho['type']}), espera=120)
    with open(destino, 'wb') as f:
        f.write(datos)
    copia = os.path.join(BASE, 'output', hecho['subfolder'], hecho['filename'])
    if os.path.isfile(copia):  # la copia que deja SaveImage en el disco externo no hace falta
        os.remove(copia)
    return time.time() - inicio


def main():
    a = argumentos()
    mapa = os.path.abspath(a.profundidad)
    with open(mapa, 'rb') as f:
        cabecera = f.read(26)
    if cabecera[:8] != b'\x89PNG\r\n\x1a\n':
        sys.exit('El mapa de profundidad tiene que ser un PNG')
    ancho, alto, bits = struct.unpack('>IIB', cabecera[16:25])
    if bits == 16:
        print('[zimage] OJO: PNG de 16 bits; ComfyUI lo lee mal, mejor el _8bit.png', flush=True)
    ancho = (a.ancho or ancho) // 16 * 16
    alto = (a.alto or alto) // 16 * 16
    salida = a.salida or os.path.dirname(mapa)
    os.makedirs(salida, exist_ok=True)
    nombre = a.nombre or re.sub(r'_profundidad(_8bit)?$', '', os.path.splitext(os.path.basename(mapa))[0])

    url = a.url.rstrip('/')
    proceso = None if responde(url) else arrancar(url)
    try:
        imagen = subir(url, mapa)
        for fuerza in a.fuerza:
            destino = os.path.join(salida, f'{nombre}_zimage_f{fuerza:.2f}_s{a.semilla}.png')
            segundos = generar(url, flujo(imagen, a.prompt, fuerza, a.fin, a.semilla, a.pasos, ancho, alto), destino)
            print(f'[zimage] fuerza {fuerza:.2f}: {segundos:.0f} s -> {destino}', flush=True)
    finally:
        if proceso and not a.dejar_abierto:
            proceso.terminate()
            try:
                proceso.wait(20)
            except subprocess.TimeoutExpired:
                proceso.kill()
            print('[zimage] ComfyUI cerrado', flush=True)
        elif proceso:
            print(f'[zimage] ComfyUI sigue abierto en {url} (pid {proceso.pid}); cerrarlo con: kill {proceso.pid}', flush=True)


if __name__ == '__main__':
    main()
