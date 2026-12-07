#!/usr/bin/env python3
"""Arma el sitio del proyecto en docs/ a partir de lo que hay en el repositorio.

    python3 herramientas/armar_sitio.py            # todo
    python3 herramientas/armar_sitio.py --sin-3d   # sin volver a exportar el modelo
    python3 herramientas/armar_sitio.py --solo-dibujos   # solo los DWG (lo usa el modo en vivo)

Lee sitio.json (textos, estado, qué dibujos mostrar), copia los renders, exporta los
DWG a imagen con cadcraft-cli, exporta el modelo de Blender a GLB y escribe docs/datos.js
con todo eso más el historial de git (quién hizo qué)."""
import json, subprocess, sys, datetime, re
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / 'docs'
BLEND = RAIZ / 'casa_3d_render.blend'
cfg = json.loads((RAIZ / 'sitio.json').read_text())

def sh(*a, **k):
    return subprocess.run(a, cwd=RAIZ, capture_output=True, text=True, **k)

def git(*a):
    return sh('git', *a).stdout

def sin_subir(ruta):
    """True si el archivo tiene cambios que todavía no están en un commit."""
    return bool(git('status', '--porcelain', '--', str(ruta)).strip())

def fecha_git(ruta):
    f = '' if sin_subir(ruta) else git('log', '-1', '--format=%aI', '--', str(ruta)).strip()
    return f or datetime.datetime.fromtimestamp((RAIZ / ruta).stat().st_mtime).astimezone().isoformat(timespec='seconds')

# --solo-dibujos: rehace solo los dibujos y reutiliza el resto de la última vez (para el modo en vivo)
SOLO_DIBUJOS = '--solo-dibujos' in sys.argv
previo = {}
if SOLO_DIBUJOS and (DOCS / 'datos.js').exists():
    crudo_previo = (DOCS / 'datos.js').read_text()
    previo = json.loads(crudo_previo[crudo_previo.index('{'):crudo_previo.rindex('}') + 1])
SOLO_DIBUJOS = SOLO_DIBUJOS and bool(previo)

def imagen(origen, destino, ancho, calidad=86):
    destino.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(origen).convert('RGB')
    if im.width > ancho:
        im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
    im.save(destino, quality=calidad, optimize=True, progressive=True)
    return im.size

# ---------- renders
def galeria(archivos, carpeta, titulos):
    out = []
    for i, f in enumerate(archivos, 1):
        clave = f.stem
        nombre = f'{carpeta}_{i:02d}.jpg'
        w, h = imagen(f, DOCS / 'img' / nombre, 2000)
        imagen(f, DOCS / 'img' / ('m_' + nombre), 760, 80)
        out.append({'img': 'img/' + nombre, 'mini': 'img/m_' + nombre, 'w': w, 'h': h,
                    'titulo': titulos.get(clave, f'Versión {i}'), 'fecha': fecha_git(f.relative_to(RAIZ))})
    return out

if SOLO_DIBUJOS:
    renders, ia, portada = previo['renders'], previo['ia'], previo['portada']
