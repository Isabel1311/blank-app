// Catálogos y modelo de datos de una visita de levantamiento.

export const ZONAS_BASE = [
  { nombre: 'Fachada', icono: '🏢' },
  { nombre: 'Patio público', icono: '🧍' },
  { nombre: 'Cajeros automáticos', icono: '🏧' },
  { nombre: 'Área de ejecutivos', icono: '💼' },
  { nombre: 'Ventanillas / Cajas', icono: '🪟' },
  { nombre: 'Cocineta', icono: '🍽️' },
  { nombre: 'Baños', icono: '🚻' },
  { nombre: 'Bóveda', icono: '🔒' },
  { nombre: 'Site / Comunicaciones', icono: '🖧' },
  { nombre: 'Cuarto eléctrico', icono: '⚡' },
  { nombre: 'Azotea', icono: '🏗️' },
  { nombre: 'Estacionamiento', icono: '🅿️' },
];

export const ESPECIALIDADES = [
  'Eléctrico', 'Iluminación', 'Aire acondicionado', 'Plomería / Hidráulico', 'Albañilería / Obra civil',
  'Pintura', 'Herrería', 'Cancelería / Vidrios', 'Carpintería / Mobiliario', 'Impermeabilización',
  'Pisos y plafones', 'Limpieza', 'Señalización', 'Jardinería', 'Otro',
];

export const PRIORIDADES = ['Alta', 'Media', 'Baja'];

export const UNIDADES = ['pza', 'm²', 'm', 'ml', 'lote', 'servicio', 'equipo'];

export const TIPOS_VISITA = [
  'Levantamiento de conservación',
  'Levantamiento correctivo',
  'Visita preventiva',
  'Recorrido con supervisor',
];

export const uid = () =>
  (crypto.randomUUID ? crypto.randomUUID() : 'id-' + Date.now().toString(36) + Math.random().toString(36).slice(2));

export function folioVisita(fecha = new Date()) {
  const d = new Date(fecha);
  const p = n => String(n).padStart(2, '0');
  const rnd = Math.random().toString(36).slice(2, 6).toUpperCase();
  return `LEV-${String(d.getFullYear()).slice(2)}${p(d.getMonth() + 1)}${p(d.getDate())}-${rnd}`;
}

export function nuevaVisita(datos) {
  const ahora = new Date().toISOString();
  return {
    id: uid(),
    folio: folioVisita(),
    estado: 'borrador',        // borrador | enviada
    creada: ahora,
    actualizado: ahora,
    fecha: datos.fecha,
    tipo: datos.tipo,
    sucursal: { cr: datos.cr, nombre: datos.nombre, direccion: datos.direccion || '' },
    tecnico: datos.tecnico,
    empresa: datos.empresa || '',
    supervisor: { nombre: datos.supNombre || '', email: datos.supEmail || '', cc: datos.cc || '' },
    observaciones: '',
    zonas: (datos.zonas || []).map(z => nuevaZona(z.nombre, z.icono)),
    envios: [],                // historial de envíos / reenvíos
    sync: null,                // { version, fecha } último envío a Ordena
    folios: [],                // folios asignados desde Ordena (consulta)
  };
}

export function nuevaZona(nombre, icono = '📍') {
  return { id: uid(), nombre, icono, actividades: [], fotos: [] };
}

export function nuevaActividad(d) {
  return {
    id: uid(),
    descripcion: d.descripcion,
    especialidad: d.especialidad,
    prioridad: d.prioridad,
    cantidad: d.cantidad || '',
    unidad: d.unidad || '',
    notas: d.notas || '',
    fotos: [],
    creada: new Date().toISOString(),
  };
}

export function contar(v) {
  let actividades = 0, fotos = 0;
  const prio = { Alta: 0, Media: 0, Baja: 0 };
  v.zonas.forEach(z => {
    fotos += z.fotos.length;
    z.actividades.forEach(a => {
      actividades++;
      fotos += a.fotos.length;
      prio[a.prioridad] = (prio[a.prioridad] || 0) + 1;
    });
  });
  return { zonas: v.zonas.length, actividades, fotos, prio };
}

export function fechaLarga(iso) {
  if (!iso) return '';
  const d = new Date(iso.length === 10 ? iso + 'T12:00:00' : iso);
  return d.toLocaleDateString('es-MX', { day: '2-digit', month: 'short', year: 'numeric' });
}

export function fechaHora(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleString('es-MX', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
}

export function hoyISO() {
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}
