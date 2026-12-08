// Genera el reporte PDF de la visita (jsPDF + autotable, incluidos en /vendor para uso sin señal).
import { contar, fechaLarga, fechaHora } from './model.js';

function token(nombre, fallback) {
  const v = getComputedStyle(document.documentElement).getPropertyValue(nombre).trim();
  return /^#[0-9a-f]{6}$/i.test(v) ? v : fallback;
}
const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));

function blobADataURL(blob) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(r.result);
    r.onerror = reject;
    r.readAsDataURL(blob);
  });
}

async function prepararFoto(blob, max = 1200) {
  const url = URL.createObjectURL(blob);
  try {
    const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
    const esc = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
    const c = document.createElement('canvas');
    c.width = Math.round(img.naturalWidth * esc); c.height = Math.round(img.naturalHeight * esc);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return { data: c.toDataURL('image/jpeg', 0.78), w: c.width, h: c.height };
  } finally { URL.revokeObjectURL(url); }
}

/**
 * @param visita   objeto visita
 * @param getFoto  async (id) => registro de foto {anotada, original, pie}
 * @returns Blob (application/pdf)
 */
export async function generarPDF(visita, getFoto, onProgreso = () => {}) {
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF({ unit: 'mm', format: 'a4' });
  const BRAND = rgb(token('--brand', '#1F3C88'));
  const BRAND_SOFT = rgb(token('--brand-soft', '#E8EEFB'));
  const ACCENT = rgb(token('--accent', '#F5A524'));
  const PRIO = {
    Alta: rgb(token('--prio-alta', '#D64545')),
    Media: rgb(token('--prio-media', '#E08A00')),
    Baja: rgb(token('--prio-baja', '#1E9E6A')),
  };
  const GRIS = [90, 102, 119], TEXTO = [22, 32, 46];
  const W = 210, H = 297, M = 14, ANCHO = W - M * 2;
  const TOP = 30, BOTTOM = H - 16;
  const n = contar(visita);
  let y = TOP;

  const encabezado = () => {
    doc.setFillColor(...BRAND); doc.rect(0, 0, W, 20, 'F');
    doc.setFillColor(...ACCENT); doc.rect(0, 20, W, 1.2, 'F');
    doc.setTextColor(255); doc.setFont('helvetica', 'bold'); doc.setFontSize(13);
    doc.text('ORDENA', M, 12.5);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(9);
    doc.text('Reporte de levantamiento de sucursal', M + 24, 12.5);
    doc.setFont('helvetica', 'bold');
    doc.text(`${visita.sucursal.cr ? 'CR ' + visita.sucursal.cr + ' · ' : ''}${visita.sucursal.nombre}`, W - M, 12.5, { align: 'right' });
  };
  const nuevaPagina = () => { doc.addPage(); encabezado(); y = TOP; };
  const espacio = h => { if (y + h > BOTTOM) nuevaPagina(); };

  // ---------- Portada ----------
  encabezado();
  doc.setTextColor(...TEXTO); doc.setFont('helvetica', 'bold'); doc.setFontSize(20);
  doc.text('Reporte de visita', M, y + 6);
  doc.setFontSize(11); doc.setTextColor(...BRAND);
  doc.text(`${visita.tipo}  ·  Folio de visita ${visita.folio}`, M, y + 13);
  y += 20;

  doc.autoTable({
    startY: y, margin: { left: M, right: M }, theme: 'plain',
    styles: { fontSize: 9.5, cellPadding: { top: 1.8, bottom: 1.8, left: 3, right: 3 }, textColor: TEXTO },
    columnStyles: { 0: { fontStyle: 'bold', textColor: GRIS, cellWidth: 42 }, 2: { fontStyle: 'bold', textColor: GRIS, cellWidth: 36 } },
    body: [
      ['Sucursal', visita.sucursal.nombre, 'CR / Determinante', visita.sucursal.cr || '—'],
      ['Dirección', { content: visita.sucursal.direccion || '—', colSpan: 3 }],
      ['Fecha de visita', fechaLarga(visita.fecha), 'Elaboró', visita.tecnico || '—'],
      ['Supervisor BBVA', visita.supervisor.nombre || '—', 'Empresa', visita.empresa || '—'],
    ],
    didParseCell: d => { if (d.row.index % 2 === 0) d.cell.styles.fillColor = BRAND_SOFT; },
  });
  y = doc.lastAutoTable.finalY + 8;

  // Indicadores
  const kpis = [['Zonas', n.zonas], ['Actividades', n.actividades], ['Fotografías', n.fotos], ['Prioridad alta', n.prio.Alta]];
  const kw = (ANCHO - 9) / 4;
  kpis.forEach(([t, v], i) => {
    const x = M + i * (kw + 3);
    doc.setFillColor(...(i === 3 ? PRIO.Alta : BRAND)); doc.roundedRect(x, y, kw, 20, 2.5, 2.5, 'F');
    doc.setTextColor(255); doc.setFont('helvetica', 'bold'); doc.setFontSize(17);
    doc.text(String(v), x + 5, y + 10);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5);
    doc.text(t.toUpperCase(), x + 5, y + 16);
  });
  y += 28;

  // Resumen por zona
  doc.setTextColor(...TEXTO); doc.setFont('helvetica', 'bold'); doc.setFontSize(12);
  doc.text('Resumen por zona', M, y); y += 3;
  doc.autoTable({
    startY: y, margin: { left: M, right: M, top: TOP },
    didDrawPage: () => encabezado(),
    head: [['#', 'Zona / área', 'Actividades', 'Alta', 'Media', 'Baja', 'Fotos']],
    body: visita.zonas.map((z, i) => {
      const c = { Alta: 0, Media: 0, Baja: 0 };
      z.actividades.forEach(a => c[a.prioridad]++);
      const fotos = z.fotos.length + z.actividades.reduce((s, a) => s + a.fotos.length, 0);
      return [i + 1, z.nombre, z.actividades.length, c.Alta, c.Media, c.Baja, fotos];
    }),
    headStyles: { fillColor: BRAND, fontSize: 9 },
    styles: { fontSize: 9, halign: 'center' },
    columnStyles: { 1: { halign: 'left' } },
    alternateRowStyles: { fillColor: [247, 249, 252] },
  });
  y = doc.lastAutoTable.finalY + 8;

  if (visita.observaciones) {
    espacio(20);
    doc.setFont('helvetica', 'bold'); doc.setFontSize(12); doc.text('Observaciones generales', M, y); y += 6;
    doc.setFont('helvetica', 'normal'); doc.setFontSize(10);
    const lineas = doc.splitTextToSize(visita.observaciones, ANCHO);
    lineas.forEach(l => { espacio(5); doc.text(l, M, y); y += 5; });
    y += 4;
  }

  // Listado de actividades (consulta rápida para operaciones / generación de folios)
  espacio(30);
  doc.setFont('helvetica', 'bold'); doc.setFontSize(12); doc.setTextColor(...TEXTO);
  doc.text('Listado de actividades', M, y); y += 3;
  const filas = [];
  visita.zonas.forEach((z, zi) => z.actividades.forEach((a, ai) => {
    const folio = (visita.folios || []).filter(f => f.actividad_id === a.id).map(f => f.folio).join(', ');
    filas.push([`${zi + 1}.${ai + 1}`, z.nombre, a.descripcion, a.especialidad, a.prioridad, [a.cantidad, a.unidad].filter(Boolean).join(' '), folio || '']);
  }));
  doc.autoTable({
    startY: y, margin: { left: M, right: M, top: TOP },
    head: [['#', 'Zona', 'Actividad', 'Especialidad', 'Prioridad', 'Cant.', 'Folio']],
    body: filas.length ? filas : [[{ content: 'Sin actividades registradas', colSpan: 7, styles: { halign: 'center', textColor: GRIS } }]],
    headStyles: { fillColor: BRAND, fontSize: 8.5 },
    styles: { fontSize: 8.5, valign: 'middle' },
    columnStyles: { 0: { cellWidth: 10 }, 1: { cellWidth: 28 }, 3: { cellWidth: 28 }, 4: { cellWidth: 18 }, 5: { cellWidth: 16 }, 6: { cellWidth: 22 } },
    alternateRowStyles: { fillColor: [247, 249, 252] },
    didParseCell: d => {
      if (d.section === 'body' && d.column.index === 4 && PRIO[d.cell.raw]) { d.cell.styles.textColor = PRIO[d.cell.raw]; d.cell.styles.fontStyle = 'bold'; }
    },
    didDrawPage: () => encabezado(),
  });

  // ---------- Detalle por zona con fotografías ----------
  const totalFotos = Math.max(1, n.fotos);
  let hechas = 0;
  const FOTO_W = (ANCHO - 6) / 2, FOTO_HMAX = 68;

  async function bloqueFotos(ids, prefijo) {
    for (let i = 0; i < ids.length; i += 2) {
      const par = [];
      for (const id of ids.slice(i, i + 2)) {
        const f = await getFoto(id);
        hechas++; onProgreso(hechas / totalFotos);
        if (!f) continue;
        const p = await prepararFoto(f.anotada || f.original);
        let w = FOTO_W, h = w * p.h / p.w;
        if (h > FOTO_HMAX) { h = FOTO_HMAX; w = h * p.w / p.h; }
        par.push({ ...p, dw: w, dh: h, pie: f.pie || '' });
      }
      if (!par.length) continue;
      const alto = Math.max(...par.map(p => p.dh)) + 9;
      espacio(alto);
      par.forEach((p, j) => {
        const cx = M + j * (FOTO_W + 6);
        const ox = cx + (FOTO_W - p.dw) / 2;
        doc.setFillColor(240, 243, 247); doc.rect(cx, y, FOTO_W, alto - 7, 'F');
        doc.addImage(p.data, 'JPEG', ox, y + (alto - 7 - p.dh) / 2, p.dw, p.dh);
        doc.setFontSize(7.5); doc.setTextColor(...GRIS); doc.setFont('helvetica', 'normal');
        doc.text(doc.splitTextToSize(`Foto ${prefijo}-${i + j + 1}${p.pie ? ' · ' + p.pie : ''}`, FOTO_W)[0], cx, y + alto - 3);
      });
      y += alto + 2;
    }
  }

  const sinHallazgos = visita.zonas.filter(z => !z.actividades.length && !z.fotos.length).map(z => z.nombre);
  if (sinHallazgos.length) {
    y = doc.lastAutoTable.finalY + 7;
    espacio(12);
    doc.setFont('helvetica', 'bold'); doc.setFontSize(9.5); doc.setTextColor(...GRIS);
    doc.text('Zonas recorridas sin hallazgos:', M, y);
    doc.setFont('helvetica', 'normal');
    doc.splitTextToSize(sinHallazgos.join(', '), ANCHO - 52).forEach((l, i) => doc.text(l, M + 52, y + i * 4.5));
  }

  for (const [zi, z] of visita.zonas.entries()) {
    if (!z.actividades.length && !z.fotos.length) continue;
    nuevaPagina();
    doc.setFillColor(...BRAND_SOFT); doc.roundedRect(M, y - 6, ANCHO, 12, 2, 2, 'F');
    doc.setFillColor(...BRAND); doc.roundedRect(M, y - 6, 3, 12, 1, 1, 'F');
    doc.setTextColor(...BRAND); doc.setFont('helvetica', 'bold'); doc.setFontSize(13);
    doc.text(`${zi + 1}. ${z.nombre}`, M + 7, y + 1.8);
    doc.setFont('helvetica', 'normal'); doc.setFontSize(9); doc.setTextColor(...GRIS);
    doc.text(`${z.actividades.length} actividades`, W - M - 4, y + 1.8, { align: 'right' });
    y += 12;

    for (const [ai, a] of z.actividades.entries()) {
      const desc = doc.splitTextToSize(a.descripcion, ANCHO - 30);
      espacio(14 + desc.length * 5);
      doc.setTextColor(...TEXTO); doc.setFont('helvetica', 'bold'); doc.setFontSize(10.5);
      doc.text(`${zi + 1}.${ai + 1}`, M, y);
      doc.text(desc, M + 11, y);
      // etiqueta de prioridad
      doc.setFillColor(...PRIO[a.prioridad]); doc.roundedRect(W - M - 18, y - 4, 18, 5.5, 2.5, 2.5, 'F');
      doc.setTextColor(255); doc.setFontSize(7.5); doc.text(a.prioridad.toUpperCase(), W - M - 9, y - 0.2, { align: 'center' });
      y += desc.length * 5;
      doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5); doc.setTextColor(...GRIS);
      const folios = (visita.folios || []).filter(f => f.actividad_id === a.id).map(f => f.folio);
      const meta = [a.especialidad, [a.cantidad, a.unidad].filter(Boolean).join(' '), folios.length ? 'Folio: ' + folios.join(', ') : ''].filter(Boolean).join('   ·   ');
      doc.text(meta, M + 11, y); y += 4.5;
      if (a.notas) {
        const nt = doc.splitTextToSize('Notas: ' + a.notas, ANCHO - 11);
        nt.forEach(l => { espacio(5); doc.text(l, M + 11, y); y += 4.2; });
      }
      y += 2;
      await bloqueFotos(a.fotos, `${zi + 1}.${ai + 1}`);
      doc.setDrawColor(225, 230, 238); doc.line(M, y, W - M, y); y += 6;
    }
    if (z.fotos.length) {
      espacio(12);
      doc.setTextColor(...TEXTO); doc.setFont('helvetica', 'bold'); doc.setFontSize(10);
      doc.text('Fotografías generales de la zona', M, y); y += 5;
      await bloqueFotos(z.fotos, `${zi + 1}.G`);
    }
  }

  // ---------- Firmas ----------
  espacio(45);
  y = Math.max(y + 10, BOTTOM - 40);
  doc.setDrawColor(...GRIS);
  [[M, 'Elaboró', visita.tecnico], [W / 2 + 6, 'Enterado · Supervisor BBVA', visita.supervisor.nombre]].forEach(([x, t, nom]) => {
    doc.line(x, y + 18, x + ANCHO / 2 - 6, y + 18);
    doc.setFontSize(9.5); doc.setTextColor(...TEXTO); doc.setFont('helvetica', 'bold');
    doc.text(nom || ' ', x, y + 23);
    doc.setFont('helvetica', 'normal'); doc.setTextColor(...GRIS); doc.setFontSize(8.5);
    doc.text(t, x, y + 27.5);
  });

  // ---------- Pie de página ----------
  const total = doc.getNumberOfPages();
  for (let p = 1; p <= total; p++) {
    doc.setPage(p);
    doc.setFontSize(7.5); doc.setTextColor(...GRIS); doc.setFont('helvetica', 'normal');
    doc.text(`${visita.folio} · Generado ${fechaHora(new Date().toISOString())}`, M, H - 8);
    doc.text(`Página ${p} de ${total}`, W - M, H - 8, { align: 'right' });
  }
  return doc.output('blob');
}

export function nombrePDF(v) {
  const limpio = s => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\w-]+/g, '_').replace(/_+/g, '_');
  return `Levantamiento_${limpio(v.sucursal.cr || v.sucursal.nombre)}_${v.fecha}_${v.folio}.pdf`;
}

export { blobADataURL };
