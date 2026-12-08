import { db } from './db.js';
import {
  ZONAS_BASE, ESPECIALIDADES, PRIORIDADES, UNIDADES, TIPOS_VISITA,
  nuevaVisita, nuevaZona, nuevaActividad, contar, fechaLarga, fechaHora, hoyISO, uid,
} from './model.js';
import { abrirEditor, comprimir } from './annotator.js';
import { generarPDF, nombrePDF } from './pdf.js';
import { enviarAOrdena, consultarFolios, probarConexion, configApi } from './api.js';

const $app = document.getElementById('app');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const PRIO_CLASE = { Alta: 'alta', Media: 'media', Baja: 'baja' };

// ---------- utilidades de UI ----------
let urls = [];
function urlDe(blob) { const u = URL.createObjectURL(blob); urls.push(u); return u; }
function liberarUrls() { urls.forEach(u => URL.revokeObjectURL(u)); urls = []; }

export function toast(msg, tipo = '') {
  const t = document.createElement('div');
  t.className = `toast ${tipo}`;
  t.textContent = msg;
  document.body.appendChild(t);
  requestAnimationFrame(() => t.classList.add('in'));
  setTimeout(() => { t.classList.remove('in'); setTimeout(() => t.remove(), 300); }, 3200);
}

function hoja(html, { clase = '' } = {}) {
  const fondo = document.createElement('div');
  fondo.className = 'sheet-bg';
  fondo.innerHTML = `<div class="sheet ${clase}" role="dialog"><div class="sheet-grip"></div>${html}</div>`;
  document.body.appendChild(fondo);
  document.body.classList.add('no-scroll');
  requestAnimationFrame(() => fondo.classList.add('in'));
  const cerrar = () => {
    fondo.classList.remove('in');
    document.body.classList.remove('no-scroll');
    setTimeout(() => fondo.remove(), 250);
  };
  fondo.addEventListener('click', e => { if (e.target === fondo || e.target.closest('[data-cerrar]')) cerrar(); });
  return { el: fondo.querySelector('.sheet'), cerrar };
}

function progreso(texto) {
  const el = document.createElement('div');
  el.className = 'progreso';
  el.innerHTML = `<div class="progreso-card"><div class="spinner"></div><p>${esc(texto)}</p><div class="barra"><i></i></div></div>`;
  document.body.appendChild(el);
  return {
    set(p, t) { el.querySelector('i').style.width = Math.round(p * 100) + '%'; if (t) el.querySelector('p').textContent = t; },
    fin() { el.remove(); },
  };
}

function appbar(titulo, sub = '', atras = '#/', acciones = '') {
  return `<header class="appbar">
    <a class="icon-btn" href="${atras}" aria-label="Regresar">←</a>
    <div class="appbar-t"><h1>${esc(titulo)}</h1>${sub ? `<p>${esc(sub)}</p>` : ''}</div>
    ${acciones}
  </header>`;
}

async function catalogoZonas() {
  return [...ZONAS_BASE, ...(await db.getConfig('zonasExtra', []))];
}

function elegirFotos(multiple = true) {
  return new Promise(resolve => {
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*'; inp.multiple = multiple;
    inp.onchange = () => resolve([...inp.files]);
    inp.click();
  });
}