else:
    renders = galeria(sorted((RAIZ / 'renders').glob('*.jpg')), 'render', cfg.get('renders', {}))
    ia = galeria(sorted(p for p in (RAIZ / 'renders' / 'ia').glob('*') if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp')), 'ia', {})
    portada = None
if not SOLO_DIBUJOS and cfg.get('portada') and (RAIZ / cfg['portada']).exists():
    imagen(RAIZ / cfg['portada'], DOCS / 'img' / 'portada.jpg', 2200, 88); portada = 'img/portada.jpg'

# ---------- dibujos (DWG -> PNG con cadcraft-cli)
dibujos = []
for d in cfg.get('dibujos', []):
    src = RAIZ / d['archivo']
    if not src.exists():
        print('falta', d['archivo']); continue
    nombre = 'dibujo_' + re.sub(r'\W+', '_', src.stem) + '.svg'   # SVG: se puede agrandar sin perder nitidez
    destino = DOCS / 'img' / nombre
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name('_' + nombre)
    cmd = ['cadcraft-cli', 'run', str(src), '--export', str(tmp)]
    if d.get('ventana'):
        cmd.append('--window=' + ','.join(str(v) for v in d['ventana']))
    r = sh(*cmd)
    if not tmp.exists():
        print('no se pudo exportar', d['archivo'], r.stderr[-300:]); continue
    tmp.replace(destino)
    mm = re.search(r'width="([\d.]+)" height="([\d.]+)"', destino.read_text()[:400])
    class im: width, height = (round(float(mm.group(1))), round(float(mm.group(2)))) if mm else (1600, 1000)
    dibujos.append({'img': 'img/' + nombre, 'w': im.width, 'h': im.height, 'titulo': d['titulo'],
                    'archivo': d['archivo'], 'fecha': fecha_git(d['archivo']), 'sin_subir': sin_subir(d['archivo']),
                    'v': int(src.stat().st_mtime)})

# ---------- modelo 3D
glb = DOCS / 'modelo' / 'casa.glb'
if '--sin-3d' not in sys.argv and not SOLO_DIBUJOS and BLEND.exists():
    glb.parent.mkdir(parents=True, exist_ok=True)
    r = sh('blender', '-b', str(BLEND), '--python', str(RAIZ / 'herramientas' / 'exportar_glb.py'), '--', str(glb))
    if 'GLB ' not in r.stdout: print('no se pudo exportar el modelo', r.stdout[-400:], r.stderr[-400:])
modelo = {'glb': 'modelo/casa.glb', 'kb': round(glb.stat().st_size / 1024), 'origen': BLEND.name,
          'fecha': fecha_git(BLEND.name)} if glb.exists() else None

# ---------- historial: quién hizo qué
remoto = git('remote', 'get-url', 'origin').strip()
m = re.search(r'github\.com[:/](.+?)(?:\.git)?$', remoto)
repo = 'https://github.com/' + m.group(1) if m else None
rama = git('rev-parse', '--abbrev-ref', 'HEAD').strip() or 'main'
AREAS = [('renders/', 'renders'), ('docs/', 'sitio'), ('herramientas/', 'sitio'), ('compras/', 'compras'), ('notas/', 'notas'),
         ('Implantacion/', 'implantación'), ('Ideas y Referencias/', 'referencias'), ('pancho/', 'carpeta pancho'), ('dibujos/', 'dibujos')]
def area(ruta):
    for pref, nombre in AREAS:
        if ruta.startswith(pref): return nombre
    ext = ruta.rsplit('.', 1)[-1].lower()
    return {'blend': 'modelo 3D', 'glb': 'modelo 3D', 'dwg': 'dibujos', 'dxf': 'dibujos', 'pdf': 'documentos'}.get(ext, 'otros')
commits = []
for bloque in git('-c', 'core.quotepath=off', 'log', '--name-only', '--format=%x1e%H%x1f%an%x1f%aI%x1f%s%x1f%b%x1f').split('\x1e')[1:]:
    h, autor, fecha, asunto, cuerpo, archivos = bloque.split('\x1f', 5)
    archivos = [a for a in archivos.strip().splitlines() if a]
    areas = {}
    for a in archivos: areas[area(a)] = areas.get(area(a), 0) + 1
    cuerpo = '\n'.join(l for l in cuerpo.strip().splitlines() if not l.lower().startswith('co-authored-by'))
    commits.append({'id': h[:7], 'autor': autor, 'fecha': fecha, 'asunto': asunto, 'detalle': cuerpo.strip(),
                    'archivos': len(archivos), 'areas': sorted(areas.items(), key=lambda x: -x[1])})
autores = {}
for c in commits: autores[c['autor']] = autores.get(c['autor'], 0) + 1

datos = {'titulo': cfg['titulo'], 'bajada': cfg['bajada'], 'portada': portada, 'ficha': cfg.get('ficha', []), 'estado': cfg.get('estado', []),
         'temas_abiertos': cfg.get('temas_abiertos', []), 'renders': renders, 'ia': ia, 'dibujos': dibujos, 'modelo': modelo,
         'commits': commits, 'autores': sorted(autores.items(), key=lambda x: -x[1]), 'repo': repo, 'rama': rama,
         'generado': datetime.datetime.now().astimezone().isoformat(timespec='seconds')}
(DOCS / 'datos.js').write_text('window.DATOS = ' + json.dumps(datos, ensure_ascii=False, indent=1) + ';\n')
(DOCS / '.nojekyll').write_text('')
print(f"sitio armado: {len(renders)} renders, {len(ia)} con IA, {len(dibujos)} dibujos, {len(commits)} cambios, modelo {'sí' if modelo else 'no'}")
