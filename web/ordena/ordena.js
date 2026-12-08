// Vista "Reportes de visita" de Ordena: notificaciones, consulta, compartir y relación de folios.
const params = new URLSearchParams(location.search);
const API = (params.get('api') || localStorage.getItem('ordena.api') || location.origin).replace(/\/+$/, '');
let KEY = localStorage.getItem('ordena.key') || '';

const ESTADOS = {
  nuevo: { t: 'Nuevo', c: 'nuevo' },
  en_revision: { t: 'En revisión', c: 'rev' },
  folios_generados: { t: 'Folios generados', c: 'ok' },
  cerrado: { t: 'Cerrado', c: 'gris' },
};
const ESTATUS_FOLIO = ['Generado', 'Asignado', 'En proceso', 'Terminado', 'Cancelado'];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fecha = iso => iso ? new Date(iso.length === 10 ? iso + 'T12:00' : iso).toLocaleDateString('es-MX', { day: '2-digit', month: 'short', year: 'numeric' }) : '';
const fechaHora = iso => iso ? new Date(iso).toLocaleString('es-MX', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '';
const conKey = url => KEY ? `${url}${url.includes('?') ? '&' : '?'}key=${encodeURIComponent(KEY)}` : url;

let filtro = '', busqueda = '', seleccion = params.get('visita') || null, ultimasNoLeidas = null, tab = 'acts';

async function api(path, opts = {}) {
  const r = await fetch(API + path, {
    ...opts,
    headers: { ...(opts.body ? { 'Content-Type': 'application/json' } : {}), ...(KEY ? { 'X-API-Key': KEY } : {}) },
  });
  if (r.status === 401) { pedirClave(); throw new Error('Se requiere la clave de acceso'); }
  if (!r.ok) throw new Error(`Error ${r.status}`);
  return r.json();
}

function toast(msg, tipo = '') {
  const t = document.createElement('div');
  t.className = 'toast ' + tipo; t.textContent = msg;
  document.body.appendChild(t);
  requestAnimationFrame(() => t.classList.add('in'));
  setTimeout(() => { t.classList.remove('in'); setTimeout(() => t.remove(), 300); }, 3000);
}

let pidiendo = false;
function pedirClave() {
  if (pidiendo) return;
  pidiendo = true;
  const k = prompt('Clave de acceso de Ordena (ORDENA_API_KEY):', KEY);
  pidiendo = false;
  if (k !== null) { KEY = k.trim(); localStorage.setItem('ordena.key', KEY); cargarTodo(); }
}

// ---------- lista ----------
async function cargarLista() {
  const qs = new URLSearchParams({ q: busqueda, estado: filtro });
  const visitas = await api(`/api/visitas?${qs}`);
  const filtros = [['', 'Todos'], ...Object.entries(ESTADOS).map(([k, v]) => [k, v.t])];
  document.getElementById('filtros').innerHTML = filtros.map(([k, t]) => `<button class="chip ${filtro === k ? 'on' : ''}" data-f="${k}">${t}</button>`).join('');
  const cont = document.getElementById('visitas');
  cont.innerHTML = visitas.length ? visitas.map(v => `
    <button class="vcard ${v.id === seleccion ? 'sel' : ''} ${v.no_leidas ? 'unread' : ''}" data-id="${v.id}">
      <div class="vc-top"><b>${esc(v.sucursal)}</b><span class="est ${ESTADOS[v.estado]?.c}">${ESTADOS[v.estado]?.t || v.estado}</span></div>
      <p>${v.cr ? 'CR ' + esc(v.cr) + ' · ' : ''}${fecha(v.fecha)} · ${esc(v.tecnico || '')}</p>
      <div class="vc-stats">
        <span>${v.zonas} zonas</span><span>${v.actividades} act.</span>
        ${v.alta ? `<span class="alta">${v.alta} alta</span>` : ''}
        <span>🔗 ${v.folios} folios</span>
        ${v.version > 1 ? `<span class="ver">v${v.version}</span>` : ''}
      </div>
    </button>`).join('') : '<p class="vacio-sm">No hay reportes con ese criterio.</p>';
}

document.getElementById('filtros').addEventListener('click', e => {
  const b = e.target.closest('[data-f]'); if (!b) return;
  filtro = b.dataset.f; cargarLista();
});
document.getElementById('visitas').addEventListener('click', e => {
  const b = e.target.closest('[data-id]'); if (!b) return;
  abrir(b.dataset.id);
});
let tq;
document.getElementById('q').addEventListener('input', e => { clearTimeout(tq); tq = setTimeout(() => { busqueda = e.target.value.trim(); cargarLista(); }, 250); });

// ---------- detalle ----------
async function abrir(id) {
  seleccion = id;
  history.replaceState(null, '', `?${new URLSearchParams({ ...(params.get('api') ? { api: params.get('api') } : {}), visita: id })}`);
  document.body.classList.add('ver-detalle');
  await pintarDetalle();
  api('/api/notificaciones/leer', { method: 'POST', body: JSON.stringify({ visita_id: id }) }).then(() => { cargarNotif(); cargarLista(); });
}

async function pintarDetalle() {
  const v = await api(`/api/visitas/${seleccion}`);
  const d = v.datos;
  const folios = v.folios;
  const fotoUrl = fid => conKey(`${API}/api/visitas/${v.id}/fotos/${fid}`);
  const pdfUrl = (ver, desc) => conKey(`${API}/api/visitas/${v.id}/pdf?${ver ? 'version=' + ver + '&' : ''}${desc ? 'descargar=true' : ''}`);
  const foliosDe = aid => folios.filter(f => (f.actividad_id || null) === aid);
  const chipFolio = f => `<span class="folio"><b>${esc(f.folio)}</b>
      <select data-estatus="${f.id}">${ESTATUS_FOLIO.map(s => `<option ${f.estatus === s ? 'selected' : ''}>${s}</option>`).join('')}</select>
      <button data-delfolio="${f.id}" title="Quitar folio">✕</button></span>`;
  const formFolio = aid => `<form class="addfolio" data-act="${aid || ''}"><input name="folio" placeholder="Nº de folio" required><button class="btn sm primary">Asignar</button></form>`;

  const el = document.getElementById('detalle');
  el.innerHTML = `
    <div class="det-h">
      <button class="icon volver" id="volver" aria-label="Regresar">←</button>
      <div class="det-t">
        <h1>${esc(v.sucursal)}</h1>
        <p>${v.cr ? 'CR ' + esc(v.cr) + ' · ' : ''}${esc(v.tipo || '')} · ${fecha(v.fecha)} · <span class="mono">${esc(v.folio_visita)}</span></p>
      </div>
      <select id="estado" class="est-sel">${Object.entries(ESTADOS).map(([k, e]) => `<option value="${k}" ${v.estado === k ? 'selected' : ''}>${e.t}</option>`).join('')}</select>
    </div>
    <div class="meta">
      <div><span>Elaboró</span><b>${esc(v.tecnico || '—')}</b><small>${esc(v.empresa || '')}</small></div>
      <div><span>Supervisor BBVA</span><b>${esc(v.supervisor || '—')}</b><small>${esc(v.supervisor_email || '')}</small></div>
      <div><span>Recibido</span><b>${fechaHora(v.actualizado)}</b><small>Versión ${v.version}</small></div>
      <div><span>Actividades</span><b>${v.actividades}</b><small>${v.alta} prioridad alta · ${folios.length} folios</small></div>
    </div>
    <div class="acciones">
      <a class="btn primary" href="${pdfUrl()}" target="_blank" rel="noopener">📄 Ver PDF</a>
      <a class="btn ghost" href="${pdfUrl(null, true)}">⬇️ Descargar</a>
      <button class="btn ghost" id="compartir">🔗 Compartir</button>
      <button class="btn ghost" id="correo">✉️ Enviar al supervisor</button>
      <button class="btn ghost" id="copiar">📋 Copiar listado</button>
      <button class="btn ghost" id="csv">⬇️ CSV</button>
    </div>
    <div class="tabs">
      <button data-tab="acts" class="${tab === 'acts' ? 'on' : ''}">Actividades y folios</button>
      <button data-tab="pdf" class="${tab === 'pdf' ? 'on' : ''}">Reporte PDF</button>
      <button data-tab="hist" class="${tab === 'hist' ? 'on' : ''}">Historial (${v.reportes.length})</button>
    </div>
    <section class="tab" data-panel="acts" ${tab === 'acts' ? '' : 'hidden'}>
      ${d.observaciones ? `<div class="obs"><b>Observaciones del recorrido</b><p>${esc(d.observaciones)}</p></div>` : ''}
      <div class="zona-bloque general">
        <h3>Folios generales de la visita</h3>
        <div class="folios">${foliosDe(null).map(chipFolio).join('')}</div>
        ${formFolio(null)}
      </div>
      ${d.zonas.map((z, zi) => `
        <div class="zona-bloque">
          <h3>${z.icono || ''} ${zi + 1}. ${esc(z.nombre)} <small>${z.actividades.length} actividades</small></h3>
          ${z.actividades.map((a, ai) => `
            <div class="act">
              <div class="act-num">${zi + 1}.${ai + 1}</div>
              <div class="act-body">
                <div class="act-top"><b>${esc(a.descripcion)}</b><span class="prio ${a.prioridad.toLowerCase()}">${a.prioridad}</span></div>
                <p>${esc(a.especialidad)}${a.cantidad ? ` · ${esc(a.cantidad)} ${esc(a.unidad)}` : ''}${a.notas ? ` · <i>${esc(a.notas)}</i>` : ''}</p>
                ${a.fotos.length ? `<div class="fotos">${a.fotos.map(f => `<img loading="lazy" src="${fotoUrl(f)}" data-zoom="${fotoUrl(f)}" alt="">`).join('')}</div>` : ''}
                <div class="folios">${foliosDe(a.id).map(chipFolio).join('')}</div>
                ${formFolio(a.id)}
              </div>
            </div>`).join('') || '<p class="vacio-sm">Sin actividades en esta zona.</p>'}
          ${z.fotos.length ? `<div class="fotos gen">${z.fotos.map(f => `<img loading="lazy" src="${fotoUrl(f)}" data-zoom="${fotoUrl(f)}" alt="">`).join('')}</div>` : ''}
        </div>`).join('')}
    </section>
    <section class="tab" data-panel="pdf" ${tab === 'pdf' ? '' : 'hidden'}>
      <iframe class="visor" src="${tab === 'pdf' ? pdfUrl() : ''}" data-src="${pdfUrl()}" title="Reporte PDF"></iframe>
    </section>
    <section class="tab" data-panel="hist" ${tab === 'hist' ? '' : 'hidden'}>
      <ul class="hist">${v.reportes.map(r => `<li><b>Versión ${r.version}</b><span>${fechaHora(r.recibido)}</span><a href="${pdfUrl(r.version)}" target="_blank" rel="noopener">Abrir PDF</a></li>`).join('')}</ul>
    </section>`;

  // listado plano para consulta / generación de folios
  const filas = d.zonas.flatMap((z, zi) => z.actividades.map((a, ai) => ({
    n: `${zi + 1}.${ai + 1}`, zona: z.nombre, act: a.descripcion, esp: a.especialidad, prio: a.prioridad,
    cant: [a.cantidad, a.unidad].filter(Boolean).join(' '), notas: a.notas || '',
    folios: foliosDe(a.id).map(f => f.folio).join(', '),
  })));
  const encab = ['#', 'Zona', 'Actividad', 'Especialidad', 'Prioridad', 'Cantidad', 'Notas', 'Folios'];

  el.querySelector('#volver').onclick = () => document.body.classList.remove('ver-detalle');
  el.querySelector('#estado').onchange = async e => {
    await api(`/api/visitas/${v.id}`, { method: 'PATCH', body: JSON.stringify({ estado: e.target.value }) });
    toast('Estado actualizado', 'ok'); cargarLista();
  };
  el.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => {
    tab = b.dataset.tab;
    el.querySelectorAll('[data-tab]').forEach(x => x.classList.toggle('on', x === b));
    el.querySelectorAll('[data-panel]').forEach(p => p.hidden = p.dataset.panel !== tab);
    const fr = el.querySelector('.visor');
    if (tab === 'pdf' && !fr.getAttribute('src')) fr.src = fr.dataset.src;
  });
  el.querySelector('#compartir').onclick = async () => {
    const texto = `Reporte de visita ${v.cr ? 'CR ' + v.cr + ' ' : ''}${v.sucursal} (${fecha(v.fecha)})`;
    if (navigator.share) {
      try { await navigator.share({ title: texto, text: texto, url: v.enlace }); return; } catch (e) { if (e.name === 'AbortError') return; }
    }
    await navigator.clipboard.writeText(v.enlace);
    toast('Enlace del PDF copiado', 'ok');
  };
  el.querySelector('#correo').onclick = () => {
    const asunto = `Reporte de visita ${v.cr ? 'CR ' + v.cr + ' ' : ''}${v.sucursal} – ${fecha(v.fecha)}`;
    const lista = filas.map(f => `${f.n} [${f.prio}] ${f.zona}: ${f.act}${f.folios ? ' — Folio ' + f.folios : ''}`).join('\n');
    const cuerpo = `Hola ${v.supervisor || ''},\n\nCompartimos el reporte del recorrido en ${v.sucursal}${v.cr ? ' (CR ' + v.cr + ')' : ''} del ${fecha(v.fecha)}.\n\nReporte PDF: ${v.enlace}\n\nActividades registradas:\n${lista}\n\nSaludos.`;
    location.href = `mailto:${encodeURIComponent(v.supervisor_email || '')}?subject=${encodeURIComponent(asunto)}&body=${encodeURIComponent(cuerpo)}`;
  };
  el.querySelector('#copiar').onclick = async () => {
    const tsv = [encab, ...filas.map(f => Object.values(f))].map(r => r.join('\t')).join('\n');
    await navigator.clipboard.writeText(tsv);
    toast('Listado copiado: pégalo en Excel o en el sistema de folios', 'ok');
  };
  el.querySelector('#csv').onclick = () => {
    const q = s => `"${String(s).replace(/"/g, '""')}"`;
    const csv = '﻿' + [encab, ...filas.map(f => Object.values(f))].map(r => r.map(q).join(',')).join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    a.download = `Actividades_${v.cr || v.sucursal}_${v.fecha}.csv`;
    a.click();
  };
  el.querySelectorAll('.addfolio').forEach(f => f.onsubmit = async e => {
    e.preventDefault();
    const folio = f.folio.value.trim();
    const act = f.dataset.act || null;
    const desc = act ? d.zonas.flatMap(z => z.actividades).find(a => a.id === act)?.descripcion : 'Folio general de la visita';
    await api(`/api/visitas/${v.id}/folios`, { method: 'POST', body: JSON.stringify({ folio, actividad_id: act, descripcion: desc }) });
    toast(`Folio ${folio} relacionado`, 'ok');
    await pintarDetalle(); cargarLista();
  });
  el.querySelectorAll('[data-delfolio]').forEach(b => b.onclick = async () => {
    if (!confirm('¿Quitar este folio de la visita?')) return;
    await api(`/api/folios/${b.dataset.delfolio}`, { method: 'DELETE' });
    await pintarDetalle(); cargarLista();
  });
  el.querySelectorAll('[data-estatus]').forEach(s => s.onchange = async () => {
    await api(`/api/folios/${s.dataset.estatus}`, { method: 'PATCH', body: JSON.stringify({ estatus: s.value }) });
    toast('Estatus del folio actualizado', 'ok');
  });
  el.querySelectorAll('[data-zoom]').forEach(img => img.onclick = () => {
    const lb = document.createElement('div');
    lb.className = 'lightbox';
    lb.innerHTML = `<img src="${img.dataset.zoom}" alt="">`;
    lb.onclick = () => lb.remove();
    document.body.appendChild(lb);
  });
}

