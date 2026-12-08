"""
API de Ordena para reportes de visita (levantamientos de sucursal).

- Recibe los reportes que envía la app de campo (PDF + datos + fotos anotadas).
- Genera una notificación por cada reporte nuevo o reenviado.
- Permite relacionar folios (de conservación) con la visita o con cada actividad.
- Sirve la app de campo (/campo/) y la vista de Ordena (/ordena/).

Ejecutar:  uvicorn server.main:app --host 0.0.0.0 --port 8000
Variables de entorno:
  ORDENA_API_KEY   clave para proteger /api (opcional, recomendado en producción)
  ORDENA_DATA_DIR  carpeta donde se guardan base de datos, PDFs y fotos (default ./data)
  ORDENA_PUBLIC_URL URL pública del servidor para los enlaces compartidos (opcional)
"""
from __future__ import annotations

import json
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

RAIZ = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("ORDENA_DATA_DIR", RAIZ / "data"))
ARCHIVOS = DATA / "archivos"
DB_PATH = DATA / "ordena.db"
API_KEY = os.environ.get("ORDENA_API_KEY", "")
PUBLIC_URL = os.environ.get("ORDENA_PUBLIC_URL", "").rstrip("/")
ID_RE = re.compile(r"^[\w-]{1,64}$")
ESTADOS = ["nuevo", "en_revision", "folios_generados", "cerrado"]

ARCHIVOS.mkdir(parents=True, exist_ok=True)


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def conexion():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    finally:
        con.close()


