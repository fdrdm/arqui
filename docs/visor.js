// Visor 3D: carga docs/modelo/casa.glb (exportado de Blender por herramientas/exportar_glb.py).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const D = window.DATOS, $ = id => document.getElementById(id);
const caja = $('visor-caja'), lienzo = $('lienzo'), aviso = $('visor-aviso');
const NOMBRES = { 'Estructura (SketchUp)': 'Estructura', 'Entorno': 'Terreno', 'Barra Pato': 'Barra de cocina', 'Muros dormitorio y bano': 'Muros dormitorio y baño',
  'Aberturas dormitorio y bano': 'Aberturas dormitorio y baño', 'Bano': 'Baño', 'Deck expansion noroeste': 'Deck noroeste', 'Cierres hasta el techo': 'Cierres bajo el techo' };
const VISTAS = { 'Cam frente': 'Frente', 'Cam noroeste': 'Noroeste', 'Cam contrafrente': 'Contrafrente', 'Cam este': 'Este', 'Cam patio': 'Patio', 'Cam barra': 'Cocina',
  'Cam estar': 'Estar', 'Cam living': 'Living', 'Cam comedor': 'Comedor', 'Cam pasillo': 'Pasillo', 'Cam dormitorio': 'Dormitorio', 'Cam bano': 'Baño',
  'Cam noreste': 'Noreste', 'Cam costado': 'Este', 'Cam entrada': 'Entrada', 'Cam interior': 'Interior', 'Cam esquina adentro': 'Baño adentro',
  'Vista 05_patio': 'Patio', 'Vista 06_cocina_barra': 'Cocina', 'Vista 08_living': 'Living', 'Vista 09_comedor': 'Comedor', 'Vista 11_dormitorio': 'Dormitorio', 'Vista 13_bano': 'Baño' };