// ---------- notificaciones ----------
async function cargarNotif() {
  const n = await api('/api/notificaciones?limite=30');
  const badge = document.getElementById('badge');
  badge.hidden = !n.no_leidas;
  badge.textContent = n.no_leidas > 99 ? '99+' : n.no_leidas;
  document.title = (n.no_leidas ? `(${n.no_leidas}) ` : '') + 'Ordena · Reportes de visita';
  document.getElementById('notifLista').innerHTML = n.items.length ? n.items.map(i => `
    <button class="ni ${i.leida ? '' : 'nueva'}" data-v="${i.visita_id}">
      <span>${i.tipo === 'reenvio' ? '🔁' : '📥'}</span>
      <div><p>${esc(i.mensaje)}</p><small>${fechaHora(i.creada)}</small></div>
    </button>`).join('') : '<p class="vacio-sm">Sin notificaciones.</p>';

  if (ultimasNoLeidas !== null && n.no_leidas > ultimasNoLeidas) {
    const nuevo = n.items.find(i => !i.leida);
    toast('🔔 ' + (nuevo?.mensaje || 'Nuevo reporte de visita'));
    if ('Notification' in window && Notification.permission === 'granted' && nuevo) {
      const nt = new Notification('Ordena · Reporte de visita', { body: nuevo.mensaje, icon: '../campo/icon-192.png', tag: 'visita-' + nuevo.visita_id });
      nt.onclick = () => { window.focus(); abrir(nuevo.visita_id); };
    }
    cargarLista();
  }
  ultimasNoLeidas = n.no_leidas;
}

