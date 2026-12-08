// Almacenamiento local (IndexedDB): la app funciona sin señal en la sucursal.
const DB_NAME = 'ordena-levantamientos';
const DB_VERSION = 1;
let dbPromise;

function open() {
  if (dbPromise) return dbPromise;
  dbPromise = new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains('visitas')) db.createObjectStore('visitas', { keyPath: 'id' });
      if (!db.objectStoreNames.contains('fotos')) {
        const s = db.createObjectStore('fotos', { keyPath: 'id' });
        s.createIndex('visitaId', 'visitaId');
      }
      if (!db.objectStoreNames.contains('config')) db.createObjectStore('config');
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
  return dbPromise;
}

function tx(store, mode, fn) {
  return open().then(db => new Promise((resolve, reject) => {
    const t = db.transaction(store, mode);
    fn(t.objectStore(store));
    t.oncomplete = () => resolve();
    t.onerror = () => reject(t.error);
    t.onabort = () => reject(t.error);
  }));
}

function req2p(r) {
  return new Promise((resolve, reject) => {
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
  });
}

export const db = {
  async getVisitas() {
    const d = await open();
    const all = await req2p(d.transaction('visitas').objectStore('visitas').getAll());
    return all.sort((a, b) => (b.actualizado || '').localeCompare(a.actualizado || ''));
  },
  async getVisita(id) {
    const d = await open();
    return req2p(d.transaction('visitas').objectStore('visitas').get(id));
  },
  async putVisita(v) {
    v.actualizado = new Date().toISOString();
    await tx('visitas', 'readwrite', s => s.put(v));
    return v;
  },
  async deleteVisita(id) {
    const fotos = await this.getFotosDeVisita(id);
    const d = await open();
    await new Promise((resolve, reject) => {
      const t = d.transaction(['visitas', 'fotos'], 'readwrite');
      t.objectStore('visitas').delete(id);
      fotos.forEach(f => t.objectStore('fotos').delete(f.id));
      t.oncomplete = resolve;
      t.onerror = () => reject(t.error);
    });
  },
  async getFoto(id) {
    const d = await open();
    return req2p(d.transaction('fotos').objectStore('fotos').get(id));
  },
  async getFotosDeVisita(visitaId) {
    const d = await open();
    return req2p(d.transaction('fotos').objectStore('fotos').index('visitaId').getAll(visitaId));
  },
  async putFoto(f) {
    await tx('fotos', 'readwrite', s => s.put(f));
    return f;
  },
  async deleteFoto(id) {
    await tx('fotos', 'readwrite', s => s.delete(id));
  },
  async getConfig(key, fallback) {
    const d = await open();
    const v = await req2p(d.transaction('config').objectStore('config').get(key));
    return v === undefined ? fallback : v;
  },
  async setConfig(key, value) {
    await tx('config', 'readwrite', s => s.put(value, key));
  },
};
