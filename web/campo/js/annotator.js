// Editor de fotos: flechas, círculos, rectángulos, trazo libre, texto y números.
// Las anotaciones se guardan como vectores (coordenadas de la imagen original),
// así la foto se puede volver a editar cuantas veces se necesite.

const COLORES = ['#FF3B30', '#FFCC00', '#34C759', '#0A84FF', '#FFFFFF', '#111111'];
const GROSORES = { S: 1, M: 1.7, L: 2.8 };
const HERRAMIENTAS = [
  { id: 'mover', icono: '✋', nombre: 'Mover' },
  { id: 'flecha', icono: '↗', nombre: 'Flecha' },
  { id: 'circulo', icono: '◯', nombre: 'Círculo' },
  { id: 'rect', icono: '▭', nombre: 'Recuadro' },
  { id: 'lapiz', icono: '✎', nombre: 'Lápiz' },
  { id: 'texto', icono: 'T', nombre: 'Texto' },
  { id: 'num', icono: '①', nombre: 'Número' },
];

export function cargarImagen(blob) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.onload = () => { resolve(img); setTimeout(() => URL.revokeObjectURL(url), 1000); };
    img.onerror = reject;
    img.src = url;
  });
}

function base(img) { return Math.max(img.naturalWidth || img.width, img.naturalHeight || img.height) / 260; }