const panel = document.getElementById('notif');
document.getElementById('campana').onclick = e => {
  e.stopPropagation();
  panel.hidden = !panel.hidden;
  if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission();
};
document.addEventListener('click', e => { if (!panel.hidden && !panel.contains(e.target)) panel.hidden = true; });
document.getElementById('notifLista').onclick = e => {
  const b = e.target.closest('[data-v]'); if (!b) return;
  panel.hidden = true; abrir(b.dataset.v);
};
document.getElementById('leerTodas').onclick = async () => {
  await api('/api/notificaciones/leer', { method: 'POST', body: JSON.stringify({ todas: true }) });
  cargarNotif(); cargarLista();
};
document.getElementById('cfg').onclick = () => {
  const url = prompt('Dirección del servidor de Ordena (deja vacío para usar este mismo):', localStorage.getItem('ordena.api') || '');
  if (url === null) return;
  url.trim() ? localStorage.setItem('ordena.api', url.trim()) : localStorage.removeItem('ordena.api');
  pedirClave();
  location.reload();
};

async function cargarTodo() {
  try {
    await Promise.all([cargarLista(), cargarNotif()]);
    if (seleccion) await abrir(seleccion);
  } catch (e) { toast(e.message, 'error'); }
}
cargarTodo();
setInterval(() => cargarNotif().catch(() => { }), 20000);
