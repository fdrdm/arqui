#!/usr/bin/env python3
"""Imagen fotorrealista a partir de un render de la maqueta: Qwen-Image-2.1 en modo edición.

El modelo recibe el render volumétrico como imagen de entrada (`<image1>`) y una instrucción, y devuelve
la misma vista "fotografiada": conserva encuadre, volúmenes y aberturas mucho mejor que un ControlNet
de profundidad/bordes, porque ve el render entero (colores incluidos) y no solo un mapa.

Usa el ComfyUI del sistema (/opt/comfyui, 0.45.0, nodos nativos, ningún custom node) con los modelos del
disco externo (`--base-directory "/run/media/fede/Datos SSD/comfyui"`). Si no hay un ComfyUI respondiendo
en --url, lo arranca, genera y lo cierra al terminar (solo ese proceso).

Placas (dos RTX 3060 de 12 GB, orden PCI_BUS_ID):
    - placa 0 (escritorio): se usa siempre.
    - placa 1 (Loop Studio): solo si está libre, es decir, `~/whisptest/cola_pendiente.pkl` no tiene
      trabajos y ningún proceso ajeno tiene memoria de verdad en ella (se ignoran los contextos en reposo
      de menos de 300 MiB, como el del contenedor audiocpp2). Entonces el codificador de texto va a la
      placa 0 y el modelo de difusión + VAE a la placa 1, y nada se descarga entre imágenes.
    - si la placa 1 está ocupada (o con --placas 0) todo corre en la placa 0 y ComfyUI va turnando los modelos.

Uso (con cualquier python 3, no necesita paquetes):

    python3 herramientas/generar_imagen_ia.py renders/estudio/profundidad/cam_frente_render.png
    python3 herramientas/generar_imagen_ia.py render1.png render2.png --modelo base --semilla 1 2 3
    python3 herramientas/generar_imagen_ia.py cam_frente_render.png --profundidad cam_frente_profundidad_8bit.png

Lo que mejor anduvo en las pruebas (2026-12-07): --modelo base --cfg 3 con --profundidad (unos 2,5 min por
imagen con las dos placas); para probar rápido, turbo con --profundidad (unos 25 s). Sin el mapa de
profundidad, en la vista de frente el modelo muestra el faldón del techo aunque el render solo tenga el canto.

Opciones:
    --prompt TEXTO       instrucción de edición (en inglés rinde mejor); por defecto, la casa en la pampa
    --modelo turbo|base  turbo = 8 pasos (rápido, por defecto); base = 25 pasos (más lento)
    --semilla N [N ...]  una imagen por semilla (por defecto 1)
    --pasos N            solo para --modelo base (por defecto 25)
    --cfg X              por defecto 1 (lo oficial); más de 1 usa --negativo y tarda el doble
    --negativo TEXTO     qué evitar (solo actúa con --cfg mayor que 1)
    --resolucion N       lado del cuadrado equivalente; 0 = tamaño del render (por defecto 0); hasta 2048
    --profundidad MAPA   mapa de profundidad de la misma vista, se pasa como segunda referencia (<image2>);
                         con varios renders, uno por render y en el mismo orden
    --salida CARPETA     por defecto la carpeta del render
    --nombre BASE        por defecto el nombre del render sin "_render" (solo con un render)
    --etiqueta TEXTO     se agrega al nombre, para distinguir variantes
    --placas auto|0|0,1  por defecto auto (ver arriba)
    --url URL            ComfyUI a usar (por defecto http://127.0.0.1:8199)
    --dejar-abierto      no cerrar el ComfyUI que arrancó este script

Salida: <nombre>_qwen21<modelo>[_<etiqueta>]_s<semilla>.png junto al render.
"""
import argparse
import json
import os
import pickletools
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