def iniciar_db():
    with conexion() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS visitas (
                id TEXT PRIMARY KEY,
                folio_visita TEXT,
                sucursal TEXT, cr TEXT, fecha TEXT, tipo TEXT,
                tecnico TEXT, empresa TEXT, supervisor TEXT, supervisor_email TEXT,
                datos TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                estado TEXT NOT NULL DEFAULT 'nuevo',
                token TEXT NOT NULL,
                recibido TEXT NOT NULL,
                actualizado TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reportes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visita_id TEXT NOT NULL REFERENCES visitas(id) ON DELETE CASCADE,
                version INTEGER NOT NULL,
                archivo TEXT NOT NULL,
                nombre TEXT,
                recibido TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS folios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visita_id TEXT NOT NULL REFERENCES visitas(id) ON DELETE CASCADE,
                actividad_id TEXT,
                folio TEXT NOT NULL,
                descripcion TEXT,
                estatus TEXT,
                creado TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS notificaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visita_id TEXT NOT NULL REFERENCES visitas(id) ON DELETE CASCADE,
                tipo TEXT NOT NULL,
                mensaje TEXT NOT NULL,
                leida INTEGER NOT NULL DEFAULT 0,
                creada TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_folios_visita ON folios(visita_id);
            CREATE INDEX IF NOT EXISTS ix_notif_leida ON notificaciones(leida);
            """
        )


iniciar_db()

app = FastAPI(title="Ordena · Reportes de visita", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def autorizar(x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    """Protege la API si ORDENA_API_KEY está definida (header X-API-Key o ?key= para abrir PDFs)."""
    if API_KEY and not secrets.compare_digest((x_api_key or key or ""), API_KEY):
        raise HTTPException(401, "Clave de acceso inválida")


def validar_id(valor: str) -> str:
    if not ID_RE.match(valor or ""):
        raise HTTPException(400, "Identificador inválido")
    return valor


def enlace_publico(request: Request, token: str) -> str:
    base = PUBLIC_URL or str(request.base_url).rstrip("/")
    return f"{base}/compartir/{token}"


def resumen(row: sqlite3.Row, con: sqlite3.Connection, request: Request) -> dict:
    datos = json.loads(row["datos"])
    zonas = datos.get("zonas", [])
    acts = [a for z in zonas for a in z.get("actividades", [])]
    nfolios = con.execute("SELECT COUNT(*) FROM folios WHERE visita_id=?", (row["id"],)).fetchone()[0]
    no_leidas = con.execute(
        "SELECT COUNT(*) FROM notificaciones WHERE visita_id=? AND leida=0", (row["id"],)
    ).fetchone()[0]
    return {
        "id": row["id"],
        "folio_visita": row["folio_visita"],
        "sucursal": row["sucursal"],
        "cr": row["cr"],
        "fecha": row["fecha"],
        "tipo": row["tipo"],
        "tecnico": row["tecnico"],
        "empresa": row["empresa"],
        "supervisor": row["supervisor"],
        "supervisor_email": row["supervisor_email"],
        "version": row["version"],
        "estado": row["estado"],
        "recibido": row["recibido"],
        "actualizado": row["actualizado"],
        "zonas": len(zonas),
        "actividades": len(acts),
        "alta": sum(1 for a in acts if a.get("prioridad") == "Alta"),
        "folios": nfolios,
        "no_leidas": no_leidas,
        "enlace": enlace_publico(request, row["token"]),
    }


# ---------------------------------------------------------------- API
@app.get("/api/salud")
def salud(_=Depends(autorizar)):
    return {"ok": True, "servicio": "Ordena · Reportes de visita", "hora": ahora()}


@app.post("/api/visitas")
async def recibir_visita(
    request: Request,
    datos: str = Form(...),
    pdf: UploadFile = File(...),
    fotos: list[UploadFile] = File(default=[]),
    _=Depends(autorizar),
):
    """La app de campo envía (o reenvía) un reporte. Cada envío crea una nueva versión del PDF."""
    try:
        d = json.loads(datos)
    except json.JSONDecodeError:
        raise HTTPException(400, "datos no es JSON válido")
    vid = validar_id(d.get("id", ""))
    suc = d.get("sucursal", {}) or {}
    sup = d.get("supervisor", {}) or {}
    carpeta = ARCHIVOS / vid
    (carpeta / "fotos").mkdir(parents=True, exist_ok=True)

    with conexion() as con:
        previo = con.execute("SELECT version, token, estado FROM visitas WHERE id=?", (vid,)).fetchone()
        version = (previo["version"] + 1) if previo else 1
        token = previo["token"] if previo else secrets.token_urlsafe(16)

        archivo_pdf = carpeta / f"reporte_v{version}.pdf"
        archivo_pdf.write_bytes(await pdf.read())
        for f in fotos:
            nombre = Path(f.filename or "").stem
            if ID_RE.match(nombre):
                (carpeta / "fotos" / f"{nombre}.jpg").write_bytes(await f.read())

        campos = dict(
            folio_visita=d.get("folio"), sucursal=suc.get("nombre"), cr=suc.get("cr"), fecha=d.get("fecha"),
            tipo=d.get("tipo"), tecnico=d.get("tecnico"), empresa=d.get("empresa"),
            supervisor=sup.get("nombre"), supervisor_email=sup.get("email"), datos=json.dumps(d, ensure_ascii=False),
        )
        if previo:
            con.execute(
                f"UPDATE visitas SET {', '.join(k + '=?' for k in campos)}, version=?, actualizado=? WHERE id=?",
                (*campos.values(), version, ahora(), vid),
            )
        else:
            con.execute(
                f"INSERT INTO visitas (id, {', '.join(campos)}, version, estado, token, recibido, actualizado) "
                f"VALUES (?, {', '.join('?' * len(campos))}, ?, 'nuevo', ?, ?, ?)",
                (vid, *campos.values(), version, token, ahora(), ahora()),
            )
        con.execute(
            "INSERT INTO reportes (visita_id, version, archivo, nombre, recibido) VALUES (?,?,?,?,?)",
            (vid, version, archivo_pdf.name, pdf.filename, ahora()),
        )
        nacts = sum(len(z.get("actividades", [])) for z in d.get("zonas", []))
        lugar = f"{('CR ' + suc['cr'] + ' · ') if suc.get('cr') else ''}{suc.get('nombre', '')}"
        if previo:
            tipo, msg = "reenvio", f"{d.get('tecnico', 'Técnico')} reenvió el reporte de {lugar} (versión {version})"
        else:
            tipo, msg = "nuevo", f"Nuevo reporte de visita: {lugar} · {nacts} actividades · {d.get('tecnico', '')}"
        con.execute(
            "INSERT INTO notificaciones (visita_id, tipo, mensaje, creada) VALUES (?,?,?,?)", (vid, tipo, msg, ahora())
        )
    return {"ok": True, "id": vid, "version": version, "recibido": ahora(), "enlace": enlace_publico(request, token)}


@app.get("/api/visitas")
def listar_visitas(
    request: Request,
    q: str = "",
    estado: str = "",
    _=Depends(autorizar),
):
    sql, params = "SELECT * FROM visitas WHERE 1=1", []
    if q:
        sql += " AND (sucursal LIKE ? OR cr LIKE ? OR folio_visita LIKE ? OR tecnico LIKE ? OR id IN (SELECT visita_id FROM folios WHERE folio LIKE ?))"
        params += [f"%{q}%"] * 5
    if estado:
        sql += " AND estado=?"
        params.append(estado)
    sql += " ORDER BY actualizado DESC LIMIT 500"
    with conexion() as con:
        return [resumen(r, con, request) for r in con.execute(sql, params).fetchall()]


@app.get("/api/visitas/{vid}")
def detalle_visita(vid: str, request: Request, _=Depends(autorizar)):
    validar_id(vid)
    with conexion() as con:
        row = con.execute("SELECT * FROM visitas WHERE id=?", (vid,)).fetchone()
        if not row:
            raise HTTPException(404, "Visita no encontrada")
        out = resumen(row, con, request)
        out["datos"] = json.loads(row["datos"])
        out["folios"] = [dict(r) for r in con.execute("SELECT * FROM folios WHERE visita_id=? ORDER BY id", (vid,))]
        out["reportes"] = [
            dict(r) for r in con.execute("SELECT version, nombre, recibido FROM reportes WHERE visita_id=? ORDER BY version DESC", (vid,))
        ]
        return out


@app.get("/api/visitas/{vid}/pdf")
def pdf_visita(vid: str, version: Optional[int] = None, descargar: bool = False, _=Depends(autorizar)):
    validar_id(vid)
    with conexion() as con:
        sql = "SELECT * FROM reportes WHERE visita_id=?" + (" AND version=?" if version else "") + " ORDER BY version DESC LIMIT 1"
        r = con.execute(sql, (vid, version) if version else (vid,)).fetchone()
    if not r:
        raise HTTPException(404, "Reporte no encontrado")
    return FileResponse(
        ARCHIVOS / vid / r["archivo"], media_type="application/pdf",
        filename=r["nombre"] or r["archivo"], content_disposition_type="attachment" if descargar else "inline",
    )


@app.get("/api/visitas/{vid}/fotos/{fid}")
def foto_visita(vid: str, fid: str, _=Depends(autorizar)):
    ruta = ARCHIVOS / validar_id(vid) / "fotos" / f"{validar_id(fid)}.jpg"
    if not ruta.exists():
        raise HTTPException(404, "Foto no encontrada")
    return FileResponse(ruta, media_type="image/jpeg")


class CambioEstado(BaseModel):
    estado: str


@app.patch("/api/visitas/{vid}")
def cambiar_estado(vid: str, cambio: CambioEstado, _=Depends(autorizar)):
    if cambio.estado not in ESTADOS:
        raise HTTPException(400, f"Estado debe ser uno de {ESTADOS}")
    with conexion() as con:
        n = con.execute("UPDATE visitas SET estado=?, actualizado=? WHERE id=?", (cambio.estado, ahora(), validar_id(vid))).rowcount
    if not n:
        raise HTTPException(404, "Visita no encontrada")
    return {"ok": True}


class NuevoFolio(BaseModel):
    folio: str
    actividad_id: Optional[str] = None
    descripcion: Optional[str] = None
    estatus: Optional[str] = "Generado"


@app.post("/api/visitas/{vid}/folios")
def asignar_folio(vid: str, f: NuevoFolio, _=Depends(autorizar)):
    """Relaciona un folio (p. ej. de conservación) con la visita o con una actividad concreta."""
    validar_id(vid)
    if not f.folio.strip():
        raise HTTPException(400, "Folio vacío")
    with conexion() as con:
        if not con.execute("SELECT 1 FROM visitas WHERE id=?", (vid,)).fetchone():
            raise HTTPException(404, "Visita no encontrada")
        cur = con.execute(
            "INSERT INTO folios (visita_id, actividad_id, folio, descripcion, estatus, creado) VALUES (?,?,?,?,?,?)",
            (vid, f.actividad_id, f.folio.strip(), f.descripcion, f.estatus, ahora()),
        )
        con.execute(
            "UPDATE visitas SET estado=CASE WHEN estado IN ('nuevo','en_revision') THEN 'folios_generados' ELSE estado END, actualizado=? WHERE id=?",
            (ahora(), vid),
        )
        return dict(con.execute("SELECT * FROM folios WHERE id=?", (cur.lastrowid,)).fetchone())


class CambioFolio(BaseModel):
    estatus: Optional[str] = None
    folio: Optional[str] = None


@app.patch("/api/folios/{fid}")
def actualizar_folio(fid: int, c: CambioFolio, _=Depends(autorizar)):
    with conexion() as con:
        if c.estatus is not None:
            con.execute("UPDATE folios SET estatus=? WHERE id=?", (c.estatus, fid))
        if c.folio:
            con.execute("UPDATE folios SET folio=? WHERE id=?", (c.folio.strip(), fid))
        r = con.execute("SELECT * FROM folios WHERE id=?", (fid,)).fetchone()
    if not r:
        raise HTTPException(404, "Folio no encontrado")
    return dict(r)


@app.delete("/api/folios/{fid}")
def quitar_folio(fid: int, _=Depends(autorizar)):
    with conexion() as con:
        con.execute("DELETE FROM folios WHERE id=?", (fid,))
    return {"ok": True}


@app.get("/api/notificaciones")
def notificaciones(solo_no_leidas: bool = False, limite: int = 50, _=Depends(autorizar)):
    sql = (
        "SELECT n.*, v.sucursal, v.cr FROM notificaciones n JOIN visitas v ON v.id = n.visita_id"
        + (" WHERE n.leida=0" if solo_no_leidas else "")
        + " ORDER BY n.id DESC LIMIT ?"
    )
    with conexion() as con:
        items = [dict(r) for r in con.execute(sql, (min(limite, 200),))]
        pendientes = con.execute("SELECT COUNT(*) FROM notificaciones WHERE leida=0").fetchone()[0]
    return {"no_leidas": pendientes, "items": items}


class Lectura(BaseModel):
    ids: list[int] = []
    visita_id: Optional[str] = None
    todas: bool = False


@app.post("/api/notificaciones/leer")
def marcar_leidas(l: Lectura, _=Depends(autorizar)):
    with conexion() as con:
        if l.todas:
            con.execute("UPDATE notificaciones SET leida=1")
        if l.visita_id:
            con.execute("UPDATE notificaciones SET leida=1 WHERE visita_id=?", (l.visita_id,))
        if l.ids:
            con.execute(f"UPDATE notificaciones SET leida=1 WHERE id IN ({','.join('?' * len(l.ids))})", l.ids)
    return {"ok": True}


# ---------------------------------------------------------------- enlace para compartir
@app.get("/compartir/{token}")
def compartir(token: str):
    """Enlace sin clave para el supervisor: abre la versión más reciente del PDF."""
    with conexion() as con:
        v = con.execute("SELECT id FROM visitas WHERE token=?", (token,)).fetchone()
        if not v:
            raise HTTPException(404, "Enlace no válido")
        r = con.execute("SELECT * FROM reportes WHERE visita_id=? ORDER BY version DESC LIMIT 1", (v["id"],)).fetchone()
    return FileResponse(ARCHIVOS / v["id"] / r["archivo"], media_type="application/pdf",
                        filename=r["nombre"] or r["archivo"], content_disposition_type="inline")


# ---------------------------------------------------------------- front-ends
@app.get("/")
def raiz():
    return RedirectResponse("/ordena/")


app.mount("/", StaticFiles(directory=RAIZ / "web", html=True), name="web")