// ---------- rutas ----------
const rutas = [
  [/^#?\/?$/, inicio],
  [/^#\/nueva$/, () => formularioVisita()],
  [/^#\/ajustes$/, ajustes],
  [/^#\/v\/([\w-]+)$/, visitaView],
  [/^#\/v\/([\w-]+)\/datos$/, id => formularioVisita(id)],
  [/^#\/v\/([\w-]+)\/z\/([\w-]+)$/, zonaView],
  [/^#\/v\/([\w-]+)\/reporte$/, reporteView],
];

async function router() {
  liberarUrls();
  const h = location.hash || '#/';
  for (const [re, fn] of rutas) {
    const m = h.match(re);
    if (m) { await fn(...m.slice(1)); window.scrollTo(0, 0); return; }
  }
  location.hash = '#/';
}
window.addEventListener('hashchange', router);

// ---------- Inicio ----------
async function inicio() {
  const visitas = await db.getVisitas();
  const tecnico = await db.getConfig('tecnico', '');
  const tab = sessionStorage.getItem('tab') || 'borrador';
  const enCurso = visitas.filter(v => v.estado === 'borrador');
  const enviadas = visitas.filter(v => v.estado !== 'borrador');
  const lista = tab === 'borrador' ? enCurso : enviadas;

  $app.innerHTML = `
    <header class="hero">
      <div class="hero-top">
        <span class="marca">ORDENA <small>Campo</small></span>
        <a class="icon-btn light" href="#/ajustes" aria-label="Ajustes">⚙︎</a>
      </div>
      <p class="hola">${tecnico ? `Hola, ${esc(tecnico.split(' ')[0])} 👋` : 'Bienvenido 👋'}</p>
      <h1>Levantamientos de sucursal</h1>
      <a class="btn accent big" href="#/nueva">＋ Nueva visita</a>
    </header>
    <main class="wrap">
      ${!tecnico ? `<a class="aviso" href="#/ajustes">Configura tu nombre y la conexión con Ordena en <b>Ajustes</b> →</a>` : ''}
      <div class="tabs">
        <button data-tab="borrador" class="${tab === 'borrador' ? 'on' : ''}">En curso <b>${enCurso.length}</b></button>
        <button data-tab="enviada" class="${tab !== 'borrador' ? 'on' : ''}">Enviadas <b>${enviadas.length}</b></button>
      </div>
      <div class="lista">
        ${lista.length ? lista.map(tarjetaVisita).join('') : `<div class="vacio"><div>🗂️</div><p>${tab === 'borrador' ? 'No tienes visitas en curso.<br>Toca <b>Nueva visita</b> para empezar el recorrido.' : 'Aún no has enviado reportes.'}</p></div>`}
      </div>
    </main>`;
  $app.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { sessionStorage.setItem('tab', b.dataset.tab); inicio(); });
}

function tarjetaVisita(v) {
  const c = contar(v);
  const ult = v.envios[v.envios.length - 1];
  return `<a class="card visita" href="#/v/${v.id}">
    <div class="card-top">
      <div><h3>${esc(v.sucursal.nombre)}</h3><p>${v.sucursal.cr ? 'CR ' + esc(v.sucursal.cr) + ' · ' : ''}${fechaLarga(v.fecha)}</p></div>
      <span class="pill ${v.estado === 'borrador' ? 'gris' : 'ok'}">${v.estado === 'borrador' ? 'En curso' : 'Enviada'}</span>
    </div>
    <p class="tipo">${esc(v.tipo)} · <span class="mono">${esc(v.folio)}</span></p>
    <div class="stats">
      <span>📍 ${c.zonas} zonas</span><span>📝 ${c.actividades} act.</span><span>📷 ${c.fotos}</span>
      ${c.prio.Alta ? `<span class="pill alta sm">${c.prio.Alta} alta</span>` : ''}
    </div>
    ${ult ? `<p class="ult">Último envío ${fechaHora(ult.fecha)}${v.sync ? ` · Ordena v${v.sync.version}` : ' · <b class="warn-t">pendiente en Ordena</b>'}</p>` : ''}
    ${(v.folios || []).length ? `<p class="ult">🔗 ${v.folios.length} folio(s) relacionados</p>` : ''}
  </a>`;
}

// ---------- Alta / edición de visita ----------
async function formularioVisita(id) {
  const v = id ? await db.getVisita(id) : null;
  const tecnico = await db.getConfig('tecnico', '');
  const empresa = await db.getConfig('empresa', '');
  const zonas = await catalogoZonas();
  const preselect = new Set(['Fachada', 'Patio público', 'Cajeros automáticos', 'Cocineta', 'Baños']);

  $app.innerHTML = `
    ${appbar(v ? 'Datos de la visita' : 'Nueva visita', v ? v.folio : 'Datos generales del recorrido', v ? `#/v/${v.id}` : '#/')}
    <main class="wrap">
      <form id="f" class="form" autocomplete="off">
        <section class="card">
          <h2>Sucursal</h2>
          <div class="grid2">
            <label>CR / Determinante<input name="cr" inputmode="numeric" value="${esc(v?.sucursal.cr)}" placeholder="Ej. 1234"></label>
            <label>Fecha<input name="fecha" type="date" required value="${esc(v?.fecha || hoyISO())}"></label>
          </div>
          <label>Nombre de la sucursal<input name="nombre" required value="${esc(v?.sucursal.nombre)}" placeholder="Ej. Polanco Masaryk"></label>
          <label>Dirección<input name="direccion" value="${esc(v?.sucursal.direccion)}" placeholder="Calle, colonia, ciudad"></label>
          <label>Tipo de visita<select name="tipo">${TIPOS_VISITA.map(t => `<option ${v?.tipo === t ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
        </section>
        <section class="card">
          <h2>Participantes</h2>
          <div class="grid2">
            <label>Técnico / Elaboró<input name="tecnico" required value="${esc(v?.tecnico || tecnico)}"></label>
            <label>Empresa<input name="empresa" value="${esc(v?.empresa || empresa)}"></label>
          </div>
          <label>Supervisor BBVA<input name="supNombre" value="${esc(v?.supervisor.nombre)}" placeholder="Nombre completo"></label>
          <div class="grid2">
            <label>Correo del supervisor<input name="supEmail" type="email" inputmode="email" value="${esc(v?.supervisor.email)}" placeholder="nombre@bbva.com"></label>
            <label>Con copia (CC)<input name="cc" inputmode="email" value="${esc(v?.supervisor.cc)}" placeholder="opcional, separados por coma"></label>
          </div>
        </section>
        ${v ? '' : `<section class="card">
          <h2>Zonas a recorrer</h2>
          <p class="hint">Selecciona las áreas; podrás agregar más durante el recorrido.</p>
          <div class="chips" id="zonas">${zonas.map(z => `<button type="button" class="chip ${preselect.has(z.nombre) ? 'on' : ''}" data-n="${esc(z.nombre)}" data-i="${esc(z.icono)}">${z.icono} ${esc(z.nombre)}</button>`).join('')}</div>
        </section>`}
        <div class="sticky-bottom"><button class="btn primary big" type="submit">${v ? 'Guardar cambios' : 'Comenzar recorrido →'}</button></div>
      </form>
    </main>`;

  $app.querySelectorAll('#zonas .chip').forEach(c => c.onclick = () => c.classList.toggle('on'));
  $app.querySelector('#f').onsubmit = async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    await db.setConfig('tecnico', d.tecnico);
    if (d.empresa) await db.setConfig('empresa', d.empresa);
    if (v) {
      Object.assign(v, { fecha: d.fecha, tipo: d.tipo, tecnico: d.tecnico, empresa: d.empresa });
      v.sucursal = { cr: d.cr, nombre: d.nombre, direccion: d.direccion };
      v.supervisor = { nombre: d.supNombre, email: d.supEmail, cc: d.cc };
      await db.putVisita(v);
      toast('Datos actualizados');
      location.hash = `#/v/${v.id}`;
    } else {
      d.zonas = [...$app.querySelectorAll('#zonas .chip.on')].map(c => ({ nombre: c.dataset.n, icono: c.dataset.i }));
      const nv = nuevaVisita(d);
      await db.putVisita(nv);
      location.hash = `#/v/${nv.id}`;
    }
  };
}

// ---------- Visita: zonas ----------
async function visitaView(id) {
  const v = await db.getVisita(id);
  if (!v) return (location.hash = '#/');
  const fotos = Object.fromEntries((await db.getFotosDeVisita(id)).map(f => [f.id, f]));
  const c = contar(v);

  $app.innerHTML = `
    ${appbar(v.sucursal.nombre, `${v.sucursal.cr ? 'CR ' + v.sucursal.cr + ' · ' : ''}${fechaLarga(v.fecha)}`, '#/',
      `<button class="icon-btn" id="menu" aria-label="Más opciones">⋮</button>`)}
    <main class="wrap con-barra">
      <div class="kpis">
        <div><b>${c.zonas}</b><span>Zonas</span></div>
        <div><b>${c.actividades}</b><span>Actividades</span></div>
        <div><b>${c.fotos}</b><span>Fotos</span></div>
        <div class="k-alta"><b>${c.prio.Alta}</b><span>Alta</span></div>
      </div>
      ${(v.folios || []).length ? `<div class="aviso ok">🔗 Ordena relacionó <b>${v.folios.length}</b> folio(s) a esta visita</div>` : ''}
      <h2 class="sec">Zonas / áreas</h2>
      <div class="zonas">
        ${v.zonas.map(z => {
          const ids = [...z.actividades.flatMap(a => a.fotos), ...z.fotos];
          const ult = ids.map(i => fotos[i]).filter(Boolean).pop();
          const p = { Alta: 0, Media: 0, Baja: 0 };
          z.actividades.forEach(a => p[a.prioridad]++);
          return `<a class="zona" href="#/v/${v.id}/z/${z.id}">
            <div class="zona-img" ${ult ? `style="background-image:url(${urlDe(ult.anotada || ult.original)})"` : ''}>${ult ? '' : `<span>${z.icono}</span>`}</div>
            <div class="zona-info">
              <h3>${z.icono} ${esc(z.nombre)}</h3>
              <p>${z.actividades.length} act. · ${ids.length} fotos</p>
              <div class="dots">${PRIORIDADES.map(k => p[k] ? `<i class="${PRIO_CLASE[k]}">${p[k]}</i>` : '').join('')}</div>
            </div>
          </a>`;
        }).join('')}
        <button class="zona nueva" id="addZona"><span>＋</span>Agregar zona</button>
      </div>
    </main>
    <nav class="barra">
      <a class="btn ghost" href="#/v/${v.id}/datos">📋 Datos</a>
      <a class="btn primary" href="#/v/${v.id}/reporte">📄 Reporte y envío</a>
    </nav>`;

  $app.querySelector('#addZona').onclick = () => agregarZona(v);
  $app.querySelector('#menu').onclick = () => {
    const h = hoja(`<h3>${esc(v.sucursal.nombre)}</h3>
      <button class="item" data-a="datos">📋 Editar datos de la visita</button>
      <button class="item" data-a="reporte">📄 Reporte y envío</button>
      <button class="item danger" data-a="borrar">🗑 Eliminar visita de este dispositivo</button>`);
    h.el.onclick = async e => {
      const a = e.target.closest('[data-a]')?.dataset.a;
      if (!a) return;
      h.cerrar();
      if (a === 'datos') location.hash = `#/v/${v.id}/datos`;
      if (a === 'reporte') location.hash = `#/v/${v.id}/reporte`;
      if (a === 'borrar' && confirm('¿Eliminar la visita y todas sus fotos de este dispositivo? (Lo enviado a Ordena se conserva)')) {
        await db.deleteVisita(v.id); toast('Visita eliminada'); location.hash = '#/';
      }
    };
  };
  actualizarFolios(v);
}

async function actualizarFolios(v) {
  if (!v.sync || !navigator.onLine) return;
  try {
    const r = await consultarFolios(v.id);
    if (!r) return;
    const antes = JSON.stringify(v.folios || []);
    if (antes !== JSON.stringify(r.folios)) {
      v.folios = r.folios;
      await db.putVisita(v);
      if (r.folios.length) toast(`Ordena actualizó los folios de esta visita (${r.folios.length})`, 'ok');
    }
  } catch { /* sin conexión: se consulta después */ }
}

async function agregarZona(v, alGuardar) {
  const catalogo = await catalogoZonas();
  const usadas = new Set(v.zonas.map(z => z.nombre));
  const ICONOS = ['📍', '🏢', '🚪', '🪑', '🧯', '💡', '❄️', '🚿', '🧱', '🪜', '🛗', '🗄️', '🌳', '🧹'];
  const h = hoja(`
    <h3>Agregar zona</h3>
    <div class="chips">${catalogo.filter(z => !usadas.has(z.nombre)).map(z => `<button class="chip" data-n="${esc(z.nombre)}" data-i="${esc(z.icono)}">${z.icono} ${esc(z.nombre)}</button>`).join('') || '<p class="hint">Ya agregaste todas las zonas del catálogo.</p>'}</div>
    <h4>O crea una nueva</h4>
    <div class="chips iconos">${ICONOS.map((i, k) => `<button class="chip ${k ? '' : 'on'}" data-ico="${i}">${i}</button>`).join('')}</div>
    <div class="fila"><input id="nz" placeholder="Nombre de la zona, ej. Sala de juntas"><button class="btn primary" id="crear">Agregar</button></div>
    <label class="check"><input type="checkbox" id="cat" checked> Guardar en mi catálogo de zonas</label>`);
  let icono = ICONOS[0];
  const listo = async (nombre, ico) => {
    const z = nuevaZona(nombre, ico);
    v.zonas.push(z);
    await db.putVisita(v);
    h.cerrar();
    toast(`Zona «${nombre}» agregada`);
    alGuardar ? alGuardar(z) : visitaView(v.id);
  };
  h.el.onclick = async e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.n) return listo(b.dataset.n, b.dataset.i);
    if (b.dataset.ico) { icono = b.dataset.ico; h.el.querySelectorAll('[data-ico]').forEach(x => x.classList.toggle('on', x === b)); return; }
    if (b.id === 'crear') {
      const nombre = h.el.querySelector('#nz').value.trim();
      if (!nombre) return h.el.querySelector('#nz').focus();
      if (h.el.querySelector('#cat').checked) {
        const extra = await db.getConfig('zonasExtra', []);
        if (!catalogo.some(z => z.nombre.toLowerCase() === nombre.toLowerCase())) await db.setConfig('zonasExtra', [...extra, { nombre, icono }]);
      }
      listo(nombre, icono);
    }
  };
}

// ---------- Zona: actividades y fotos ----------
async function zonaView(vid, zid) {
  const v = await db.getVisita(vid);
  const z = v?.zonas.find(x => x.id === zid);
  if (!z) return (location.hash = vid ? `#/v/${vid}` : '#/');
  const fotos = Object.fromEntries((await db.getFotosDeVisita(vid)).map(f => [f.id, f]));
  const zi = v.zonas.indexOf(z) + 1;
  const tira = (ids, destino) => `<div class="tira">
      ${ids.map((fid, i) => fotos[fid] ? `<button class="thumb" data-foto="${fid}" style="background-image:url(${urlDe(fotos[fid].anotada || fotos[fid].original)})">${fotos[fid].shapes?.length ? '<i>✎</i>' : ''}<em>${i + 1}</em></button>` : '').join('')}
      <button class="thumb add" data-addfoto="${destino}"><span>📷</span>Foto</button>
    </div>`;

  $app.innerHTML = `
    ${appbar(`${z.icono} ${z.nombre}`, v.sucursal.nombre, `#/v/${v.id}`, `<button class="icon-btn" id="menuZona" aria-label="Opciones de zona">⋮</button>`)}
    <main class="wrap con-barra">
      <h2 class="sec">Actividades <span class="cuenta">${z.actividades.length}</span></h2>
      ${z.actividades.length ? '' : `<div class="vacio sm"><p>Registra cada hallazgo como una actividad y relaciónale sus fotos.</p></div>`}
      <div class="acts">
        ${z.actividades.map((a, i) => {
          const fol = (v.folios || []).filter(f => f.actividad_id === a.id);
          return `<article class="card act">
            <div class="act-h" data-edit="${a.id}">
              <span class="num">${zi}.${i + 1}</span>
              <div class="act-t">
                <h3>${esc(a.descripcion)}</h3>
                <p>${esc(a.especialidad)}${a.cantidad ? ` · ${esc(a.cantidad)} ${esc(a.unidad)}` : ''}</p>
                ${a.notas ? `<p class="notas">${esc(a.notas)}</p>` : ''}
                ${fol.map(f => `<span class="pill folio">🔗 ${esc(f.folio)}${f.estatus ? ' · ' + esc(f.estatus) : ''}</span>`).join(' ')}
              </div>
              <span class="pill ${PRIO_CLASE[a.prioridad]}">${a.prioridad}</span>
            </div>
            ${tira(a.fotos, a.id)}
          </article>`;
        }).join('')}
      </div>
      <button class="btn primary big" id="addAct">＋ Agregar actividad</button>
      <h2 class="sec">Fotos generales de la zona <span class="cuenta">${z.fotos.length}</span></h2>
      <div class="card">${tira(z.fotos, 'zona')}</div>
    </main>
    <nav class="barra">
      <a class="btn ghost" href="#/v/${v.id}">← Zonas</a>
      <button class="btn primary" id="camara">📷 Foto rápida</button>
    </nav>`;

  const recargar = () => zonaView(vid, zid);
  $app.querySelector('#addAct').onclick = () => hojaActividad(v, z, null, recargar);
  $app.querySelector('#camara').onclick = () => tomarFotos(v, z, 'zona', recargar);
  $app.querySelectorAll('[data-edit]').forEach(el => el.onclick = () => hojaActividad(v, z, z.actividades.find(a => a.id === el.dataset.edit), recargar));
  $app.querySelectorAll('[data-addfoto]').forEach(b => b.onclick = () => tomarFotos(v, z, b.dataset.addfoto, recargar));
  $app.querySelectorAll('[data-foto]').forEach(b => b.onclick = () => hojaFoto(v, z, fotos[b.dataset.foto], recargar));
  $app.querySelector('#menuZona').onclick = () => {
    const h = hoja(`<h3>${z.icono} ${esc(z.nombre)}</h3>
      <button class="item" data-a="renombrar">✏️ Renombrar zona</button>
      <button class="item" data-a="subir">⬆️ Mover hacia arriba en el reporte</button>
      <button class="item danger" data-a="borrar">🗑 Eliminar zona</button>`);
    h.el.onclick = async e => {
      const a = e.target.closest('[data-a]')?.dataset.a;
      if (!a) return;
      h.cerrar();
      const i = v.zonas.indexOf(z);
      if (a === 'renombrar') {
        const n = prompt('Nuevo nombre de la zona', z.nombre);
        if (n && n.trim()) { z.nombre = n.trim(); await db.putVisita(v); recargar(); }
      }
      if (a === 'subir' && i > 0) { v.zonas.splice(i - 1, 0, v.zonas.splice(i, 1)[0]); await db.putVisita(v); toast('Orden actualizado'); recargar(); }
      if (a === 'borrar') {
        const total = z.actividades.length + z.fotos.length;
        if (total && !confirm(`La zona tiene ${z.actividades.length} actividades y fotos. ¿Eliminarla?`)) return;
        for (const fid of [...z.fotos, ...z.actividades.flatMap(x => x.fotos)]) await db.deleteFoto(fid);
        v.zonas.splice(i, 1); await db.putVisita(v); location.hash = `#/v/${v.id}`;
      }
    };
  };
}

const SUGERENCIAS = [
  'Lámpara fundida', 'Plafón dañado / manchado', 'Filtración de agua', 'Pintura deteriorada', 'Equipo de A/A no enfría',
  'Fuga en WC / lavabo', 'Puerta no cierra correctamente', 'Vidrio estrellado', 'Contacto eléctrico dañado', 'Piso desprendido',
  'Señalética faltante', 'Impermeabilización requerida',
];

function hojaActividad(v, z, a, alGuardar) {
  const h = hoja(`
    <h3>${a ? 'Editar actividad' : 'Nueva actividad'}</h3>
    <form id="fa" class="form">
      <label>¿Qué se encontró / qué se requiere?<textarea name="descripcion" rows="2" required placeholder="Describe el hallazgo o la actividad">${esc(a?.descripcion)}</textarea></label>
      ${a ? '' : `<div class="chips mini">${SUGERENCIAS.map(s => `<button type="button" class="chip" data-sug="${esc(s)}">${esc(s)}</button>`).join('')}</div>`}
      <label>Especialidad<select name="especialidad">${ESPECIALIDADES.map(e => `<option ${a?.especialidad === e ? 'selected' : ''}>${e}</option>`).join('')}</select></label>
      <div class="lbl">Prioridad</div>
      <div class="seg">${PRIORIDADES.map(p => `<label class="${PRIO_CLASE[p]}"><input type="radio" name="prioridad" value="${p}" ${(a?.prioridad || 'Media') === p ? 'checked' : ''}><span>${p}</span></label>`).join('')}</div>
      <div class="grid2">
        <label>Cantidad<input name="cantidad" inputmode="decimal" value="${esc(a?.cantidad)}" placeholder="Ej. 3"></label>
        <label>Unidad<select name="unidad"><option value=""></option>${UNIDADES.map(u => `<option ${a?.unidad === u ? 'selected' : ''}>${u}</option>`).join('')}</select></label>
      </div>
      <label>Notas<textarea name="notas" rows="2" placeholder="Medidas, materiales, referencias…">${esc(a?.notas)}</textarea></label>
      <div class="acciones">
        ${a ? '<button type="button" class="btn ghost danger" data-a="borrar">Eliminar</button>' : ''}
        <button type="submit" class="btn ghost" data-a="guardar">Guardar</button>
        <button type="submit" class="btn primary" data-a="foto">Guardar y 📷</button>
      </div>
    </form>`);
  const f = h.el.querySelector('#fa');
  h.el.querySelectorAll('[data-sug]').forEach(b => b.onclick = () => { f.descripcion.value = b.dataset.sug; f.descripcion.focus(); });
  let accion = 'guardar';
  h.el.querySelectorAll('[data-a]').forEach(b => b.addEventListener('click', () => { accion = b.dataset.a; }));
  h.el.querySelector('[data-a=borrar]')?.addEventListener('click', async () => {
    if (!confirm('¿Eliminar esta actividad y sus fotos?')) return;
    for (const fid of a.fotos) await db.deleteFoto(fid);
    z.actividades = z.actividades.filter(x => x !== a);
    await db.putVisita(v); h.cerrar(); alGuardar();
  });
  f.onsubmit = async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(f));
    let act = a;
    if (a) Object.assign(a, d);
    else { act = nuevaActividad(d); z.actividades.push(act); }
    await db.putVisita(v);
    h.cerrar();
    if (accion === 'foto') await tomarFotos(v, z, act.id, alGuardar);
    else { toast('Actividad guardada'); alGuardar(); }
  };
}