COMFY = '/opt/comfyui'
BASE = '/run/media/fede/Datos SSD/comfyui'
COLA_LOOP_STUDIO = os.path.expanduser('~/whisptest/cola_pendiente.pkl')
REPOSO_MIB = 300            # un proceso ajeno con menos que esto en la placa 1 es solo un contexto en reposo
MODELOS = {
    'turbo': 'qwen_image_2.1_turbo_int8_convrot.safetensors',
    'base': 'qwen_image_2.1_int8_convrot.safetensors',
}
TEXTO = 'qwen3vl_8b_int8_convrot.safetensors'
VAE = 'qwen_image_2.1_vae_bf16.safetensors'
SIGMAS_TURBO = '1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0'   # los 8 pasos de la plantilla oficial
PROMPT = (
    'Turn the untextured 3D massing model in <image1> into a realistic architectural photograph of the same '
    'built house, taken from exactly the same camera position. Keep the building geometry, proportions, '
    'framing and perspective unchanged: every window and door stays in the same place with the same size and '
    'the same number of panes, blank walls stay blank, and nothing is added (no extra doors, windows, porches, '
    'chimneys, gutters, steps or paths). '
    'The house is a small single-storey house on the flat Argentine pampa. Walls: smooth white stucco from the '
    'ground to the roof, with no exposed brick, no plinth and no base band of a different colour. Roof: a '
    'single-pitch (mono-slope) roof of corrugated galvanized steel sheet with a very low slope, almost flat. '
    'Keep the roof outline exactly as in the model: where the model shows only a thin roof edge, show only the '
    'thin edge of the corrugated sheets and do not reveal the top surface of the roof; it is not a gable or '
    'hip roof and has no ridge. Wide overhanging eaves with exposed dark-stained '
    'wooden rafters at regular 60 cm spacing, exactly where the model shows them. Windows and doors: slender '
    'black steel frames with small divided glass panes, with soft reflections in the glass. '
    'Surroundings: mown green grass right up to the walls, a flat horizon with a distant line of eucalyptus '
    'trees, warm golden late-afternoon sunlight raking across the walls with soft long shadows, clear sky. '
    'Photograph for an architecture magazine, full-frame camera, 35 mm lens, natural colours, fine real-world '
    'texture in the stucco, timber, steel and grass.'
)
CON_PROFUNDIDAD = ('<image2> is the depth map of the same view (lighter is closer); use it only as a guide to keep the exact '
                   'geometry and outlines of <image1>, never show it in the result.')
NEGATIVO = ('hip roof, gable roof, tiled roof, roof ridge, plinth, base band, exposed brick, extra doors, extra windows, '
            'porch, deck, path, people, cars, text, watermark, illustration, 3D render, cartoon')


def argumentos():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('render', nargs='+')
    p.add_argument('--prompt', default=PROMPT)
    p.add_argument('--modelo', choices=sorted(MODELOS), default='turbo')
    p.add_argument('--semilla', type=int, nargs='+', default=[1])
    p.add_argument('--pasos', type=int, default=25)
    p.add_argument('--cfg', type=float, default=1.0)
    p.add_argument('--negativo', default=NEGATIVO)
    p.add_argument('--resolucion', type=int, default=0)
    p.add_argument('--profundidad', nargs='+')
    p.add_argument('--salida')
    p.add_argument('--nombre')
    p.add_argument('--etiqueta', default='')
    p.add_argument('--placas', choices=['auto', '0', '0,1'], default='auto')
    p.add_argument('--url', default='http://127.0.0.1:8199')
    p.add_argument('--dejar-abierto', action='store_true')
    a = p.parse_args()
    if a.profundidad and len(a.profundidad) != len(a.render):
        p.error('--profundidad necesita un mapa por render, en el mismo orden')
    if a.nombre and len(a.render) > 1:
        p.error('--nombre solo sirve con un render')
    return a


def pedir(url, datos=None, cabeceras=None, espera=30):
    with urllib.request.urlopen(urllib.request.Request(url, data=datos, headers=cabeceras or {}), timeout=espera) as r:
        return r.read()


def responde(url):
    try:
        pedir(url + '/system_stats', espera=3)
        return True
    except (urllib.error.URLError, OSError):
        return False