// ── texturas dibujadas en el navegador (el GLB trae solo colores planos): se multiplican por el color de cada material ──
// tam: metros que cubre la imagen; las UV se calculan con las coordenadas del mundo, así el dibujo tiene medida real
function lienzoTex(n, dibujar) { const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); dibujar(g, n); return c; }
const azar = (() => { let x = 12345; return () => (x = (x * 16807) % 2147483647) / 2147483647; })();
function ruido(g, n, min, max, puntos = n * n / 6, r = 1.5) {
  g.fillStyle = '#fff'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < puntos; i++) { const v = Math.round(255 * (min + (max - min) * azar())); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(azar() * n, azar() * n, r, r); }
}
function vetas(g, n, tablas = 0, junta = 0) {           // vetas a lo largo (u), tablas separadas por juntas oscuras
  g.fillStyle = '#e6e6e6'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 70; i++) { const y = azar() * n, v = Math.round(170 + 80 * azar()); g.strokeStyle = `rgba(${v},${v},${v},0.55)`; g.lineWidth = 1 + azar() * 3;
    g.beginPath(); g.moveTo(0, y); for (let x = 0; x <= n; x += 16) g.lineTo(x, y + Math.sin(x / 40 + i) * 2.5); g.stroke(); }
  if (tablas) { g.fillStyle = '#5a5a5a'; for (let k = 0; k < tablas; k++) g.fillRect(0, k * n / tablas, n, junta); }
}
const TEXTURAS = [      // [prefijo del material, metros, dibujo]
  ['Revoque', 1.2, (g, n) => ruido(g, n, 0.93, 1, n * n / 3, 2)],
  ['Hormigon', 1.5, (g, n) => ruido(g, n, 0.72, 1, n * n / 2, 2)],
  ['Pasto', 1.0, (g, n) => { g.fillStyle = '#d8d8d8'; g.fillRect(0, 0, n, n); for (let i = 0; i < 5000; i++) { const v = Math.round(150 + 105 * azar()); g.strokeStyle = `rgb(${v},${v},${v})`; const x = azar() * n, y = azar() * n; g.beginPath(); g.moveTo(x, y); g.lineTo(x + azar() * 3 - 1.5, y - 4 - azar() * 6); g.stroke(); } }],
  ['Piso madera', 1.2, (g, n) => vetas(g, n, 8, 2)],
  ['Deck madera', 1.2, (g, n) => vetas(g, n)],
  ['Machimbre', 1.0, (g, n) => vetas(g, n, 10, 2)],
  ['Fenolico', 1.2, (g, n) => vetas(g, n)],
  ['Mueble madera', 0.8, (g, n) => vetas(g, n)],
  ['Madera', 0.8, (g, n) => vetas(g, n)],
  ['Carpinteria', 0.6, (g, n) => vetas(g, n)],
  ['Chapa', 0.76, (g, n) => { for (let y = 0; y < n; y++) { const v = Math.round(200 + 55 * Math.cos(y / n * Math.PI * 2 * 10)); g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(0, y, n, 1); } }],   // acanalada cada 7,6 cm
  ['Ceramica', 0.6, (g, n) => { g.fillStyle = '#f4f4f4'; g.fillRect(0, 0, n, n); g.fillStyle = '#9a9a9a'; for (let k = 0; k < 2; k++) { g.fillRect(0, k * n / 2, n, 3); g.fillRect(k * n / 2, 0, 3, n); } }],
  ['Ladrillo', 0.68, (g, n) => { g.fillStyle = '#eee'; g.fillRect(0, 0, n, n); g.fillStyle = '#8a8a8a'; const h = n / 8; for (let k = 0; k < 8; k++) { g.fillRect(0, k * h, n, 2); for (let x = (k % 2) * n / 4; x < n; x += n / 2) g.fillRect(x, k * h, 2, h); } }],
];
const cacheTex = {};
function textura(nombreMat) {
  const t = TEXTURAS.find(([p]) => nombreMat.startsWith(p)); if (!t) return null;
  if (!cacheTex[t[0]]) { const tx = new THREE.CanvasTexture(lienzoTex(512, t[2])); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; cacheTex[t[0]] = { tx, m: t[1] }; }
  return cacheTex[t[0]];
}
// UV por proyección de caja en coordenadas del mundo; u va por el lado más largo de la pieza (la veta de un tirante sigue el tirante)
function uvMundo(o, metros) {
  const g = o.geometry, pos = g.attributes.position, nor = g.attributes.normal; if (!pos || !nor) return;
  const caja = new THREE.Box3().setFromObject(o), tam = caja.getSize(new THREE.Vector3()), largo = tam.x >= tam.y && tam.x >= tam.z ? 0 : tam.y >= tam.z ? 1 : 2;
  const p = new THREE.Vector3(), n = new THREE.Vector3(), nm = new THREE.Matrix3().getNormalMatrix(o.matrixWorld), uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); n.fromBufferAttribute(nor, i).applyMatrix3(nm);
    const a = [Math.abs(n.x), Math.abs(n.y), Math.abs(n.z)], eje = a[0] > a[1] && a[0] > a[2] ? 0 : a[1] > a[2] ? 1 : 2;
    let [i0, i1] = [[1, 2], [0, 2], [0, 1]][eje]; if (i1 === largo) [i0, i1] = [i1, i0];
    const c = [p.x, p.y, p.z]; uv[2 * i] = c[i0] / metros; uv[2 * i + 1] = c[i1] / metros;
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}
// ── sol en Arana (La Plata): 34° 59' S, 57° 57' O, hora oficial UTC-3. En el modelo el norte es -z y el este +x ──
const LAT = -34.98 * Math.PI / 180, LON = -57.95;
function posSol(dia, hora) {                            // dia del año (1-365), hora oficial -> vector unitario hacia el sol (este, arriba, sur)
  const B = 2 * Math.PI * (dia - 81) / 364, eot = 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
  const solar = hora + (LON + 45) / 15 + eot / 60, H = (solar - 12) * 15 * Math.PI / 180;
  const d = 23.45 * Math.PI / 180 * Math.sin(2 * Math.PI * (284 + dia) / 365);
  const E = -Math.cos(d) * Math.sin(H), N = Math.sin(d) * Math.cos(LAT) - Math.cos(d) * Math.cos(H) * Math.sin(LAT), U = Math.sin(d) * Math.sin(LAT) + Math.cos(d) * Math.cos(H) * Math.cos(LAT);
  return new THREE.Vector3(E, U, -N);
}
const DIAS = { 'Invierno': [172, '21 de junio'], 'Equinoccio': [80, '21 de marzo / septiembre'], 'Verano': [355, '21 de diciembre'] };