async function tomarFotos(v, z, destino, alGuardar) {
  const archivos = await elegirFotos(true);
  if (!archivos.length) return;
  const lista = destino === 'zona' ? z.fotos : z.actividades.find(a => a.id === destino).fotos;
  const p = archivos.length > 1 ? progreso('Guardando fotos…') : null;
  const nuevas = [];
  for (const [i, file] of archivos.entries()) {
    const original = await comprimir(file);
    const foto = { id: uid(), visitaId: v.id, original, anotada: null, shapes: [], pie: '', creada: new Date().toISOString() };
    await db.putFoto(foto);
    lista.push(foto.id);
    nuevas.push(foto);
    p?.set((i + 1) / archivos.length);
  }
  p?.fin();
  await db.putVisita(v);
  if (nuevas.length === 1) await editarFoto(nuevas[0]);
  else toast(`${nuevas.length} fotos agregadas`);
  alGuardar();
}

async function editarFoto(foto) {
  const r = await abrirEditor({ original: foto.original, shapes: foto.shapes });
  if (!r) return false;
  foto.shapes = r.shapes;
  foto.anotada = r.shapes.length ? r.blob : null;
  await db.putFoto(foto);
  return true;
}

function hojaFoto(v, z, foto, alGuardar) {
  const destinos = [{ id: 'zona', t: 'Fotos generales de la zona' }, ...z.actividades.map((a, i) => ({ id: a.id, t: `${i + 1}. ${a.descripcion}` }))];
  const actual = z.fotos.includes(foto.id) ? 'zona' : z.actividades.find(a => a.fotos.includes(foto.id))?.id;
  const h = hoja(`
    <img class="preview" src="${urlDe(foto.anotada || foto.original)}" alt="">
    <label>Pie de foto<input id="pie" value="${esc(foto.pie)}" placeholder="Ej. Vista desde acceso principal"></label>
    <label>Relacionada con<select id="dest">${destinos.map(d => `<option value="${d.id}" ${d.id === actual ? 'selected' : ''}>${esc(d.t)}</option>`).join('')}</select></label>
    <div class="acciones">
      <button class="btn ghost danger" data-a="borrar">🗑</button>
      <button class="btn ghost" data-a="anotar">✏️ Anotar</button>
      <button class="btn primary" data-a="ok">Listo</button>
    </div>`);
  const guardarMeta = async () => {
    foto.pie = h.el.querySelector('#pie').value.trim();
    await db.putFoto(foto);
    const dest = h.el.querySelector('#dest').value;
    if (dest !== actual) {
      const quitar = l => { const i = l.indexOf(foto.id); if (i >= 0) l.splice(i, 1); };
      quitar(z.fotos); z.actividades.forEach(a => quitar(a.fotos));
      (dest === 'zona' ? z.fotos : z.actividades.find(a => a.id === dest).fotos).push(foto.id);
      await db.putVisita(v);
    }
  };
  h.el.onclick = async e => {
    const a = e.target.closest('[data-a]')?.dataset.a;
    if (!a) return;
    if (a === 'borrar') {
      if (!confirm('¿Eliminar esta foto?')) return;
      const quitar = l => { const i = l.indexOf(foto.id); if (i >= 0) l.splice(i, 1); };
      quitar(z.fotos); z.actividades.forEach(x => quitar(x.fotos));
      await db.deleteFoto(foto.id); await db.putVisita(v);
      h.cerrar(); alGuardar(); return;
    }
    await guardarMeta();
    h.cerrar();
    if (a === 'anotar') await editarFoto(foto);
    alGuardar();
  };
}