def nvidia(consulta):
    r = subprocess.run(['nvidia-smi', f'--query-{consulta}', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True, env=dict(os.environ, CUDA_DEVICE_ORDER='PCI_BUS_ID'))
    return [[c.strip() for c in linea.split(',')] for linea in r.stdout.splitlines() if linea.strip()]


def placa1_libre():
    """(libre, motivo). La placa 1 es de Loop Studio: solo se toma prestada si no tiene nada pendiente ni cargado."""
    if os.path.exists(COLA_LOOP_STUDIO):
        try:
            with open(COLA_LOOP_STUDIO, 'rb') as f:   # se mira sin deserializar: una cola vacía no tiene más que el contenedor vacío
                vacia = all(op.name in ('PROTO', 'FRAME', 'EMPTY_LIST', 'EMPTY_TUPLE', 'EMPTY_DICT', 'MEMOIZE',
                                        'BINPUT', 'MARK', 'LIST', 'STOP') for op, _, _ in pickletools.genops(f))
        except Exception:
            vacia = False
        if not vacia:
            return False, 'Loop Studio tiene trabajos en cola'
    placas = {uuid_: indice for indice, uuid_ in nvidia('gpu=index,uuid')}
    if '1' not in placas.values():
        return False, 'no hay placa 1'
    for pid, uuid_, memoria in nvidia('compute-apps=pid,gpu_uuid,used_memory'):
        if placas.get(uuid_) == '1' and memoria.isdigit() and int(memoria) >= REPOSO_MIB:
            return False, f'el proceso {pid} tiene {memoria} MiB en la placa 1'
    return True, 'libre'


def memoria_placas():
    return ', '.join(f'placa {i}: {usada} MiB' for i, usada in nvidia('gpu=index,memory.used'))


def arrancar(url, placas, necesarios=(('text_encoders', TEXTO), ('vae', VAE))):
    for carpeta, archivo in necesarios:
        if not os.path.exists(os.path.join(BASE, 'models', carpeta, archivo)):
            sys.exit(f'Falta {carpeta}/{archivo} en {BASE}/models (¿está montado el disco "Datos SSD"?)')
    u = urllib.parse.urlparse(url)
    entorno = dict(os.environ, CUDA_DEVICE_ORDER='PCI_BUS_ID', CUDA_VISIBLE_DEVICES=placas)
    registro = open('/tmp/comfyui_imagen_ia.log', 'w')
    proceso = subprocess.Popen(
        [os.path.join(COMFY, 'venv', 'bin', 'python'), os.path.join(COMFY, 'main.py'),
         '--base-directory', BASE, '--listen', u.hostname, '--port', str(u.port), '--disable-auto-launch'],
        env=entorno, stdout=registro, stderr=subprocess.STDOUT, cwd=BASE)
    print(f'[qwen21] arrancando ComfyUI en placa(s) {placas} (pid {proceso.pid}, registro en {registro.name})...', flush=True)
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
    nombre = 'imagen_ia_' + os.path.basename(ruta)
    with open(ruta, 'rb') as f:
        contenido = f.read()
    cuerpo = (f'--{borde}\r\nContent-Disposition: form-data; name="image"; filename="{nombre}"\r\n'
              'Content-Type: image/png\r\n\r\n').encode() + contenido + (
              f'\r\n--{borde}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{borde}--\r\n').encode()
    r = json.loads(pedir(url + '/upload/image', cuerpo, {'Content-Type': f'multipart/form-data; boundary={borde}'}))
    return os.path.join(r.get('subfolder', ''), r['name'])


def flujo(a, render, profundidad, semilla, dos_placas):
    """El de las plantillas oficiales image_qwen_image_2_1[_turbo]_image_edit, sin el mejorador de prompt."""
    g = {
        'modelo': {'class_type': 'UNETLoader', 'inputs': {'unet_name': MODELOS[a.modelo], 'weight_dtype': 'default'}},
        'texto': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': TEXTO, 'type': 'qwen_image', 'device': 'default'}},
        'vae': {'class_type': 'VAELoader', 'inputs': {'vae_name': VAE}},
        'render': {'class_type': 'LoadImage', 'inputs': {'image': render}},
    }
    modelo, texto, vae = ['modelo', 0], ['texto', 0], ['vae', 0]
    if dos_placas:      # nodos nativos de ComfyUI 0.45: texto en la placa 0, difusión y VAE en la 1
        g['modelo_en_1'] = {'class_type': 'SelectModelDevice', 'inputs': {'model': modelo, 'device': 'gpu:1'}}
        g['texto_en_0'] = {'class_type': 'SelectCLIPDevice', 'inputs': {'clip': texto, 'device': 'gpu:0'}}
        g['vae_en_1'] = {'class_type': 'SelectVAEDevice', 'inputs': {'vae': vae, 'device': 'gpu:1'}}
        modelo, texto, vae = ['modelo_en_1', 0], ['texto_en_0', 0], ['vae_en_1', 0]
    g['con_cache'] = {'class_type': 'QwenImage21Cache', 'inputs': {'model': modelo, 'device': 'auto', 'dtype': 'default'}}
    imagenes = {'images.image_1': ['render', 0]}
    if profundidad:
        g['profundidad'] = {'class_type': 'LoadImage', 'inputs': {'image': profundidad}}
        imagenes['images.image_2'] = ['profundidad', 0]
    pedido = a.prompt
    if profundidad and '<image2>' not in pedido:
        pedido += ' ' + CON_PROFUNDIDAD
    g['pedido'] = {'class_type': 'TextEncodeQwenImage21', 'inputs': dict(
        imagenes, clip=texto, vae=vae, prompt=pedido, negative_prompt=a.negativo if a.cfg > 1 else '',
        resolution=a.resolucion)}
    if a.modelo == 'turbo':
        g['ruido'] = {'class_type': 'RandomNoise', 'inputs': {'noise_seed': semilla}}
        g['sigmas'] = {'class_type': 'ManualSigmas', 'inputs': {'sigmas': SIGMAS_TURBO}}
        g['metodo'] = {'class_type': 'KSamplerSelect', 'inputs': {'sampler_name': 'euler'}}
        g['guia'] = {'class_type': 'CFGGuider', 'inputs': {
            'model': ['con_cache', 0], 'positive': ['pedido', 0], 'negative': ['pedido', 1], 'cfg': a.cfg}}
        g['generar'] = {'class_type': 'SamplerCustomAdvanced', 'inputs': {
            'noise': ['ruido', 0], 'guider': ['guia', 0], 'sampler': ['metodo', 0], 'sigmas': ['sigmas', 0],
            'latent_image': ['pedido', 2]}}
    else:
        g['generar'] = {'class_type': 'KSampler', 'inputs': {
            'model': ['con_cache', 0], 'positive': ['pedido', 0], 'negative': ['pedido', 1],
            'latent_image': ['pedido', 2], 'seed': semilla, 'steps': a.pasos, 'cfg': a.cfg,
            'sampler_name': 'euler', 'scheduler': 'simple', 'denoise': 1.0}}
    g['imagen'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['generar', 0], 'vae': vae}}
    g['guardar'] = {'class_type': 'SaveImage', 'inputs': {'images': ['imagen', 0], 'filename_prefix': 'imagen_ia/qwen21'}}
    return g


