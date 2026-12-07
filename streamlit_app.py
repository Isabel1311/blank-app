"""Generador de Vale de Salida de Almacén.

Permite capturar los datos del vale, subir el logo de la empresa y elegir
si el vale es válido para un solo día o para varios días (con un registro
de control diario). El resultado se descarga como HTML listo para imprimir
o guardar como PDF desde el navegador.
"""

import base64
import html
from datetime import date, timedelta

import pandas as pd
import streamlit as st

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
MAX_DIAS = 31

LOGO_PLACEHOLDER = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 64">
<rect x="1" y="1" width="158" height="62" rx="8" fill="none" stroke="#1f3a5f"
 stroke-width="2" stroke-dasharray="6 4"/>
<path d="M22 44V26l14-8 14 8v18H22z" fill="none" stroke="#1f3a5f" stroke-width="2.5"
 stroke-linejoin="round"/><rect x="31" y="33" width="10" height="11" fill="#1f3a5f"/>
<text x="62" y="30" font-family="Arial, sans-serif" font-size="13" font-weight="700"
 fill="#1f3a5f">TU LOGO</text>
<text x="62" y="46" font-family="Arial, sans-serif" font-size="10" fill="#5b6b7f">aquí</text>
</svg>"""


def esc(valor) -> str:
    return html.escape("" if valor is None or pd.isna(valor) else str(valor))


def fecha_larga(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def fecha_corta(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def logo_data_uri(archivo) -> str:
    if archivo is None:
        b64 = base64.b64encode(LOGO_PLACEHOLDER.encode()).decode()
        return f"data:image/svg+xml;base64,{b64}"
    b64 = base64.b64encode(archivo.getvalue()).decode()
    return f"data:{archivo.type};base64,{b64}"


def dias_de_vigencia(inicio: date, fin: date, solo_habiles: bool) -> list[date]:
    dias, actual = [], inicio
    while actual <= fin:
        if not (solo_habiles and actual.weekday() >= 5):
            dias.append(actual)
        actual += timedelta(days=1)
    return dias


CSS = """
* { box-sizing: border-box; }
body { margin: 0; padding: 16px; background: #eef1f5; font-family: Arial, Helvetica, sans-serif;
       color: #1d2733; font-size: 11px; }
.hoja { background: #fff; max-width: 820px; margin: 0 auto; padding: 22px 26px;
        border: 1px solid #c9d2dc; box-shadow: 0 2px 8px rgba(0,0,0,.08); }
.cab { display: grid; grid-template-columns: 170px 1fr 170px; gap: 14px; align-items: center;
       border-bottom: 3px solid VAR_COLOR; padding-bottom: 10px; }
.cab img { max-width: 170px; max-height: 70px; object-fit: contain; }
.empresa { text-align: center; }
.empresa h1 { margin: 0; font-size: 16px; letter-spacing: .5px; }
.empresa p { margin: 2px 0 0; color: #5b6b7f; font-size: 10px; }
.titulo { margin-top: 6px !important; font-size: 13px !important; font-weight: 700;
          color: VAR_COLOR !important; letter-spacing: 1px; }
.folio { border: 2px solid VAR_COLOR; border-radius: 6px; text-align: center; overflow: hidden; }
.folio div:first-child { background: VAR_COLOR; color: #fff; font-weight: 700; padding: 3px;
                         font-size: 10px; letter-spacing: 1px; }
.folio div:last-child { font-size: 17px; font-weight: 700; padding: 6px 4px; color: #b3261e; }
.vigencia { margin: 10px 0; padding: 7px 10px; border-radius: 6px; font-weight: 700;
            display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap;
            background: VAR_SOFT; border: 1px solid VAR_COLOR; }
.vigencia span { font-weight: 400; }
.tag { background: VAR_COLOR; color: #fff; padding: 1px 8px; border-radius: 10px; font-size: 10px; }
.datos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0; border: 1px solid #9aa7b5;
         margin-bottom: 10px; }
.datos > div { padding: 5px 7px; border-right: 1px solid #c9d2dc; border-bottom: 1px solid #c9d2dc;
             min-height: 34px; }
.datos > div:nth-child(3n) { border-right: none; }
.datos b { display: block; font-size: 8.5px; text-transform: uppercase; color: #5b6b7f;
           letter-spacing: .4px; margin-bottom: 2px; }
.datos .ancho { grid-column: span 3; border-right: none; }
.checks { display: flex; gap: 14px; flex-wrap: wrap; }
.checks span::before { content: "☐ "; }
.checks span.si::before { content: "☒ "; font-weight: 700; }
h2 { font-size: 10.5px; text-transform: uppercase; letter-spacing: .6px; margin: 12px 0 4px;
     color: VAR_COLOR; }
table { width: 100%; border-collapse: collapse; }
th { background: VAR_COLOR; color: #fff; font-size: 9px; text-transform: uppercase; padding: 5px 4px;
     border: 1px solid VAR_COLOR; letter-spacing: .3px; }
td { border: 1px solid #9aa7b5; padding: 5px 5px; height: 22px; vertical-align: middle; }
td.c { text-align: center; }
tbody tr:nth-child(even) td { background: #f7f9fb; }
.control td { height: 28px; }
.nota { font-size: 9px; color: #5b6b7f; margin-top: 3px; }
.obs { border: 1px solid #9aa7b5; min-height: 40px; padding: 6px; white-space: pre-wrap; }
.firmas { display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; margin-top: 34px; }
.firmas div { border-top: 1px solid #1d2733; text-align: center; padding-top: 4px; font-size: 9.5px; }
.firmas small { display: block; color: #5b6b7f; font-size: 8.5px; margin-top: 1px; }
.pie { display: flex; justify-content: space-between; margin-top: 14px; font-size: 8.5px;
       color: #5b6b7f; border-top: 1px dashed #c9d2dc; padding-top: 5px; }
@media print {
  @page { size: letter; margin: 10mm; }
  body { background: #fff; padding: 0; }
  .hoja { border: none; box-shadow: none; max-width: none; padding: 0; }
  th, .folio div:first-child, .tag, .vigencia { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .control tr { page-break-inside: avoid; }
}
"""


def construir_html(d: dict) -> str:
    color = d["color"]
    css = CSS.replace("VAR_COLOR", color).replace("VAR_SOFT", color + "14")

    filas_art = ""
    for i, fila in enumerate(d["articulos"], start=1):
        filas_art += (
            f"<tr><td class='c'>{i}</td><td>{esc(fila.get('Código'))}</td>"
            f"<td>{esc(fila.get('Descripción'))}</td><td class='c'>{esc(fila.get('Unidad'))}</td>"
            f"<td class='c'>{esc(fila.get('Cantidad'))}</td><td>{esc(fila.get('Observaciones'))}</td></tr>"
        )
    for i in range(len(d["articulos"]) + 1, d["min_filas"] + 1):
        filas_art += f"<tr><td class='c'>{i}</td><td></td><td></td><td></td><td></td><td></td></tr>"

    motivos = "".join(
        f"<span class='{'si' if m == d['motivo'] else ''}'>{esc(m)}</span>"
        for m in ["Venta", "Préstamo", "Reparación", "Traslado", "Consumo interno", "Otro"]
    )
    retorno = (
        f"<span class='{'si' if d['retorno'] else ''}'>Con retorno</span>"
        f"<span class='{'' if d['retorno'] else 'si'}'>Sin retorno</span>"
    )

    dias = d["dias"]
    if len(dias) > 1:
        vigencia = (
            f"<div class='vigencia'><div>VIGENCIA: <span>del {fecha_larga(dias[0])} "
            f"al {fecha_larga(dias[-1])}</span></div>"
            f"<div class='tag'>VALE MULTIDÍA · {len(dias)} días</div></div>"
        )
        filas_ctrl = "".join(
            f"<tr><td class='c'>{n}</td><td class='c'>{DIAS[x.weekday()]}</td>"
            f"<td class='c'>{fecha_corta(x)}</td><td></td><td></td><td></td><td></td><td></td></tr>"
            for n, x in enumerate(dias, start=1)
        )
        control = f"""
<h2>Registro de salidas por día</h2>
<table class="control"><thead><tr>
<th style="width:5%">#</th><th style="width:11%">Día</th><th style="width:12%">Fecha</th>
<th style="width:10%">Hora</th><th style="width:17%">Artículos / cantidad</th>
<th style="width:15%">Entrega almacén</th><th style="width:15%">Recibe</th><th style="width:15%">Vigilancia</th>
</tr></thead><tbody>{filas_ctrl}</tbody></table>
<p class="nota">Este vale es válido únicamente en las fechas listadas. Cada salida debe registrarse y
firmarse en su renglón; las cantidades acumuladas no deben exceder lo autorizado arriba.
Renglones no utilizados deberán cancelarse con una línea.</p>"""
    else:
        vigencia = (
            f"<div class='vigencia'><div>FECHA DE SALIDA: <span>{fecha_larga(dias[0])}</span></div>"
            f"<div class='tag'>VÁLIDO SOLO ESTE DÍA</div></div>"
        )
        control = ""

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vale de salida {esc(d['folio'])}</title><style>{css}</style></head>
<body><div class="hoja">
<div class="cab">
  <img src="{d['logo']}" alt="Logo">
  <div class="empresa">
    <h1>{esc(d['empresa'])}</h1>
    <p>{esc(d['direccion'])}</p>
    <p class="titulo">VALE DE SALIDA DE ALMACÉN</p>
  </div>
  <div class="folio"><div>FOLIO</div><div>{esc(d['folio'])}</div></div>
</div>
{vigencia}
<div class="datos">
  <div><b>Fecha de emisión</b>{fecha_corta(d['emision'])}</div>
  <div><b>Almacén de origen</b>{esc(d['almacen'])}</div>
  <div><b>Destino</b>{esc(d['destino'])}</div>
  <div><b>Solicitante</b>{esc(d['solicitante'])}</div>
  <div><b>Departamento / área</b>{esc(d['departamento'])}</div>
  <div><b>Centro de costo / proyecto</b>{esc(d['centro_costo'])}</div>
  <div><b>Persona que retira</b>{esc(d['receptor'])}</div>
  <div><b>Vehículo / placas</b>{esc(d['vehiculo'])}</div>
  <div><b>Fecha estimada de retorno</b>{esc(d['fecha_retorno'])}</div>
  <div class="ancho"><b>Motivo de salida</b><div class="checks">{motivos}</div></div>
  <div class="ancho"><b>Tipo</b><div class="checks">{retorno}</div></div>
</div>
<h2>Material autorizado</h2>
<table><thead><tr>
<th style="width:5%">#</th><th style="width:13%">Código</th><th style="width:40%">Descripción</th>
<th style="width:9%">Unidad</th><th style="width:9%">Cantidad</th><th>Observaciones</th>
</tr></thead><tbody>{filas_art}</tbody></table>
{control}
<h2>Observaciones</h2>
<div class="obs">{esc(d['observaciones'])}</div>
<div class="firmas">
  <div>Solicita<small>{esc(d['solicitante']) or 'Nombre y firma'}</small></div>
  <div>Autoriza<small>{esc(d['autoriza']) or 'Nombre y firma'}</small></div>
  <div>Entrega almacén<small>{esc(d['almacenista']) or 'Nombre y firma'}</small></div>
  <div>Vigilancia<small>Nombre y firma</small></div>
</div>
<div class="pie"><span>Original: Almacén · Copia: Vigilancia · Copia: Solicitante</span>
<span>Folio {esc(d['folio'])}</span></div>
</div></body></html>"""


# ---------------------------------------------------------------- Interfaz
st.set_page_config(page_title="Vale de salida de almacén", page_icon="📦", layout="wide")
st.title("📦 Vale de salida de almacén")
st.caption("Llena los datos, sube tu logo y descarga el vale listo para imprimir o guardar como PDF.")

with st.sidebar:
    st.header("Empresa")
    logo = st.file_uploader("Logo", type=["png", "jpg", "jpeg", "svg", "webp"])
    empresa = st.text_input("Nombre de la empresa", "Mi Empresa S.A. de C.V.")
    direccion = st.text_input("Dirección / RFC", "Calle Principal 123, Ciudad · RFC XXX000000XX0")
    color = st.color_picker("Color del formato", "#1f3a5f")
    min_filas = st.slider("Renglones mínimos de material", 3, 20, 8)

c1, c2, c3 = st.columns(3)
folio = c1.text_input("Folio", "VS-000001")
emision = c2.date_input("Fecha de emisión", date.today(), format="DD/MM/YYYY")
almacen = c3.text_input("Almacén de origen", "Almacén general")

st.subheader("Vigencia")
modo = st.radio("¿Cuántos días se usará el vale?", ["Un solo día", "Varios días"], horizontal=True)
if modo == "Un solo día":
    dia = st.date_input("Fecha de salida", date.today(), format="DD/MM/YYYY")
    dias = [dia]
else:
    v1, v2, v3 = st.columns([1, 1, 1])
    inicio = v1.date_input("Desde", date.today(), format="DD/MM/YYYY")
    fin = v2.date_input("Hasta", date.today() + timedelta(days=4), format="DD/MM/YYYY")
    solo_habiles = v3.checkbox("Solo días hábiles (lun–vie)", value=True)
    if fin < inicio:
        st.error("La fecha final debe ser igual o posterior a la inicial.")
        st.stop()
    dias = dias_de_vigencia(inicio, fin, solo_habiles)
    if not dias:
        st.error("El rango elegido no contiene días hábiles.")
        st.stop()
    if len(dias) > MAX_DIAS:
        st.warning(f"Se limitó la vigencia a {MAX_DIAS} días.")
        dias = dias[:MAX_DIAS]
    st.info(
        f"El vale tendrá vigencia de **{len(dias)} días** e incluirá un registro de "
        "salidas con un renglón por día para hora, cantidad y firmas."
    )

st.subheader("Datos de la salida")
d1, d2, d3 = st.columns(3)
solicitante = d1.text_input("Solicitante")
departamento = d2.text_input("Departamento / área")
centro_costo = d3.text_input("Centro de costo / proyecto")
receptor = d1.text_input("Persona que retira")
vehiculo = d2.text_input("Vehículo / placas")
destino = d3.text_input("Destino")
motivo = d1.selectbox("Motivo", ["Consumo interno", "Venta", "Préstamo", "Reparación", "Traslado", "Otro"])
retorno = d2.toggle("El material regresa (con retorno)")
fecha_retorno = ""
if retorno:
    fecha_retorno = fecha_corta(
        d3.date_input("Fecha estimada de retorno", dias[-1], format="DD/MM/YYYY")
    )

st.subheader("Material")
articulos_df = st.data_editor(
    pd.DataFrame(
        [{"Código": "", "Descripción": "", "Unidad": "pza", "Cantidad": None, "Observaciones": ""}]
    ),
    num_rows="dynamic",
    width="stretch",
    column_config={
        "Cantidad": st.column_config.NumberColumn(min_value=0, step=1),
        "Unidad": st.column_config.SelectboxColumn(
            options=["pza", "caja", "kg", "lt", "m", "juego", "rollo", "paquete"]
        ),
    },
)
articulos = [
    fila for fila in articulos_df.to_dict("records")
    if any(str(v).strip() not in ("", "None", "nan") for v in fila.values())
]

f1, f2, f3 = st.columns(3)
autoriza = f1.text_input("Autoriza (nombre)")
almacenista = f2.text_input("Entrega almacén (nombre)")
observaciones = st.text_area("Observaciones")

vale = construir_html(
    {
        "logo": logo_data_uri(logo), "empresa": empresa, "direccion": direccion, "color": color,
        "folio": folio, "emision": emision, "almacen": almacen, "dias": dias,
        "solicitante": solicitante, "departamento": departamento, "centro_costo": centro_costo,
        "receptor": receptor, "vehiculo": vehiculo, "destino": destino, "motivo": motivo,
        "retorno": retorno, "fecha_retorno": fecha_retorno, "articulos": articulos,
        "min_filas": min_filas, "autoriza": autoriza, "almacenista": almacenista,
        "observaciones": observaciones,
    }
)

st.divider()
st.subheader("Vista previa")
st.download_button(
    "⬇️ Descargar vale (HTML para imprimir / PDF)",
    data=vale,
    file_name=f"vale_salida_{folio or 'sin_folio'}.html",
    mime="text/html",
    type="primary",
)
st.caption("Abre el archivo descargado y usa Imprimir → Guardar como PDF (tamaño carta).")
# Todo el texto capturado se escapa en construir_html y el logo va como <img>.
st.iframe(vale, height=1150 + 30 * (len(dias) if len(dias) > 1 else 0))
