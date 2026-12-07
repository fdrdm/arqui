// Visor 3D: carga docs/modelo/casa.glb (exportado de Blender por herramientas/exportar_glb.py).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const D = window.DATOS, $ = id => document.getElementById(id);
const caja = $('visor-caja'), lienzo = $('lienzo'), aviso = $('visor-aviso');
const NOMBRES = { 'Estructura (SketchUp)': 'Estructura', 'Entorno': 'Terreno', 'Barra Pato': 'Barra de cocina', 'Muros dormitorio y bano': 'Muros dormitorio y baño',
  'Aberturas dormitorio y bano': 'Aberturas dormitorio y baño', 'Bano': 'Baño', 'Deck expansion noroeste': 'Deck noroeste', 'Cierres hasta el techo': 'Cierres bajo el techo' };
const VISTAS = { 'Cam frente': 'Frente', 'Cam noroeste': 'Noroeste', 'Cam contrafrente': 'Contrafrente', 'Cam este': 'Este', 'Cam patio': 'Patio', 'Cam barra': 'Cocina',
  'Cam estar': 'Estar', 'Cam living': 'Living', 'Cam comedor': 'Comedor', 'Cam pasillo': 'Pasillo', 'Cam dormitorio': 'Dormitorio', 'Cam bano': 'Baño' };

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
  escena.add(new THREE.HemisphereLight(0xffffff, 0x7d8468, 2.2));
  const sol = new THREE.DirectionalLight(0xfff2dd, 2.6); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.03;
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
    raiz.traverse(o => {
      if (!o.isMesh) return;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      const vidrio = mats.some(m => m.transparent);
      for (const m of mats) { m.side = THREE.DoubleSide; if (m.transparent) m.depthWrite = false; }
      o.castShadow = !vidrio; o.receiveShadow = true;
    });
    const centro = casa.getCenter(new THREE.Vector3()), tam = casa.getSize(new THREE.Vector3()), radio = tam.length() / 2;
    sol.target.position.copy(centro); sol.position.copy(centro).add(new THREE.Vector3(-0.55, 1, -0.6).multiplyScalar(radio * 2.2));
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