def generar(url, grafo, destino):
    try:
        r = json.loads(pedir(url + '/prompt', json.dumps({'prompt': grafo, 'client_id': 'generar_imagen_ia'}).encode(),
                             {'Content-Type': 'application/json'}))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'ComfyUI rechazó el flujo: {e.read().decode()[:2000]}')
    pid = r['prompt_id']
    inicio = time.time()
    pico = {}
    while True:
        time.sleep(1)
        for i, usada in nvidia('gpu=index,memory.used'):
            pico[i] = max(pico.get(i, 0), int(usada))
        h = json.loads(pedir(f'{url}/history/{pid}')).get(pid)
        if not h:
            continue
        estado = h.get('status', {})
        if estado.get('status_str') == 'error':
            raise RuntimeError('ComfyUI falló: ' + json.dumps(estado.get('messages', [])[-1:], ensure_ascii=False)[:3000])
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
    return time.time() - inicio, ', '.join(f'placa {i}: {m} MiB' for i, m in sorted(pico.items()))


def main():
    a = argumentos()
    renders = [os.path.abspath(r) for r in a.render]
    mapas = [os.path.abspath(m) for m in a.profundidad] if a.profundidad else [None] * len(renders)
    for ruta in renders + [m for m in mapas if m]:
        if not os.path.isfile(ruta):
            sys.exit(f'No existe {ruta}')
    if not os.path.exists(os.path.join(BASE, 'models', 'diffusion_models', MODELOS[a.modelo])):
        sys.exit(f'Falta diffusion_models/{MODELOS[a.modelo]} en {BASE}/models (¿está montado el disco "Datos SSD"?)')

    url = a.url.rstrip('/')
    proceso = None
    if responde(url):
        dos_placas = len(json.loads(pedir(url + '/system_stats')).get('devices', [])) > 1
        print(f'[qwen21] uso el ComfyUI que ya está en {url}', flush=True)
    else:
        if a.placas == '0':
            dos_placas = False
        else:
            dos_placas, motivo = placa1_libre()
            if not dos_placas:
                if a.placas == '0,1':
                    sys.exit(f'La placa 1 no está libre ({motivo}); probar más tarde o usar --placas 0')
                print(f'[qwen21] placa 1 ocupada ({motivo}): todo en la placa 0, más lento', flush=True)
        proceso = arrancar(url, '0,1' if dos_placas else '0')
    etiqueta = f'_{a.etiqueta}' if a.etiqueta else ''
    try:
        for render, mapa in zip(renders, mapas):
            salida = a.salida or os.path.dirname(render)
            os.makedirs(salida, exist_ok=True)
            nombre = a.nombre or re.sub(r'_render$', '', os.path.splitext(os.path.basename(render))[0])
            en_comfy = subir(url, render)
            mapa_en_comfy = subir(url, mapa) if mapa else None
            for semilla in a.semilla:
                destino = os.path.join(salida, f'{nombre}_qwen21{a.modelo}{etiqueta}_s{semilla}.png')
                segundos, pico = generar(url, flujo(a, en_comfy, mapa_en_comfy, semilla, dos_placas), destino)
                print(f'[qwen21] {segundos:.0f} s (pico {pico}) -> {destino}', flush=True)
    except RuntimeError as e:
        sys.exit(str(e))
    finally:
        if proceso and not a.dejar_abierto:
            proceso.terminate()
            try:
                proceso.wait(30)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.wait()
            time.sleep(2)
            print(f'[qwen21] ComfyUI cerrado ({memoria_placas()})', flush=True)
        elif proceso:
            print(f'[qwen21] ComfyUI sigue abierto en {url} (pid {proceso.pid}); cerrarlo con: kill {proceso.pid}', flush=True)


if __name__ == '__main__':
    main()