let iniciado = false;
function iniciar() {
  if (iniciado || !D.modelo) return; iniciado = true;
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true }); }
  catch (e) { aviso.textContent = 'Este navegador no puede mostrar el modelo 3D.'; return; }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const escena = new THREE.Scene(); escena.background = new THREE.Color(0xcfe0ec);
  const camara = new THREE.PerspectiveCamera(50, 1, 0.05, 400);
  const control = new OrbitControls(camara, lienzo); control.enableDamping = true; control.dampingFactor = 0.08; control.maxPolarAngle = Math.PI * 0.495;
  const cielo = new THREE.HemisphereLight(0xdfeaf5, 0x7a7764, 1.35); escena.add(cielo, new THREE.AmbientLight(0xfff6ea, 0.55));
  const sol = new THREE.DirectionalLight(0xfff0d8, 3.4); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.03;
  escena.add(sol, sol.target);
  const plano = new THREE.Plane(new THREE.Vector3(0, -1, 0), 4);
  let pedir = true; const redibujar = () => { pedir = true; };
  control.addEventListener('change', redibujar);

  const ajustar = () => { const w = caja.clientWidth, h = caja.clientHeight; renderer.setSize(w, h, false); camara.aspect = w / h; camara.updateProjectionMatrix(); redibujar(); };
  new ResizeObserver(ajustar).observe(caja); ajustar();

  new GLTFLoader().load(D.modelo.glb, gltf => {
    const raiz = gltf.scene; escena.add(raiz); raiz.updateMatrixWorld(true);
    const nombre = o => o.userData.name || o.name;
    const capas = raiz.children.filter(o => nombre(o).startsWith('capa:'));
    const casa = new THREE.Box3();
    for (const c of capas) if (nombre(c) !== 'capa:Entorno') casa.expandByObject(c);
    const usadas = new Set(), aristas = new THREE.LineBasicMaterial({ color: 0x2a2620, transparent: true, opacity: 0.28 });
    raiz.traverse(o => {
      if (!o.isMesh) return;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      const vidrio = mats.some(m => m.transparent);
      for (const m of mats) { m.side = THREE.DoubleSide; if (m.transparent) m.depthWrite = false; if (m.metalness > 0.35) { m.metalness = 0.35; m.roughness = Math.max(m.roughness, 0.45); } }   // sin mapa de entorno el metal se ve negro
      o.castShadow = !vidrio; o.receiveShadow = true;
      const t = mats.map(m => textura(m.name || '')).find(Boolean);
      if (t) { if (usadas.has(o.geometry)) o.geometry = o.geometry.clone(); uvMundo(o, t.m); for (const m of mats) if (textura(m.name || '')) { m.map = t.tx; m.needsUpdate = true; } }
      usadas.add(o.geometry);
      // aristas finas: separan las piezas que tienen el mismo color (muro, dintel, encadenado, tirantes)
      if (!vidrio && !/^(Pasto|Piel|Ropa)/.test(mats[0].name || '')) {
        const l = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 28), aristas); l.raycast = () => {}; o.add(l);
      }
    });
    const centro = casa.getCenter(new THREE.Vector3()), tam = casa.getSize(new THREE.Vector3()), radio = tam.length() / 2;
    sol.target.position.copy(centro);
    // sol: estación y hora
    let estacion = 'Invierno';
    const hs = $('sol-hora');
    function ponerSol() {
      const [dia, fecha] = DIAS[estacion], h = +hs.value, v = posSol(dia, h), alt = Math.asin(v.y) * 180 / Math.PI;
      const az = (Math.atan2(v.x, -v.z) * 180 / Math.PI + 360) % 360, rumbo = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'][Math.round(az / 45) % 8];
      sol.position.copy(centro).addScaledVector(v, radio * 2.5); sol.intensity = alt > 0 ? 3.4 * Math.min(1, alt / 8) : 0; cielo.intensity = alt > -6 ? 1.25 : 0.5;
      const hh = Math.floor(h), mm = Math.round((h - hh) * 60);
      $('sol-valor').textContent = `${fecha}, ${hh}:${String(mm).padStart(2, '0')} — ` + (alt > 0 ? `sol a ${Math.round(alt)}° de altura, desde el ${rumbo}` : 'el sol ya se puso');
      for (const b of $('sol-estacion').children) b.classList.toggle('activo', b.textContent === estacion);
      redibujar();
    }
    for (const n of Object.keys(DIAS)) { const b = document.createElement('button'); b.textContent = n; b.onclick = () => { estacion = n; ponerSol(); }; $('sol-estacion').append(b); }
    hs.oninput = ponerSol; ponerSol();
    Object.assign(sol.shadow.camera, { left: -radio * 1.3, right: radio * 1.3, top: radio * 1.3, bottom: -radio * 1.3, near: 0.5, far: radio * 6 }); sol.shadow.camera.updateProjectionMatrix();

    // vistas: las cámaras de Blender más dos generales
    const ir = (pos, mira, fov = 50) => { camara.position.copy(pos); control.target.copy(mira); camara.fov = fov; camara.updateProjectionMatrix(); control.update(); redibujar(); };
    const general = () => ir(centro.clone().add(new THREE.Vector3(-0.75, 0.55, 1).normalize().multiplyScalar(radio * 2.1)), centro);
    const boton = (texto, fn) => { const b = document.createElement('button'); b.textContent = texto; b.onclick = () => { fn(); for (const x of $('vistas').children) x.classList.toggle('activo', x === b); }; $('vistas').append(b); return b; };
    boton('General', () => { corte(4); general(); }).classList.add('activo');
    boton('Planta', () => { corte(1.6); ir(centro.clone().add(new THREE.Vector3(0, radio * 2.3, 0.01)), centro, 40); });
    const camaras = {};
    for (const cam of gltf.cameras) { let n = cam; while (n && !VISTAS[nombre(n)]) n = n.parent; if (n) camaras[nombre(n)] = cam; }
    for (const [clave, texto] of Object.entries(VISTAS)) {
      const cam = camaras[clave]; if (!cam) continue;
      const p = cam.getWorldPosition(new THREE.Vector3()), d = cam.getWorldDirection(new THREE.Vector3());
      const fov = Math.min(cam.fov || 50, 75);
      boton(texto, () => { corte(4); ir(p, p.clone().addScaledVector(d, 2.5), fov); });
    }

    // capas
    for (const c of capas.sort((a, b) => nombre(a).localeCompare(nombre(b), 'es'))) {
      const n = nombre(c).slice(5), l = document.createElement('label'), i = document.createElement('input');
      i.type = 'checkbox'; i.checked = true; i.onchange = () => { c.visible = i.checked; redibujar(); };
      l.append(i, NOMBRES[n] || n); $('capas').append(l);
    }

    // corte horizontal
    const sl = $('corte'), base = casa.min.y;
    function corte(h) { sl.value = h; const activo = h < 3.95; plano.constant = base + h + 0.33; renderer.clippingPlanes = activo ? [plano] : []; $('corte-valor').textContent = activo ? `a ${h.toFixed(2).replace('.', ',')} m` : 'sin corte'; redibujar(); }
    sl.oninput = () => corte(+sl.value);

    general(); aviso.hidden = true; $('visor-panel').hidden = false;
    // ?vista=Planta en la dirección abre el visor directamente en esa vista
    const pedida = new URLSearchParams(location.search).get('vista');
    if (pedida) [...$('vistas').children].find(x => x.textContent.toLowerCase() === pedida.toLowerCase())?.click();
    if (matchMedia('(max-width: 700px)').matches) $('plegar').click();
  }, ev => { if (ev.total) aviso.textContent = `Cargando el modelo… ${Math.round(ev.loaded / ev.total * 100)} %`; },
  () => { aviso.textContent = location.protocol === 'file:' ? 'Para ver el modelo 3D abrí la página con ver_sitio.sh (los navegadores no cargan modelos desde un archivo suelto).' : 'No se pudo cargar el modelo 3D.'; });

  let visible = true;
  new IntersectionObserver(e => { visible = e[0].isIntersecting; }).observe(caja);
  renderer.setAnimationLoop(() => { if (!visible) return; control.update(); if (pedir) { pedir = false; renderer.render(escena, camara); } });
}

$('plegar').onclick = () => { const b = $('plegar'), abierto = b.getAttribute('aria-expanded') !== 'true'; b.setAttribute('aria-expanded', abierto); $('panel-cuerpo').hidden = !abierto; };
$('pantalla').onclick = () => document.fullscreenElement ? document.exitFullscreen() : caja.requestFullscreen?.();
if (!D.modelo) aviso.textContent = 'Todavía no hay modelo 3D exportado.';
else new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { o.disconnect(); iniciar(); } }, { rootMargin: '300px' }).observe(caja);