// ---------- Reporte y envío ----------
async function reporteView(id) {
  const v = await db.getVisita(id);
  if (!v) return (location.hash = '#/');
  const { url } = await configApi();
  const c = contar(v);
  const avisos = [];
  v.zonas.forEach(z => {
    if (!z.actividades.length && !z.fotos.length) avisos.push(`La zona «${z.nombre}» no tiene registros`);
    z.actividades.forEach(a => { if (!a.fotos.length) avisos.push(`«${a.descripcion}» (${z.nombre}) no tiene foto`); });
  });
  if (!v.supervisor.email) avisos.push('Falta el correo del supervisor BBVA');
  if (!url) avisos.push('No hay conexión con Ordena configurada (Ajustes): el reporte sólo se compartirá');

  $app.innerHTML = `
    ${appbar('Reporte y envío', `${v.sucursal.nombre} · ${v.folio}`, `#/v/${v.id}`)}
    <main class="wrap con-barra">
      <section class="card resumen">
        <div class="kpis">
          <div><b>${c.zonas}</b><span>Zonas</span></div><div><b>${c.actividades}</b><span>Actividades</span></div>
          <div><b>${c.fotos}</b><span>Fotos</span></div><div class="k-alta"><b>${c.prio.Alta}</b><span>Alta</span></div>
        </div>
        ${avisos.length ? `<ul class="avisos">${avisos.slice(0, 6).map(a => `<li>⚠️ ${esc(a)}</li>`).join('')}${avisos.length > 6 ? `<li>…y ${avisos.length - 6} más</li>` : ''}</ul>` : '<p class="ok-t">✓ Todo listo para enviar</p>'}
      </section>
      <section class="card form">
        <h2>Observaciones generales</h2>
        <textarea id="obs" rows="4" placeholder="Comentarios del recorrido, acuerdos con el supervisor, accesos, horarios…">${esc(v.observaciones)}</textarea>
      </section>
      <section class="card">
        <h2>Destinatario</h2>
        <p><b>${esc(v.supervisor.nombre || 'Supervisor BBVA')}</b><br><span class="hint">${esc(v.supervisor.email || 'sin correo')}${v.supervisor.cc ? ' · CC ' + esc(v.supervisor.cc) : ''}</span></p>
        <a href="#/v/${v.id}/datos" class="link">Cambiar destinatario →</a>
      </section>
      <section class="card">
        <h2>Historial de envíos</h2>
        ${v.envios.length ? `<ul class="historial">${[...v.envios].reverse().map(e => `<li><b>${fechaHora(e.fecha)}</b><span>${esc(e.canal)}${e.version ? ` · Ordena v${e.version}` : ''}</span></li>`).join('')}</ul>` : '<p class="hint">Todavía no se ha enviado este reporte.</p>'}
        ${v.sync ? `<p class="hint">Última versión recibida en Ordena: v${v.sync.version} (${fechaHora(v.sync.fecha)})</p>` : ''}
      </section>
      ${(v.folios || []).length ? `<section class="card"><h2>Folios relacionados en Ordena</h2><ul class="historial">${v.folios.map(f => `<li><b>${esc(f.folio)}</b><span>${esc(f.descripcion || '')}${f.estatus ? ' · ' + esc(f.estatus) : ''}</span></li>`).join('')}</ul></section>` : ''}
    </main>
    <nav class="barra">
      <button class="btn ghost" id="ver">👁 Ver PDF</button>
      <button class="btn primary" id="enviar">${v.envios.length ? '🔁 Reenviar' : '📤 Enviar'}</button>
    </nav>`;

  const obs = $app.querySelector('#obs');
  let t;
  obs.oninput = () => { clearTimeout(t); t = setTimeout(async () => { v.observaciones = obs.value; await db.putVisita(v); }, 400); };
  const guardarObs = async () => { clearTimeout(t); v.observaciones = obs.value; await db.putVisita(v); };

  $app.querySelector('#ver').onclick = async () => {
    await guardarObs();
    const pdf = await construirPDF(v);
    if (!pdf) return;
    const u = URL.createObjectURL(pdf);
    const win = window.open(u, '_blank');
    if (!win) descargar(pdf, nombrePDF(v));
    setTimeout(() => URL.revokeObjectURL(u), 60000);
  };
  $app.querySelector('#enviar').onclick = async () => { await guardarObs(); await enviar(v); };
}

async function construirPDF(v) {
  const p = progreso('Generando reporte PDF…');
  try {
    return await generarPDF(v, fid => db.getFoto(fid), x => p.set(x, `Integrando fotografías… ${Math.round(x * 100)}%`));
  } catch (e) {
    console.error(e); toast('No se pudo generar el PDF: ' + e.message, 'error'); return null;
  } finally { p.fin(); }
}

function descargar(blob, nombre) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = nombre;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}

async function enviar(v) {
  const pdf = await construirPDF(v);
  if (!pdf) return;
  const nombre = nombrePDF(v);
  const { url } = await configApi();
  let ordena = null, errorOrdena = null;
  if (url) {
    const p = progreso('Enviando a Ordena…');
    try { ordena = await enviarAOrdena(v, pdf, nombre); } catch (e) { errorOrdena = e.message; }
    p.fin();
  }
  if (ordena) {
    v.sync = { version: ordena.version, fecha: new Date().toISOString(), enlace: ordena.enlace };
    v.envios.push({ fecha: new Date().toISOString(), canal: 'Ordena', version: ordena.version });
  }
  v.estado = 'enviada';
  await db.putVisita(v);

  const c = contar(v);
  const enlace = ordena?.enlace || v.sync?.enlace || '';
  const asunto = `Reporte de visita ${v.sucursal.cr ? 'CR ' + v.sucursal.cr + ' ' : ''}${v.sucursal.nombre} – ${fechaLarga(v.fecha)}`;
  const cuerpo = [
    `Hola ${v.supervisor.nombre || ''},`.trim(), '',
    `Comparto el reporte del recorrido en sucursal ${v.sucursal.nombre}${v.sucursal.cr ? ' (CR ' + v.sucursal.cr + ')' : ''} del ${fechaLarga(v.fecha)}.`,
    `Se registraron ${c.actividades} actividades en ${c.zonas} zonas (${c.prio.Alta} de prioridad alta) con ${c.fotos} fotografías.`,
    enlace ? `\nConsulta el reporte en PDF: ${enlace}` : '\nAdjunto el reporte en PDF.',
    `\nFolio de visita: ${v.folio}`, '', 'Saludos,', v.tecnico, v.empresa,
  ].filter(x => x !== undefined).join('\n');

  const archivo = new File([pdf], nombre, { type: 'application/pdf' });
  const puedeCompartir = navigator.canShare?.({ files: [archivo] });
  const h = hoja(`
    <div class="listo">${ordena ? '✅' : errorOrdena ? '⚠️' : '📄'}</div>
    <h3 class="centro">Reporte listo</h3>
    <p class="centro hint">${ordena ? `Recibido en Ordena como versión ${ordena.version}.` : errorOrdena ? `No se pudo enviar a Ordena (${esc(errorOrdena)}). Reintenta con «Reenviar» cuando tengas señal.` : 'Comparte el PDF con el supervisor.'}</p>
    <div class="col">
      ${puedeCompartir ? '<button class="btn primary big" data-a="share">📤 Compartir PDF (WhatsApp, correo…)</button>' : ''}
      <button class="btn ${puedeCompartir ? 'ghost' : 'primary'} big" data-a="mail">✉️ Enviar por correo al supervisor</button>
      <button class="btn ghost big" data-a="desc">⬇️ Descargar PDF</button>
      <button class="btn ghost" data-cerrar>Cerrar</button>
    </div>`);
  h.el.onclick = async e => {
    const a = e.target.closest('[data-a]')?.dataset.a;
    if (!a) return;
    try {
      if (a === 'share') {
        await navigator.share({ files: [archivo], title: asunto, text: cuerpo });
        v.envios.push({ fecha: new Date().toISOString(), canal: 'Compartido desde el teléfono' });
      }
      if (a === 'mail') {
        if (!enlace) descargar(pdf, nombre);
        const to = encodeURIComponent(v.supervisor.email || '');
        location.href = `mailto:${to}?${v.supervisor.cc ? 'cc=' + encodeURIComponent(v.supervisor.cc) + '&' : ''}subject=${encodeURIComponent(asunto)}&body=${encodeURIComponent(cuerpo)}`;
        v.envios.push({ fecha: new Date().toISOString(), canal: `Correo a ${v.supervisor.email || 'supervisor'}` });
        if (!enlace) toast('Se descargó el PDF: adjúntalo al correo', 'ok');
      }
      if (a === 'desc') descargar(pdf, nombre);
      await db.putVisita(v);
    } catch (err) {
      if (err.name !== 'AbortError') toast('No se pudo compartir: ' + err.message, 'error');
    }
  };
  // al cerrar, refrescar historial
  const obs = new MutationObserver(() => { if (!document.body.contains(h.el)) { obs.disconnect(); reporteView(v.id); } });
  obs.observe(document.body, { childList: true });
}

// ---------- Ajustes ----------
async function ajustes() {
  const cfg = {
    tecnico: await db.getConfig('tecnico', ''), empresa: await db.getConfig('empresa', ''),
    apiUrl: await db.getConfig('apiUrl', ''), apiKey: await db.getConfig('apiKey', ''),
  };
  const extra = await db.getConfig('zonasExtra', []);
  let uso = '';
  try { const e = await navigator.storage.estimate(); uso = `${(e.usage / 1048576).toFixed(1)} MB usados en este dispositivo`; } catch { }

  $app.innerHTML = `
    ${appbar('Ajustes', 'Perfil, conexión y catálogos')}
    <main class="wrap">
      <form id="fc" class="form">
        <section class="card">
          <h2>Mi perfil</h2>
          <label>Nombre del técnico<input name="tecnico" value="${esc(cfg.tecnico)}"></label>
          <label>Empresa<input name="empresa" value="${esc(cfg.empresa)}"></label>
        </section>
        <section class="card">
          <h2>Conexión con Ordena</h2>
          <p class="hint">Los reportes enviados llegan a Ordena con notificación, PDF y fotos.</p>
          <label>Dirección de Ordena<input name="apiUrl" inputmode="url" value="${esc(cfg.apiUrl)}" placeholder="${esc(location.origin)}"></label>
          <label>Clave de acceso<input name="apiKey" type="password" value="${esc(cfg.apiKey)}" placeholder="La proporciona el administrador"></label>
          <button type="button" class="btn ghost" id="probar">Probar conexión</button>
        </section>
        <button class="btn primary big" type="submit">Guardar ajustes</button>
      </form>
      <section class="card">
        <h2>Mis zonas personalizadas</h2>
        ${extra.length ? `<div class="chips">${extra.map((z, i) => `<button class="chip quitar" data-i="${i}">${z.icono} ${esc(z.nombre)} ✕</button>`).join('')}</div>` : '<p class="hint">Las zonas que crees durante una visita aparecerán aquí.</p>'}
      </section>
      <p class="hint centro">${uso}</p>
    </main>`;

  $app.querySelector('#fc').onsubmit = async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    for (const [k, val] of Object.entries(d)) await db.setConfig(k, val.trim());
    toast('Ajustes guardados', 'ok');
    location.hash = '#/';
  };
  $app.querySelector('#probar').onclick = async () => {
    const f = $app.querySelector('#fc');
    await db.setConfig('apiUrl', f.apiUrl.value.trim());
    await db.setConfig('apiKey', f.apiKey.value.trim());
    try { await probarConexion(); toast('Conexión con Ordena correcta ✓', 'ok'); } catch (e) { toast(e.message, 'error'); }
  };
  $app.querySelectorAll('.quitar').forEach(b => b.onclick = async () => {
    extra.splice(+b.dataset.i, 1); await db.setConfig('zonasExtra', extra); ajustes();
  });
}

// ---------- arranque ----------
if ('serviceWorker' in navigator && location.protocol.startsWith('http')) {
  navigator.serviceWorker.register('sw.js').catch(() => { });
}
navigator.storage?.persist?.();
router();
