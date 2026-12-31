// Página del proyecto: arma todo a partir de window.DATOS (docs/datos.js, generado por herramientas/armar_sitio.py).
(() => {
  const D = window.DATOS, $ = id => document.getElementById(id);
  const el = (tag, attrs = {}, ...hijos) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) k === 'class' ? e.className = v : k === 'text' ? e.textContent = v : e.setAttribute(k, v);
    for (const h of hijos.flat()) e.append(h);
    return e;
  };
  const fecha = iso => new Date(iso).toLocaleDateString('es-AR', { day: 'numeric', month: 'short', year: 'numeric' });
  const fechaCorta = iso => new Date(iso).toLocaleDateString('es-AR', { day: 'numeric', month: 'short' });

  document.title = D.titulo;
  $('marca').textContent = D.titulo; $('titulo').textContent = D.titulo; $('bajada').textContent = D.bajada;
  if (D.portada) $('portada-img').style.backgroundImage = `url(${D.portada})`;
  const ultimo = D.commits[0];
  $('actualizado').textContent = ultimo ? `Último cambio: ${fecha(ultimo.fecha)} · ${ultimo.asunto}` : '';

  for (const [k, v] of D.ficha) $('ficha').append(el('dt', { text: k }), el('dd', { text: v }));
  for (const [nombre, detalle, estado] of D.estado)
    $('estado').append(el('li', { class: (estado || '').replace(' ', '-') }, el('span', { class: 'punto' }), el('strong', { text: nombre }), el('small', { text: detalle })));

  // ----- galerías con ampliación
  let serie = [], idx = 0, z = 1, tx = 0, ty = 0, arr = null;
  const mostrar = i => { if (i !== idx || $('luz').hidden) { z = 1; tx = ty = 0; $('luz-img').style.transform = ''; } idx = (i + serie.length) % serie.length; const r = serie[idx]; $('luz-img').src = r.img + (r.v ? '?v=' + r.v : ''); if (!$('luz').hidden) marcar(); $('luz-img').alt = r.titulo; $('luz-pie').textContent = `${r.titulo} · ${r.sin_subir ? 'sin subir a GitHub' : fecha(r.fecha)}`; $('luz-pdf').hidden = !r.pdf; if (r.pdf) $('luz-pdf').href = r.pdf; };
  const marcar = () => { const r = serie[idx]; if (serie === D.dibujos) history.replaceState(null, '', '#dibujo-' + (idx + 1)); else if (r.n) history.replaceState(null, '', '#lamina-' + r.n); };
  const abrir = (s, i) => { serie = s; mostrar(i); $('luz').hidden = false; document.body.style.overflow = 'hidden'; marcar(); };
  const cerrar = () => { $('luz').hidden = true; document.body.style.overflow = ''; if (/^#(dibujo|lamina)-/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search); };
  // agrandar con la rueda (o pellizco), arrastrar para mover, doble clic para volver
  const im = $('luz-img');
  const aplicar = () => { im.style.transform = `translate(${tx}px,${ty}px) scale(${z})`; im.style.cursor = z > 1 ? 'grab' : 'zoom-in'; };
  const reset = () => { z = 1; tx = ty = 0; aplicar(); };
  const zoom = (f, cx, cy) => { const r = im.getBoundingClientRect(), nz = Math.min(40, Math.max(1, z * f)), k = nz / z; if (nz === 1) return reset();
    tx += (cx - (r.left + r.width / 2)) * (1 - k); ty += (cy - (r.top + r.height / 2)) * (1 - k); z = nz; aplicar(); };
  $('luz').addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0015)), e.clientX, e.clientY); }, { passive: false });
  im.addEventListener('pointerdown', e => { if (z === 1) return; arr = { x: e.clientX - tx, y: e.clientY - ty }; im.setPointerCapture(e.pointerId); e.preventDefault(); });
  im.addEventListener('pointermove', e => { if (!arr) return; tx = e.clientX - arr.x; ty = e.clientY - arr.y; aplicar(); });
  im.addEventListener('pointerup', () => { arr = null; });
  im.addEventListener('dblclick', e => z > 1 ? reset() : zoom(3, e.clientX, e.clientY));
  im.draggable = false;
  $('luz-cerrar').onclick = cerrar; $('luz-ant').onclick = () => mostrar(idx - 1); $('luz-sig').onclick = () => mostrar(idx + 1);
  $('luz').onclick = e => { if (e.target === $('luz')) cerrar(); };
  addEventListener('keydown', e => { if ($('luz').hidden) return; if (e.key === 'Escape') cerrar(); if (e.key === 'ArrowLeft') mostrar(idx - 1); if (e.key === 'ArrowRight') mostrar(idx + 1); });
  const grilla = (cont, lista) => lista.forEach((r, i) => {
    const f = el('figure', {}, el('img', { src: r.mini, alt: r.titulo, loading: 'lazy' }), el('figcaption', {}, r.titulo, el('span', { text: fechaCorta(r.fecha) })));
    f.onclick = () => abrir(lista, i); cont.append(f);
  });
  grilla($('grilla-renders'), D.renders);
  $('renders-nota').textContent = D.renders.length ? `${D.renders.length} vistas sacadas del modelo de Blender. Tocá una para ampliarla.` : 'Todavía no hay renders.';
  if (D.ia.length) { $('bloque-ia').hidden = false; grilla($('grilla-ia'), D.ia); }

  // ----- láminas: miniatura en la grilla, la lámina en SVG se carga al abrirla (se puede agrandar sin perder nitidez)
  const LAM = D.laminas || [];
  let filtro = 'Todas';
  const pintarLaminas = () => {
    const cont = $('grilla-laminas'); cont.textContent = '';
    const lista = filtro === 'Todas' ? LAM : LAM.filter(l => l.grupo === filtro);
    lista.forEach((l, i) => {
      const f = el('figure', {}, el('img', { src: l.mini + '?v=' + l.v, alt: l.titulo, loading: 'lazy' }),
        el('figcaption', {}, l.titulo, el('span', { text: l.sin_subir ? 'sin subir' : fechaCorta(l.fecha) })));
      f.onclick = () => abrir(lista, i); cont.append(f);
    });
    for (const b of $('laminas-filtro').children) b.classList.toggle('activo', b.textContent === filtro);
  };
  if (LAM.length) {
    for (const g of ['Todas', 'Arquitectura', 'Estructura']) { const b = el('button', { text: g }); b.onclick = () => { filtro = g; pintarLaminas(); }; $('laminas-filtro').append(b); }
    pintarLaminas();
    $('laminas-nota').textContent = `${LAM.length} láminas, las mismas que se imprimen. Tocá una para verla grande: rueda o pellizco para acercar, flechas para pasar de lámina.`;
    for (const j of D.juegos || []) $('juegos').append(el('a', { href: j.pdf, target: '_blank', rel: 'noopener', text: j.titulo + ' (PDF)' }), ' ');
    const pl = /^#lamina-(\w+)$/.exec(location.hash), k = pl ? LAM.findIndex(l => l.n === pl[1]) : -1;
    if (k >= 0) abrir(LAM, k);
  } else $('laminas-nota').textContent = 'Todavía no hay láminas.';

  // ----- dibujos
  D.dibujos.forEach((d, i) => {
    const img = el('img', { src: d.img + (d.v ? '?v=' + d.v : ''), alt: d.titulo, loading: 'lazy' }); img.onclick = () => abrir(D.dibujos, i);
    const cuando = new Date(d.fecha).toLocaleString('es-AR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    const pie = el('figcaption', {}, el('strong', { text: d.titulo }), el('span', { text: d.sin_subir ? `Guardado el ${cuando} · sin subir a GitHub` : `Actualizado el ${fecha(d.fecha)}` }));
    if (D.repo) pie.append(el('a', { href: `${D.repo}/blob/${D.rama}/${encodeURI(d.archivo)}`, target: '_blank', rel: 'noopener', text: `Archivo original (${d.archivo})` }));
    $('lista-dibujos').append(el('figure', {}, img, pie));
  });
  if (!D.dibujos.length) $('lista-dibujos').textContent = 'Todavía no hay dibujos.';
  const pedido = /^#dibujo-(\d+)$/.exec(location.hash);
  if (pedido && D.dibujos[pedido[1] - 1]) abrir(D.dibujos, pedido[1] - 1);

  // ----- modo en vivo: con ver_sitio.sh la página se recarga sola cuando cambia un dibujo, un render o el modelo
  if (['localhost', '127.0.0.1'].includes(location.hostname)) {
    let version = null;
    setInterval(async () => {
      try {
        const v = (await (await fetch('/version', { cache: 'no-store' })).json()).version;
        if (version !== null && v !== version) location.reload();
        version = v;
      } catch (e) { /* sin servidor en vivo: no pasa nada */ }
    }, 1200);
  }

  // ----- avance
  // ----- línea de tiempo: obra, renders, IA y cambios del repositorio
  const TIPOS = { obra: 'Obra', renders: 'Renders', ia: 'Con IA', cambio: 'Cambio en el proyecto' };
  const LINEA = D.linea || D.commits.map(c => ({ tipo: 'cambio', fecha: c.fecha, titulo: c.asunto, texto: c.detalle, autor: c.autor, id: c.id, areas: c.areas }));
  let filtroLinea = 'todo';
  const pintarLinea = () => {
    $('cambios').textContent = '';
    for (const e of LINEA) {
      if (filtroLinea !== 'todo' && e.tipo !== filtroLinea && !(filtroLinea === 'renders' && e.tipo === 'ia')) continue;
      const li = el('li', { class: 'tipo-' + e.tipo }, el('span', { class: 'meta' }, el('span', { class: 'insignia', text: TIPOS[e.tipo] || e.tipo }), ` ${fecha(e.fecha)}` + (e.autor ? ` · ${e.autor}` : '')));
      li.append(e.id && D.repo ? el('a', { class: 'asunto', href: `${D.repo}/commit/${e.id}`, target: '_blank', rel: 'noopener', text: e.titulo }) : el('span', { class: 'asunto', text: e.titulo }));
      if (e.texto) li.append(el('pre', { text: e.texto }));
      const fotos = (e.medios || []).filter(m => m.img), videos = (e.medios || []).filter(m => m.video);
      if (fotos.length) {
        const g = el('div', { class: 'linea-fotos' });
        fotos.forEach((m, i) => { const f = el('img', { src: m.mini, alt: m.titulo, loading: 'lazy', title: m.titulo }); f.onclick = () => abrir(fotos, i); g.append(f); });
        li.append(g);
      }
      if (videos.length) { const g = el('div', { class: 'linea-videos' }); for (const v of videos) g.append(el('video', { src: v.video, poster: v.mini, controls: '', preload: 'none', playsinline: '' })); li.append(g); }
      if (e.areas) { const et = el('div', { class: 'etiquetas' }); for (const [a, n] of e.areas) et.append(el('span', { text: `${a} · ${n}` })); li.append(et); }
      $('cambios').append(li);
    }
    for (const b of $('linea-filtro').children) b.classList.toggle('activo', b.dataset.t === filtroLinea);
  };
  for (const [t, txt] of [['todo', 'Todo'], ['obra', 'Obra'], ['renders', 'Renders'], ['cambio', 'Cambios en el proyecto']]) {
    const b = el('button', { text: txt }); b.dataset.t = t; b.onclick = () => { filtroLinea = t; pintarLinea(); }; $('linea-filtro').append(b);
  }
  pintarLinea();
  for (const [a, n] of D.autores) $('autores').append(el('li', {}, a, ' ', el('span', { text: `· ${n} ${n === 1 ? 'cambio' : 'cambios'}` })));
  for (const t of D.temas_abiertos) $('temas').append(el('li', { text: t }));
  if (D.modelo) $('visor-nota').textContent = `Modelo exportado de ${D.modelo.origen} (${fecha(D.modelo.fecha)}). Se pueden apagar capas, por ejemplo el techo, o cortar la casa a cualquier altura para verla en planta.`;
  // ----- gastos
  if (D.gastos && D.gastos.length) {
    const ars = n => '$ ' + Math.round(n).toLocaleString('es-AR'), usd = n => 'US$ ' + Math.round(n).toLocaleString('es-AR');
    const suma = (k, t) => D.gastos.filter(g => !t || g.tipo === t).reduce((a, g) => a + g[k], 0);
    const tipos = [...new Set(D.gastos.map(g => g.tipo))];
    const tile = (et, v, sub) => el('div', { class: 'gasto-tile' }, [el('span', { class: 'gasto-et', text: et }), el('strong', { text: v }), el('span', { class: 'gasto-sub', text: sub })]);
    $('gastos-totales').append(tile('Total gastado', usd(suma('dolares')), ars(suma('pesos'))));
    for (const t of tipos) $('gastos-totales').append(tile(t[0].toUpperCase() + t.slice(1), usd(suma('dolares', t)), ars(suma('pesos', t)) + ' · ' + Math.round(100 * suma('dolares', t) / suma('dolares')) + ' %'));
    const tb = $('gastos-tabla');
    tb.append(el('thead', {}, [el('tr', {}, ['Fecha', 'Concepto', 'Tipo', 'Pesos', 'Dólares'].map((h, i) => el('th', { text: h, class: i > 2 ? 'num' : '' })))]));
    const cuerpo = el('tbody');
    for (const g of [...D.gastos].reverse()) cuerpo.append(el('tr', { title: g.nota || '' }, [
      el('td', { text: new Date(g.fecha + 'T12:00').toLocaleDateString('es-AR', { day: 'numeric', month: 'short' }) }),
      el('td', { text: g.concepto + (g.nota ? ' *' : '') }), el('td', { text: g.tipo }),
      el('td', { class: 'num', text: ars(g.pesos) }), el('td', { class: 'num', text: usd(g.dolares) })]));
    tb.append(cuerpo, el('tfoot', {}, [el('tr', {}, [el('td', { text: 'Total' }), el('td'), el('td'), el('td', { class: 'num', text: ars(suma('pesos')) }), el('td', { class: 'num', text: usd(suma('dolares')) })])]));
  } else $('gastos').hidden = true;
  $('pie').textContent = `Página generada el ${fecha(D.generado)} a partir del repositorio.`;
  if (D.repo) $('pie').append(' ', el('a', { href: D.repo, target: '_blank', rel: 'noopener', text: 'Ver en GitHub' }));
})();
