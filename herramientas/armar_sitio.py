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
BLEND = RAIZ / 'estudio_alero.blend'          # maqueta vigente (la arma herramientas/estudio_alero.py); antes casa_3d_render.blend, del 3/12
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
        v = '?v=' + __import__('hashlib').md5(f.read_bytes()).hexdigest()[:8]      # que el navegador no muestre la imagen vieja del mismo nombre
        out.append({'img': 'img/' + nombre + v, 'mini': 'img/m_' + nombre + v, 'w': w, 'h': h,
                    'titulo': titulos.get(clave, f'Versión {i}'), 'fecha': fecha_git(f.relative_to(RAIZ))})
    return out

if SOLO_DIBUJOS:
    renders, ia, portada = previo['renders'], previo['ia'], previo['portada']
else:
    principal = RAIZ / cfg.get('renders_principal', 'renders')          # el juego de renders más nuevo va arriba en la página
    if not principal.exists(): principal = RAIZ / 'renders'
    renders = galeria(sorted(principal.glob('*.jpg')), 'render', cfg.get('renders', {}))
    cia = RAIZ / cfg.get('ia_principal', 'renders/ia')                  # las de IA más nuevas (solo las que respetan el diseño)
    ia = galeria(sorted(p for p in cia.glob('*') if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp')), 'ia', cfg.get('renders', {}) if cia != RAIZ / 'renders' / 'ia' else {})
    portada = None
# portada: siempre de la última tanda de renders con IA (renders/ia/<fecha>/), la vista de sitio.json "portada_vista" (o la primera)
_tandas = sorted(d for d in (RAIZ / 'renders' / 'ia').iterdir() if d.is_dir() and re.match(r'\d{4}-\d{2}-\d{2}$', d.name)) if (RAIZ / 'renders' / 'ia').exists() else []
_fotos = sorted(f for f in _tandas[-1].iterdir() if f.suffix.lower() in ('.jpg', '.jpeg', '.png')) if _tandas else []
_port = next((f for f in _fotos if f.stem == cfg.get('portada_vista')), _fotos[0] if _fotos else None)
if _port is None and cfg.get('portada') and (RAIZ / cfg['portada']).exists(): _port = RAIZ / cfg['portada']
if not SOLO_DIBUJOS and _port:
    imagen(_port, DOCS / 'img' / 'portada.jpg', 2200, 88); portada = 'img/portada.jpg?v=' + __import__('hashlib').md5(_port.read_bytes()).hexdigest()[:8]
    print('portada:', _port.relative_to(RAIZ))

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

# ---------- láminas (laminas/*.pdf -> SVG para ampliar sin perder nitidez + miniatura PNG + el PDF para bajar)
sys.path.insert(0, str(RAIZ / 'herramientas'))
from hojas import LAMINAS as _LAM
TITULOS = {n: t for n, t, _ in _LAM}
ARREGLO = {'FUNDACION': 'FUNDACIÓN', 'PILOTIN': 'PILOTÍN', 'COMPUTO': 'CÓMPUTO', 'MAMPOSTERIA': 'MAMPOSTERÍA'}
def titulo_lindo(t):
    for k, v in ARREGLO.items(): t = re.sub(rf'\b{k}\b', v, t)
    return t.capitalize()
laminas = []
LDIR = DOCS / 'laminas'; LDIR.mkdir(parents=True, exist_ok=True)
for n in sorted(TITULOS, key=lambda n: (n[0] != 'A', int(n[1:]))):
    pdf = RAIZ / 'laminas' / f'{n}.pdf'
    if not pdf.exists(): print('falta la lámina', n); continue
    v = int(pdf.stat().st_mtime)
    svg, mini, copia = LDIR / f'{n}.svg', LDIR / f'm_{n}.png', LDIR / f'{n}.pdf'
    if not svg.exists() or svg.stat().st_mtime < pdf.stat().st_mtime:      # solo las que cambiaron
        sh('pdftocairo', '-svg', str(pdf), str(svg))
        sh('pdftocairo', '-png', '-singlefile', '-scale-to', '900', str(pdf), str(mini.with_suffix('')))
        copia.write_bytes(pdf.read_bytes())
    mm = re.search(r'width="([\d.]+)(?:pt)?" height="([\d.]+)', svg.read_text()[:600])
    laminas.append({'n': n, 'titulo': f'{n} · {titulo_lindo(TITULOS[n])}', 'img': f'laminas/{n}.svg', 'mini': f'laminas/m_{n}.png',
                    'pdf': f'laminas/{n}.pdf', 'grupo': 'Arquitectura' if n[0] == 'A' else 'Estructura', 'v': v,
                    'w': round(float(mm.group(1))) if mm else 1190, 'h': round(float(mm.group(2))) if mm else 842,
                    'fecha': fecha_git(pdf.relative_to(RAIZ)), 'sin_subir': sin_subir(pdf.relative_to(RAIZ))})
juegos = []
for f, t in (('casa_campito_laminas_A3.pdf', 'Juego completo en A3'), ('a4/casa_campito_laminas_A4.pdf', 'Juego completo en A4')):
    if (RAIZ / 'laminas' / f).exists():
        (LDIR / Path(f).name).write_bytes((RAIZ / 'laminas' / f).read_bytes()); juegos.append({'titulo': t, 'pdf': 'laminas/' + Path(f).name})

# ---------- modelo 3D
glb = DOCS / 'modelo' / 'casa.glb'
if '--sin-3d' not in sys.argv and not SOLO_DIBUJOS and BLEND.exists():
    glb.parent.mkdir(parents=True, exist_ok=True)
    r = sh('blender', '-b', str(BLEND), '--python', str(RAIZ / 'herramientas' / 'exportar_glb.py'), '--', str(glb))
    if 'GLB ' not in r.stdout: print('no se pudo exportar el modelo', r.stdout[-400:], r.stderr[-400:])
modelo = {'glb': 'modelo/casa.glb?v=' + __import__('hashlib').md5(glb.read_bytes()).hexdigest()[:8] if glb.exists() else '', 'kb': round(glb.stat().st_size / 1024), 'origen': BLEND.name,
          'fecha': fecha_git(BLEND.name)} if glb.exists() else None

# ---------- línea de tiempo: juegos de renders, fotos y videos de la obra y cambios del repositorio, todo por fecha
def primera_fecha(ruta):
    f = git('log', '--diff-filter=A', '--format=%aI', '--', str(ruta)).strip().splitlines()
    return f[-1] if f else fecha_git(ruta)
linea = []
EXT_IMG = ('.jpg', '.jpeg', '.png', '.webp')
for k, jr in enumerate(cfg.get('linea_renders', [])):
    carpeta = RAIZ / jr['carpeta']
    if not carpeta.exists(): continue
    fotos = sorted(p for p in carpeta.iterdir() if p.suffix.lower() in EXT_IMG)
    if not fotos: continue
    clave = re.sub(r'\W+', '_', jr['carpeta'])
    medios = []
    for i, f in enumerate(fotos, 1):
        if SOLO_DIBUJOS: break
        nombre = f'linea/{clave}_{i:02d}.jpg'
        w, h = imagen(f, DOCS / 'img' / nombre, 1800); imagen(f, DOCS / 'img' / nombre.replace('linea/', 'linea/m_'), 420, 78)
        medios.append({'img': 'img/' + nombre, 'mini': 'img/' + nombre.replace('linea/', 'linea/m_'), 'w': w, 'h': h,
                       'titulo': cfg.get('renders', {}).get(f.stem, f.stem.replace('_', ' ')), 'fecha': jr.get('fecha') or primera_fecha(carpeta.relative_to(RAIZ))})
    linea.append({'tipo': 'ia' if 'ia' in jr['carpeta'].split('/') else 'renders', 'fecha': jr.get('fecha') or primera_fecha(carpeta.relative_to(RAIZ)),
                  'titulo': jr['titulo'], 'texto': jr.get('texto', ''), 'medios': medios})
# obra: fotos y videos de avances/ (la fecha sale del nombre de WhatsApp; los videos van sin audio y achicados)
OBRA = RAIZ / cfg.get('obra', {}).get('carpeta', 'avances')
por_dia = {}
if OBRA.exists() and not SOLO_DIBUJOS:
    (DOCS / 'obra').mkdir(parents=True, exist_ok=True)
    for f in sorted(OBRA.iterdir()):
        m = re.search(r'(\d{4}-\d{2}-\d{2}) at (\d{2})\.(\d{2})\.(\d{2})', f.name)
        cuando = f'{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}-03:00' if m else datetime.datetime.fromtimestamp(f.stat().st_mtime).astimezone().isoformat(timespec='seconds')
        base = 'obra_' + re.sub(r'\W+', '_', f.stem).strip('_').lower()
        titulo = cfg.get('obra', {}).get('titulos', {}).get(f.stem, 'Foto de obra' if f.suffix.lower() in EXT_IMG else 'Video de obra')
        if f.suffix.lower() in EXT_IMG:
            w, h = imagen(f, DOCS / 'obra' / f'{base}.jpg', 1800); imagen(f, DOCS / 'obra' / f'm_{base}.jpg', 420, 78)   # al volver a guardar se pierden los datos EXIF
            item = {'img': f'obra/{base}.jpg', 'mini': f'obra/m_{base}.jpg', 'w': w, 'h': h, 'titulo': titulo, 'fecha': cuando}
        elif f.suffix.lower() in ('.mp4', '.mov'):
            vid, pos = DOCS / 'obra' / f'{base}.mp4', DOCS / 'obra' / f'{base}.jpg'
            if not vid.exists() or vid.stat().st_mtime < f.stat().st_mtime:
                sh('ffmpeg', '-v', 'error', '-y', '-i', str(f), '-an', '-vf', 'scale=-2:640', '-c:v', 'libx264', '-crf', '30', '-preset', 'slow', '-movflags', '+faststart', str(vid))
                sh('ffmpeg', '-v', 'error', '-y', '-ss', '1', '-i', str(f), '-frames:v', '1', '-vf', 'scale=-2:640', str(pos))
            item = {'video': f'obra/{base}.mp4', 'mini': f'obra/{base}.jpg', 'titulo': titulo, 'fecha': cuando}
        else: continue
        por_dia.setdefault(cuando[:10], []).append(item)
for dia, items in por_dia.items():
    n_f, n_v = sum('img' in i for i in items), sum('video' in i for i in items)
    partes = [f'{n_f} foto' + ('s' if n_f != 1 else '')] * bool(n_f) + [f'{n_v} video' + ('s' if n_v != 1 else '')] * bool(n_v)
    linea.append({'tipo': 'obra', 'fecha': max(i['fecha'] for i in items), 'titulo': 'Avance de obra', 'texto': ' y '.join(partes) + '.', 'medios': items})
if SOLO_DIBUJOS: linea = previo.get('linea', [])

# ---------- gastos: compras/gastos.csv (fecha;concepto;tipo;pesos;dolares;nota), pasado de la planilla a mano
gastos = []
_g = RAIZ / 'compras' / 'gastos.csv'
if _g.exists():
    import csv
    for f in csv.DictReader(_g.open(encoding='utf-8'), delimiter=';'):
        gastos.append({'fecha': f['fecha'], 'concepto': f['concepto'], 'tipo': f['tipo'], 'pesos': float(f['pesos'] or 0), 'dolares': float(f['dolares'] or 0), 'nota': f.get('nota', '')})
    gastos.sort(key=lambda g: g['fecha'])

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
if not SOLO_DIBUJOS or not previo.get('linea'):
    linea += [{'tipo': 'cambio', 'fecha': c['fecha'], 'titulo': c['asunto'], 'texto': c['detalle'], 'autor': c['autor'], 'id': c['id'], 'areas': c['areas'], 'archivos': c['archivos']} for c in commits]
linea.sort(key=lambda e: e['fecha'], reverse=True)

datos = {'titulo': cfg['titulo'], 'bajada': cfg['bajada'], 'portada': portada, 'ficha': cfg.get('ficha', []), 'estado': cfg.get('estado', []),
         'temas_abiertos': cfg.get('temas_abiertos', []), 'renders': renders, 'ia': ia, 'dibujos': dibujos, 'laminas': laminas, 'juegos': juegos, 'modelo': modelo,
         'gastos': gastos, 'commits': commits, 'linea': linea, 'autores': sorted(autores.items(), key=lambda x: -x[1]), 'repo': repo, 'rama': rama,
         'generado': datetime.datetime.now().astimezone().isoformat(timespec='seconds')}
(DOCS / 'datos.js').write_text('window.DATOS = ' + json.dumps(datos, ensure_ascii=False, indent=1) + ';\n')
(DOCS / '.nojekyll').write_text('')
print(f"sitio armado: {len(renders)} renders, {len(laminas)} láminas, {len(ia)} con IA, {len(dibujos)} dibujos, {len(commits)} cambios, modelo {'sí' if modelo else 'no'}")
