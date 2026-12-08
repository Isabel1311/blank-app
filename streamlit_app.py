"""
Vista "Reportes de visita" para integrar en la app de Ordena hecha con Streamlit.

Consume la API de server/main.py. Configura en .streamlit/secrets.toml:
    ORDENA_API_URL = "https://tu-servidor-ordena"
    ORDENA_API_KEY = "tu-clave"          # si la API está protegida

Puedes copiar la función `vista_reportes_visita()` como una página más de tu app de Ordena.
"""
import requests
import streamlit as st

ESTADOS = {"nuevo": "Nuevo", "en_revision": "En revisión", "folios_generados": "Folios generados", "cerrado": "Cerrado"}
ESTATUS_FOLIO = ["Generado", "Asignado", "En proceso", "Terminado", "Cancelado"]


def _secreto(nombre, defecto):
    try:
        return st.secrets.get(nombre, defecto)
    except Exception:  # noqa: BLE001  (sin secrets.toml)
        return defecto


def _cfg():
    return _secreto("ORDENA_API_URL", "http://localhost:8000").rstrip("/"), _secreto("ORDENA_API_KEY", "")


def _api(metodo, ruta, **kw):
    url, key = _cfg()
    r = requests.request(metodo, f"{url}{ruta}", headers={"X-API-Key": key} if key else {}, timeout=30, **kw)
    r.raise_for_status()
    return r


def vista_reportes_visita():
    url, key = _cfg()
    try:
        notif = _api("GET", "/api/notificaciones", params={"limite": 20}).json()
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo conectar con la API de Ordena ({url}): {e}")
        return

    c1, c2 = st.columns([4, 1])
    c1.title("📋 Reportes de visita")
    c2.metric("🔔 Sin leer", notif["no_leidas"])
    if notif["no_leidas"]:
        with st.expander(f"🔔 {notif['no_leidas']} notificaciones nuevas", expanded=True):
            for n in [i for i in notif["items"] if not i["leida"]]:
                st.write(f"{'🔁' if n['tipo'] == 'reenvio' else '📥'} {n['mensaje']} · _{n['creada'][:16].replace('T', ' ')}_")
            if st.button("Marcar todas como leídas"):
                _api("POST", "/api/notificaciones/leer", json={"todas": True})
                st.rerun()

    f1, f2 = st.columns([3, 2])
    q = f1.text_input("Buscar", placeholder="Sucursal, CR, técnico o folio")
    estado = f2.selectbox("Estado", [""] + list(ESTADOS), format_func=lambda k: ESTADOS.get(k, "Todos"))
    visitas = _api("GET", "/api/visitas", params={"q": q, "estado": estado}).json()
    if not visitas:
        st.info("Aún no hay reportes de visita.")
        return

    etiquetas = {
        v["id"]: f"{'🟠 ' if v['no_leidas'] else ''}{v['sucursal']} · CR {v['cr'] or '—'} · {v['fecha']} · {v['tecnico']} (v{v['version']})"
        for v in visitas
    }
    vid = st.selectbox("Visita", list(etiquetas), format_func=etiquetas.get)
    v = _api("GET", f"/api/visitas/{vid}").json()
    if v["no_leidas"]:
        _api("POST", "/api/notificaciones/leer", json={"visita_id": vid})
    d = v["datos"]

    m = st.columns(4)
    m[0].metric("Zonas", v["zonas"])
    m[1].metric("Actividades", v["actividades"])
    m[2].metric("Prioridad alta", v["alta"])
    m[3].metric("Folios", len(v["folios"]))
    st.caption(
        f"{d.get('tipo', '')} · Folio de visita **{v['folio_visita']}** · Elaboró {v['tecnico']} · "
        f"Supervisor BBVA {v['supervisor'] or '—'} ({v['supervisor_email'] or 'sin correo'})"
    )

    a1, a2, a3 = st.columns(3)
    nuevo_estado = a1.selectbox("Estado de la visita", list(ESTADOS), index=list(ESTADOS).index(v["estado"]), format_func=ESTADOS.get)
    if nuevo_estado != v["estado"]:
        _api("PATCH", f"/api/visitas/{vid}", json={"estado": nuevo_estado})
        st.rerun()
    pdf = _api("GET", f"/api/visitas/{vid}/pdf").content
    a2.download_button("⬇️ Descargar PDF", pdf, file_name=f"Levantamiento_{v['cr'] or v['sucursal']}_{v['fecha']}.pdf", mime="application/pdf")
    a3.link_button("🔗 Abrir enlace para compartir", v["enlace"])
    st.code(v["enlace"], language=None)

    if d.get("observaciones"):
        st.info(f"**Observaciones del recorrido:** {d['observaciones']}")

    st.subheader("Actividades y folios")
    folios_de = lambda aid: [f for f in v["folios"] if f["actividad_id"] == aid]  # noqa: E731
    for zi, z in enumerate(d["zonas"], 1):
        if not z["actividades"]:
            continue
        st.markdown(f"#### {z.get('icono', '')} {zi}. {z['nombre']}")
        for ai, a in enumerate(z["actividades"], 1):
            with st.container(border=True):
                c = st.columns([5, 1])
                c[0].markdown(f"**{zi}.{ai} {a['descripcion']}**  \n{a['especialidad']} · {a.get('cantidad', '')} {a.get('unidad', '')}")
                c[1].markdown({"Alta": "🔴 Alta", "Media": "🟠 Media", "Baja": "🟢 Baja"}[a["prioridad"]])
                if a["fotos"]:
                    st.image([f"{url}/api/visitas/{vid}/fotos/{f}" + (f"?key={key}" if key else "") for f in a["fotos"]], width=160)
                for f in folios_de(a["id"]):
                    st.markdown(f"🔗 `{f['folio']}` · {f['estatus']}")
                with st.form(f"folio-{a['id']}", clear_on_submit=True, border=False):
                    fc = st.columns([3, 2, 1])
                    folio = fc[0].text_input("Folio", placeholder="Nº de folio", label_visibility="collapsed")
                    est = fc[1].selectbox("Estatus", ESTATUS_FOLIO, label_visibility="collapsed")
                    if fc[2].form_submit_button("Asignar") and folio.strip():
                        _api("POST", f"/api/visitas/{vid}/folios", json={"folio": folio, "actividad_id": a["id"], "descripcion": a["descripcion"], "estatus": est})
                        st.rerun()

    with st.expander("Historial de versiones del reporte"):
        for r in v["reportes"]:
            st.write(f"Versión {r['version']} · recibido {r['recibido'][:16].replace('T', ' ')}")


st.set_page_config(page_title="Ordena · Reportes de visita", page_icon="📋", layout="wide")
vista_reportes_visita()
