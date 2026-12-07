#!/usr/bin/env python3
"""Sirve docs/ y lo regenera solo cuando cambia algo del proyecto (modo en vivo).

Vigila los DWG que figuran en sitio.json, la carpeta renders/, el modelo de Blender y el
propio sitio.json. Cuando guardás en CADCraft, el dibujo de la página se rehace en un par
de segundos y el navegador se recarga solo. Lo lanza ver_sitio.sh."""
import json, subprocess, sys, threading, time, socket
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / 'docs'
estado = {'version': 0, 'ultimo': ''}

def fuentes():
    """{ruta: tipo} de lo que hay que vigilar; se relee porque sitio.json puede cambiar."""
    f = {RAIZ / 'sitio.json': 'todo'}
    try:
        for d in json.loads((RAIZ / 'sitio.json').read_text()).get('dibujos', []): f[RAIZ / d['archivo']] = 'dibujos'
    except Exception:
        pass
    for p in (RAIZ / 'renders').rglob('*'):
        if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'): f[p] = 'todo'
    f[RAIZ / 'casa_3d_render.blend'] = 'modelo'
    return f

def foto():
    out = {}
    for p, tipo in fuentes().items():
        try: s = p.stat(); out[p] = (tipo, s.st_mtime_ns, s.st_size)
        except OSError: pass
    return out

def armar(tipos):
    args = ['--solo-dibujos'] if tipos == {'dibujos'} else ([] if 'modelo' in tipos else ['--sin-3d'])
    r = subprocess.run([sys.executable, str(RAIZ / 'herramientas' / 'armar_sitio.py'), *args], cwd=RAIZ, capture_output=True, text=True)
    print(time.strftime('%H:%M:%S'), (r.stdout.strip().splitlines() or ['(sin salida)'])[-1], flush=True)
    if r.returncode: print(r.stderr[-600:], flush=True)
    estado['version'] += 1

def vigilar():
    antes = foto()
    while True:
        time.sleep(0.7)
        ahora = foto()
        if ahora == antes: continue
        # esperar a que el programa termine de escribir (dos lecturas iguales seguidas)
        while True:
            time.sleep(0.6); otra = foto()
            if otra == ahora: break
            ahora = otra
        cambiados = {p for p in set(antes) | set(ahora) if antes.get(p) != ahora.get(p)}
        tipos = {(ahora.get(p) or antes.get(p))[0] for p in cambiados}
        print(time.strftime('%H:%M:%S'), 'cambió', ', '.join(sorted(p.name for p in cambiados)), flush=True)
        armar(tipos)
        antes = foto()

class Pagina(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split('?')[0] == '/version':
            cuerpo = json.dumps({'version': estado['version']}).encode()
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(cuerpo))); self.end_headers(); self.wfile.write(cuerpo); return
        super().do_GET()
    def end_headers(self):
        if not self.path.startswith('/vendor/'): self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def log_message(self, *a): pass

def puerto_libre():
    for p in range(8930, 8990):
        s = socket.socket()
        try: s.bind(('127.0.0.1', p)); return p
        except OSError: pass
        finally: s.close()
    raise SystemExit('no hay puertos libres entre 8930 y 8989')

if __name__ == '__main__':
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else puerto_libre()
    threading.Thread(target=vigilar, daemon=True).start()
    print(f'Sitio en http://localhost:{puerto}/  (en vivo: se actualiza solo al guardar; Ctrl+C para cerrar)', flush=True)
    try: ThreadingHTTPServer(('127.0.0.1', puerto), partial(Pagina, directory=str(DOCS))).serve_forever()
    except KeyboardInterrupt: pass
