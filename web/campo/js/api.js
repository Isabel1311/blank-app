// Conexión con Ordena: envía el reporte (PDF + datos + fotos) y consulta folios asignados.
import { db } from './db.js';

export async function configApi() {
  let url = (await db.getConfig('apiUrl', '')) || '';
  // Si la app de campo se sirve desde el mismo servidor de Ordena, se usa ese origen.
  if (!url && location.protocol.startsWith('http') && !location.hostname.endsWith('github.io')) url = location.origin;
  return { url: url.replace(/\/+$/, ''), key: await db.getConfig('apiKey', '') };
}

function headers(key) { return key ? { 'X-API-Key': key } : {}; }

export async function probarConexion() {
  const { url, key } = await configApi();
  if (!url) throw new Error('Configura la dirección de Ordena en Ajustes');
  const r = await fetch(`${url}/api/salud`, { headers: headers(key) });
  if (!r.ok) throw new Error(`Ordena respondió ${r.status}`);
  return r.json();
}

/** Envía la visita a Ordena. Devuelve { version, recibido }. */
export async function enviarAOrdena(visita, pdfBlob, nombrePdf) {
  const { url, key } = await configApi();
  if (!url) throw new Error('Sin dirección de Ordena configurada');
  const fotos = await db.getFotosDeVisita(visita.id);
  const fd = new FormData();
  const { folios, ...datos } = visita;
  fd.append('datos', JSON.stringify(datos));
  fd.append('pdf', pdfBlob, nombrePdf);
  fotos.forEach(f => fd.append('fotos', f.anotada || f.original, `${f.id}.jpg`));
  const r = await fetch(`${url}/api/visitas`, { method: 'POST', body: fd, headers: headers(key) });
  if (!r.ok) throw new Error(`Ordena respondió ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return r.json();
}

/** Consulta los folios que Ordena ya relacionó con la visita. */
export async function consultarFolios(visitaId) {
  const { url, key } = await configApi();
  if (!url) return null;
  const r = await fetch(`${url}/api/visitas/${visitaId}`, { headers: headers(key) });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`Ordena respondió ${r.status}`);
  const d = await r.json();
  return { folios: d.folios || [], estado: d.estado };
}