// ---------- dibujo ----------
export function dibujarFigura(ctx, s, unidad) {
  const lw = unidad * s.w;
  ctx.save();
  ctx.strokeStyle = s.color;
  ctx.fillStyle = s.color;
  ctx.lineWidth = lw;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.shadowColor = 'rgba(0,0,0,.45)';
  ctx.shadowBlur = lw * 0.9;
  switch (s.type) {
    case 'flecha': {
      const ang = Math.atan2(s.y2 - s.y1, s.x2 - s.x1);
      const head = lw * 4.2;
      const bx = s.x2 - Math.cos(ang) * head * 0.8;
      const by = s.y2 - Math.sin(ang) * head * 0.8;
      ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(bx, by); ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(s.x2, s.y2);
      ctx.lineTo(s.x2 - head * Math.cos(ang - 0.45), s.y2 - head * Math.sin(ang - 0.45));
      ctx.lineTo(s.x2 - head * Math.cos(ang + 0.45), s.y2 - head * Math.sin(ang + 0.45));
      ctx.closePath(); ctx.fill();
      break;
    }
    case 'rect':
      ctx.strokeRect(Math.min(s.x1, s.x2), Math.min(s.y1, s.y2), Math.abs(s.x2 - s.x1), Math.abs(s.y2 - s.y1));
      break;
    case 'circulo':
      ctx.beginPath();
      ctx.ellipse((s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2, Math.abs(s.x2 - s.x1) / 2 || 1, Math.abs(s.y2 - s.y1) / 2 || 1, 0, 0, Math.PI * 2);
      ctx.stroke();
      break;
    case 'lapiz':
      ctx.beginPath();
      s.pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
      ctx.stroke();
      break;
    case 'texto': {
      const fs = unidad * 7 * s.w;
      ctx.font = `700 ${fs}px Inter, system-ui, sans-serif`;
      ctx.textBaseline = 'middle';
      const lines = String(s.text).split('\n');
      const ancho = Math.max(...lines.map(l => ctx.measureText(l).width));
      const pad = fs * 0.35, lh = fs * 1.2;
      ctx.shadowBlur = 0;
      ctx.fillStyle = esClaro(s.color) ? 'rgba(17,17,17,.78)' : 'rgba(255,255,255,.88)';
      redondeado(ctx, s.x - pad, s.y - lh / 2 - pad, ancho + pad * 2, lh * lines.length + pad * 2, fs * 0.3);
      ctx.fill();
      ctx.fillStyle = s.color;
      lines.forEach((l, i) => ctx.fillText(l, s.x, s.y + i * lh));
      s._bbox = [s.x - pad, s.y - lh / 2 - pad, ancho + pad * 2, lh * lines.length + pad * 2];
      break;
    }
    case 'num': {
      const r = unidad * 5.5 * s.w;
      ctx.beginPath(); ctx.arc(s.x, s.y, r, 0, Math.PI * 2); ctx.fill();
      ctx.shadowBlur = 0;
      ctx.lineWidth = r * 0.16; ctx.strokeStyle = esClaro(s.color) ? '#111' : '#fff'; ctx.stroke();
      ctx.fillStyle = esClaro(s.color) ? '#111' : '#fff';
      ctx.font = `800 ${r * 1.15}px Inter, system-ui, sans-serif`;
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(String(s.n), s.x, s.y + r * 0.05);
      break;
    }
  }
  ctx.restore();
}

function esClaro(hex) {
  const n = parseInt(hex.slice(1), 16);
  return ((n >> 16) * 299 + ((n >> 8) & 255) * 587 + (n & 255) * 114) / 1000 > 160;
}

function redondeado(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

/** Compone foto + anotaciones en un JPEG del tamaño original. */
export async function renderizar(img, shapes, calidad = 0.85) {
  const c = document.createElement('canvas');
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  const ctx = c.getContext('2d');
  ctx.drawImage(img, 0, 0);
  const u = base(img);
  shapes.forEach(s => dibujarFigura(ctx, s, u));
  return new Promise(r => c.toBlob(r, 'image/jpeg', calidad));
}

// ---------- selección ----------
function bbox(s, u) {
  switch (s.type) {
    case 'flecha': case 'rect': case 'circulo':
      return [Math.min(s.x1, s.x2), Math.min(s.y1, s.y2), Math.abs(s.x2 - s.x1), Math.abs(s.y2 - s.y1)];
    case 'lapiz': {
      const xs = s.pts.map(p => p[0]), ys = s.pts.map(p => p[1]);
      const x = Math.min(...xs), y = Math.min(...ys);
      return [x, y, Math.max(...xs) - x, Math.max(...ys) - y];
    }
    case 'texto': return s._bbox || [s.x, s.y - 20, 100, 40];
    case 'num': { const r = u * 5.5 * s.w; return [s.x - r, s.y - r, r * 2, r * 2]; }
  }
}

function distSeg(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function golpea(s, x, y, u) {
  const tol = u * 6;
  if (s.type === 'flecha') return distSeg(x, y, s.x1, s.y1, s.x2, s.y2) < tol;
  if (s.type === 'lapiz') return s.pts.some((p, i) => i && distSeg(x, y, s.pts[i - 1][0], s.pts[i - 1][1], p[0], p[1]) < tol);
  const [bx, by, bw, bh] = bbox(s, u);
  if (s.type === 'rect' || s.type === 'circulo') {
    const dentro = x > bx - tol && x < bx + bw + tol && y > by - tol && y < by + bh + tol;
    const interior = x > bx + tol && x < bx + bw - tol && y > by + tol && y < by + bh - tol;
    return dentro && !interior;
  }
  return x > bx - tol && x < bx + bw + tol && y > by - tol && y < by + bh + tol;
}

function mover(s, dx, dy) {
  if ('x1' in s) { s.x1 += dx; s.x2 += dx; s.y1 += dy; s.y2 += dy; }
  else if (s.pts) s.pts = s.pts.map(([x, y]) => [x + dx, y + dy]);
  else { s.x += dx; s.y += dy; }
}

// ---------- UI ----------
function pedirTexto(host, inicial = '') {
  return new Promise(resolve => {
    const m = document.createElement('div');
    m.className = 'ed-modal';
    m.innerHTML = `<div class="ed-modal-card">
        <label>Texto de la anotación</label>
        <textarea rows="3" placeholder="Ej. Filtración en plafón">${inicial.replace(/</g, '&lt;')}</textarea>
        <div class="ed-modal-acc"><button class="btn ghost" data-a="no">Cancelar</button><button class="btn primary" data-a="si">Aceptar</button></div>
      </div>`;
    host.appendChild(m);
    const ta = m.querySelector('textarea');
    setTimeout(() => ta.focus(), 50);
    m.addEventListener('click', e => {
      const a = e.target.dataset.a;
      if (!a) return;
      m.remove();
      resolve(a === 'si' && ta.value.trim() ? ta.value.trim() : null);
    });
  });
}

/**
 * Abre el editor a pantalla completa.
 * @returns Promise<{shapes, blob} | null>  (null = cancelado)
 */
export async function abrirEditor({ original, shapes = [] }) {
  const img = await cargarImagen(original);
  const U = base(img);
  let figuras = structuredClone(shapes);
  const historia = [JSON.stringify(figuras)];
  let idxHist = 0;
  let herramienta = 'flecha', color = COLORES[0], grosor = 'M';
  let seleccion = null;

  const el = document.createElement('div');
  el.className = 'editor';
  el.innerHTML = `
    <header class="ed-top">
      <button class="btn ghost light" data-act="cancelar">Cancelar</button>
      <div class="ed-hist"><button class="tool sm" data-act="deshacer" title="Deshacer" aria-label="Deshacer">↶</button><button class="tool sm" data-act="rehacer" title="Rehacer" aria-label="Rehacer">↷</button></div>
      <button class="btn accent" data-act="guardar">Guardar</button>
    </header>
    <div class="ed-lienzo"><canvas></canvas></div>
    <div class="ed-sel" hidden>
      <button class="chip" data-act="editar-texto" hidden>✏️ Editar texto</button>
      <button class="chip" data-act="color-sel">🎨 Aplicar color</button>
      <button class="chip danger" data-act="borrar">🗑 Eliminar</button>
    </div>
    <footer class="ed-bar">
      <div class="ed-tools">${HERRAMIENTAS.map(h => `<button class="tool" data-tool="${h.id}" title="${h.nombre}"><span>${h.icono}</span><small>${h.nombre}</small></button>`).join('')}</div>
      <div class="ed-row">
        <div class="ed-colors">${COLORES.map(c => `<button class="sw" data-color="${c}" style="--c:${c}" aria-label="color ${c}"></button>`).join('')}</div>
        <div class="ed-size">${Object.keys(GROSORES).map(g => `<button class="sz" data-size="${g}">${g}</button>`).join('')}</div>
      </div>
    </footer>`;
  document.body.appendChild(el);
  document.body.classList.add('no-scroll');

  const canvas = el.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const lienzo = el.querySelector('.ed-lienzo');
  let k = 1;

  function ajustar() {
    const cs = getComputedStyle(lienzo);
    const aw = lienzo.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const ah = lienzo.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const esc = Math.min(aw / img.naturalWidth, ah / img.naturalHeight);
    const cw = Math.floor(img.naturalWidth * esc), ch = Math.floor(img.naturalHeight * esc);
    const dpr = window.devicePixelRatio || 1;
    canvas.style.width = cw + 'px'; canvas.style.height = ch + 'px';
    canvas.width = Math.floor(cw * dpr); canvas.height = Math.floor(ch * dpr);
    k = canvas.width / img.naturalWidth;
    pintar();
  }

  function pintar(temp) {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(k, 0, 0, k, 0, 0);
    ctx.drawImage(img, 0, 0);
    figuras.forEach(s => dibujarFigura(ctx, s, U));
    if (temp) dibujarFigura(ctx, temp, U);
    if (seleccion) {
      const [x, y, w, h] = bbox(seleccion, U);
      const p = U * 3;
      ctx.save();
      ctx.setLineDash([U * 3, U * 2]);
      ctx.lineWidth = U * 0.8;
      ctx.strokeStyle = '#fff';
      ctx.strokeRect(x - p, y - p, w + p * 2, h + p * 2);
      ctx.strokeStyle = '#0A84FF';
      ctx.lineDashOffset = U * 2.5;
      ctx.strokeRect(x - p, y - p, w + p * 2, h + p * 2);
      ctx.restore();
    }
  }

  function guardarHist() {
    historia.splice(idxHist + 1);
    historia.push(JSON.stringify(figuras));
    idxHist = historia.length - 1;
    refrescarUI();
  }

  function refrescarUI() {
    el.querySelectorAll('[data-tool]').forEach(b => b.classList.toggle('on', b.dataset.tool === herramienta));
    el.querySelectorAll('[data-color]').forEach(b => b.classList.toggle('on', b.dataset.color === color));
    el.querySelectorAll('[data-size]').forEach(b => b.classList.toggle('on', b.dataset.size === grosor));
    el.querySelector('[data-act=deshacer]').disabled = idxHist === 0;
    el.querySelector('[data-act=rehacer]').disabled = idxHist >= historia.length - 1;
    const sel = el.querySelector('.ed-sel');
    sel.hidden = !seleccion;
    el.querySelector('[data-act=editar-texto]').hidden = !(seleccion && seleccion.type === 'texto');
  }

  function punto(e) {
    const r = canvas.getBoundingClientRect();
    return [(e.clientX - r.left) / r.width * img.naturalWidth, (e.clientY - r.top) / r.height * img.naturalHeight];
  }

  let trazo = null, arrastre = null;
  canvas.addEventListener('pointerdown', async e => {
    canvas.setPointerCapture(e.pointerId);
    const [x, y] = punto(e);
    const w = GROSORES[grosor];
    if (herramienta === 'mover') {
      seleccion = [...figuras].reverse().find(s => golpea(s, x, y, U)) || null;
      if (seleccion) arrastre = { x, y, movido: false };
      refrescarUI(); pintar();
      return;
    }
    seleccion = null; refrescarUI();
    if (herramienta === 'texto') {
      const t = await pedirTexto(el);
      if (t) { figuras.push({ type: 'texto', x, y, text: t, color, w }); guardarHist(); }
      pintar();
      return;
    }
    if (herramienta === 'num') {
      const n = figuras.filter(s => s.type === 'num').reduce((m, s) => Math.max(m, s.n), 0) + 1;
      figuras.push({ type: 'num', x, y, n, color, w }); guardarHist(); pintar();
      return;
    }
    trazo = herramienta === 'lapiz'
      ? { type: 'lapiz', pts: [[x, y]], color, w }
      : { type: herramienta, x1: x, y1: y, x2: x, y2: y, color, w };
  });
  canvas.addEventListener('pointermove', e => {
    const [x, y] = punto(e);
    if (arrastre && seleccion) {
      mover(seleccion, x - arrastre.x, y - arrastre.y);
      arrastre.x = x; arrastre.y = y; arrastre.movido = true;
      pintar();
    } else if (trazo) {
      if (trazo.type === 'lapiz') trazo.pts.push([x, y]); else { trazo.x2 = x; trazo.y2 = y; }
      pintar(trazo);
    }
  });
  const fin = () => {
    if (arrastre) { if (arrastre.movido) guardarHist(); arrastre = null; }
    if (trazo) {
      const min = U * 4;
      const valido = trazo.type === 'lapiz' ? trazo.pts.length > 2 : Math.hypot(trazo.x2 - trazo.x1, trazo.y2 - trazo.y1) > min;
      if (valido) { figuras.push(trazo); guardarHist(); }
      trazo = null; pintar();
    }
  };
  canvas.addEventListener('pointerup', fin);
  canvas.addEventListener('pointercancel', fin);

  const ro = new ResizeObserver(ajustar);
  ro.observe(lienzo);

  return new Promise(resolve => {
    el.addEventListener('click', async e => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.tool) { herramienta = b.dataset.tool; if (herramienta !== 'mover') seleccion = null; refrescarUI(); pintar(); return; }
      if (b.dataset.color) {
        color = b.dataset.color;
        if (seleccion) { seleccion.color = color; guardarHist(); pintar(); }
        refrescarUI(); return;
      }
      if (b.dataset.size) {
        grosor = b.dataset.size;
        if (seleccion) { seleccion.w = GROSORES[grosor]; guardarHist(); pintar(); }
        refrescarUI(); return;
      }
      switch (b.dataset.act) {
        case 'deshacer': case 'rehacer':
          idxHist += b.dataset.act === 'deshacer' ? -1 : 1;
          figuras = JSON.parse(historia[idxHist]); seleccion = null; refrescarUI(); pintar(); break;
        case 'borrar':
          figuras = figuras.filter(s => s !== seleccion); seleccion = null; guardarHist(); pintar(); break;
        case 'color-sel':
          if (seleccion) { seleccion.color = color; guardarHist(); pintar(); } break;
        case 'editar-texto': {
          const t = await pedirTexto(el, seleccion.text);
          if (t) { seleccion.text = t; guardarHist(); pintar(); }
          break;
        }
        case 'cancelar':
        case 'guardar': {
          let res = null;
          if (b.dataset.act === 'guardar') {
            b.disabled = true; b.textContent = 'Guardando…';
            const limpias = figuras.map(({ _bbox, ...s }) => s);
            res = { shapes: limpias, blob: await renderizar(img, limpias) };
          } else if (idxHist > 0 && !confirm('¿Descartar los cambios de esta foto?')) {
            return;
          }
          ro.disconnect();
          el.remove();
          document.body.classList.remove('no-scroll');
          resolve(res);
        }
      }
    });
    refrescarUI();
  });
}

/** Reduce una foto de cámara a un tamaño razonable (máx. 1600 px) en JPEG. */
export async function comprimir(file, max = 1600, calidad = 0.82) {
  const img = await cargarImagen(file);
  const esc = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
  const c = document.createElement('canvas');
  c.width = Math.round(img.naturalWidth * esc);
  c.height = Math.round(img.naturalHeight * esc);
  c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
  return new Promise(r => c.toBlob(r, 'image/jpeg', calidad));
}
