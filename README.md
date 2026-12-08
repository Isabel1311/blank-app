# Ordena · Levantamientos de sucursal

App para el **personal de campo** que registra el recorrido de una sucursal por **zonas** (patio público, cajeros, cocineta, baños…), con **actividades** y **fotos anotadas** (flechas, círculos, recuadros, texto, números). Al terminar genera un **reporte PDF**, lo envía al **supervisor BBVA** y lo deja en **Ordena** con notificación, para relacionar ahí los **folios de conservación**.

```
┌──────────────────────┐   PDF + datos + fotos   ┌───────────────────────────┐
│  App de campo        │ ──────────────────────▶ │  Servidor Ordena (API)    │
│  /campo/  (teléfono) │ ◀────────────────────── │  server/main.py           │
│  funciona sin señal  │   folios asignados      │  SQLite + PDFs + fotos    │
└──────────────────────┘                         └─────────────┬─────────────┘
        │ compartir PDF / correo                               │
        ▼                                      ┌───────────────┴──────────────┐
  Supervisor BBVA  ◀── enlace al PDF ───────── │ Vista Ordena  /ordena/       │
                                               │ (o streamlit_app.py)         │
                                               │ notificaciones · folios      │
                                               └──────────────────────────────┘
```

## Qué hace

**App de campo** (`web/campo/`, se instala en el teléfono como app)
- Nueva visita: sucursal, CR, fecha, tipo, técnico, supervisor BBVA (correo y CC) y zonas a recorrer.
- Zonas: catálogo base + zonas propias que se guardan en el catálogo; renombrar, ordenar, eliminar.
- Actividades por zona: descripción (con sugerencias rápidas), especialidad, prioridad Alta/Media/Baja, cantidad y unidad, notas.
- Fotos por actividad o generales de la zona. Al tomarla se abre el **editor**: flecha, círculo, recuadro, lápiz, texto, número, 6 colores, 3 grosores, mover/recolorear/eliminar, deshacer/rehacer. Las anotaciones se guardan como vectores: **la foto se puede volver a editar** cuando sea.
- Funciona **sin señal** (todo se guarda en el teléfono).
- **Reporte PDF**: portada con datos e indicadores, resumen por zona, listado de actividades (con folio cuando ya existe) y detalle por zona con fotos anotadas y firmas.
- **Enviar / Reenviar**: sube el reporte a Ordena (cada reenvío es una nueva versión), y permite compartir el PDF por WhatsApp/correo o enviar un correo al supervisor con el enlace al PDF. Queda el historial de envíos.
- Consulta los **folios** que Ordena relacionó con cada actividad.

**Vista Ordena** (`web/ordena/` o `streamlit_app.py`)
- Campana de **notificaciones** (nuevo reporte / reenvío), con aviso de escritorio.
- Lista de visitas con búsqueda (sucursal, CR, técnico o folio) y estados: Nuevo → En revisión → Folios generados → Cerrado.
- Detalle: actividades por zona con fotos, **asignar folios** a cada actividad o a la visita, estatus del folio, ver/descargar PDF, historial de versiones.
- **Compartir** (enlace al PDF sin clave), **enviar al supervisor** por correo, **copiar listado** para Excel o el sistema de folios, exportar CSV.

## Probarlo en tu computadora

```bash
pip install -r requirements.txt
```

```bash
uvicorn server.main:app --reload --port 8000
```

- App de campo: http://localhost:8000/campo/
- Vista Ordena: http://localhost:8000/ordena/
- Vista en Streamlit (opcional, con el servidor encendido): `streamlit run streamlit_app.py`

## Publicarlo (para usarlo desde los teléfonos)

La cámara y la instalación como app requieren **HTTPS**. Publica el servidor en cualquier servicio que ejecute Docker (Render, Railway, Fly.io, Azure, un servidor propio…) con el `Dockerfile` incluido, y un **disco persistente montado en `/data`** (ahí quedan la base de datos, PDFs y fotos).

Variables de entorno:

| Variable | Para qué |
|---|---|
| `ORDENA_API_KEY` | Clave que deben capturar la app de campo (Ajustes) y Ordena. **Recomendada.** |
| `ORDENA_PUBLIC_URL` | URL pública, p. ej. `https://ordena-visitas.onrender.com`, para los enlaces que se comparten con el supervisor. |
| `ORDENA_DATA_DIR` | Carpeta de datos (en Docker ya es `/data`). |

Los técnicos abren `https://TU-SERVIDOR/campo/` y eligen **"Agregar a pantalla de inicio"**.

## Integrarlo en tu app de Ordena

- **Si Ordena es Streamlit:** copia `vista_reportes_visita()` de `streamlit_app.py` como una página más y define `ORDENA_API_URL` y `ORDENA_API_KEY` en `.streamlit/secrets.toml`.
- **Si Ordena es web:** enlaza o inserta en un iframe `https://TU-SERVIDOR/ordena/` (acepta `?visita=<id>` para abrir una visita directo).
- **Desde otro sistema:** usa la API:

| Método | Ruta | Uso |
|---|---|---|
| `POST` | `/api/visitas` | (app de campo) recibe `datos` (JSON), `pdf` y `fotos` |
| `GET` | `/api/visitas?q=&estado=` | lista de visitas |
| `GET` | `/api/visitas/{id}` | detalle, folios y versiones |
| `GET` | `/api/visitas/{id}/pdf?version=` | PDF (última versión por defecto) |
| `PATCH` | `/api/visitas/{id}` | `{"estado": "en_revision"}` |
| `POST` | `/api/visitas/{id}/folios` | `{"folio", "actividad_id", "descripcion", "estatus"}` |
| `PATCH`/`DELETE` | `/api/folios/{id}` | cambiar estatus / quitar folio |
| `GET` | `/api/notificaciones` | notificaciones y conteo sin leer |
| `POST` | `/api/notificaciones/leer` | `{"todas": true}` o `{"visita_id": "…"}` |
| `GET` | `/compartir/{token}` | enlace público al PDF para el supervisor |

Autenticación: encabezado `X-API-Key` (o `?key=` para abrir PDFs/fotos en el navegador).

## Colores de Ordena

Todos los colores (app de campo, vista Ordena y PDF) salen de **`web/shared/theme.css`**. Cambia ahí `--brand`, `--brand-strong`, `--brand-soft` y `--accent` por los colores oficiales de Ordena (formato `#RRGGBB`). Si cambias el color principal, actualiza también `theme_color` en `web/campo/manifest.webmanifest` y `web/campo/icon.svg`.

## Estructura

```
server/main.py          API (FastAPI + SQLite)
web/shared/theme.css    identidad de colores
web/campo/              app de campo (PWA sin conexión)
  js/annotator.js       editor de fotos
  js/pdf.js             generador del reporte PDF
  js/app.js             pantallas
web/ordena/             vista "Reportes de visita" para Ordena
web/vendor/             jsPDF (incluido para trabajar sin señal)
streamlit_app.py        la misma vista de Ordena en Streamlit
```
