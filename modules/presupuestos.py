"""
Módulo de Gestión Presupuestaria
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date
from modules.data_manager import DataManager
import plotly.express as px
import plotly.graph_objects as go

def render_presupuestos(data_manager: DataManager):
    """Renderiza la interfaz de gestión presupuestaria"""

    st.header("Gestión Presupuestaria")

    # Tabs
    tab1, tab2, tab3 = st.tabs(["💰 Presupuestos", "💳 Gastos", "📊 Análisis Financiero"])

    with tab1:
        render_presupuestos_tab(data_manager)

    with tab2:
        render_gastos_tab(data_manager)

    with tab3:
        render_analisis_financiero(data_manager)


def render_presupuestos_tab(data_manager: DataManager):
    """Renderiza la pestaña de presupuestos"""

    st.subheader("Presupuestos")

    # Botón para agregar nuevo presupuesto
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nuevo Presupuesto", use_container_width=True):
            st.session_state.show_new_presupuesto_form = True

    # Formulario para nuevo presupuesto
    if st.session_state.get('show_new_presupuesto_form', False):
        with st.form("new_presupuesto_form"):
            st.subheader("Nuevo Presupuesto")

            nombre = st.text_input("Nombre del Presupuesto*")
            descripcion = st.text_area("Descripción")
            categoria = st.selectbox(
                "Categoría",
                ["Operativo", "Marketing", "Recursos Humanos", "Tecnología", "Infraestructura", "Investigación", "Otro"]
            )

            col1, col2 = st.columns(2)
            with col1:
                monto_asignado = st.number_input("Monto Asignado*", min_value=0.0, step=1000.0)
                fecha_inicio = st.date_input("Fecha de Inicio", value=date.today())

            with col2:
                periodo = st.selectbox("Período", ["Mensual", "Trimestral", "Semestral", "Anual"])
                fecha_fin = st.date_input("Fecha de Fin")

            # Asignar a proyecto o departamento
            tipo_asignacion = st.radio("Asignar a:", ["Proyecto", "Departamento", "General"])

            asignacion_id = None
            if tipo_asignacion == "Proyecto":
                proyectos = data_manager.get_proyectos()
                if proyectos:
                    asignacion_id = st.selectbox(
                        "Proyecto",
                        options=[p['id'] for p in proyectos],
                        format_func=lambda x: next(p['nombre'] for p in proyectos if p['id'] == x)
                    )
                else:
                    st.warning("No hay proyectos disponibles")

            elif tipo_asignacion == "Departamento":
                departamentos = data_manager.get_departamentos()
                if departamentos:
                    asignacion_id = st.selectbox(
                        "Departamento",
                        options=[d['id'] for d in departamentos],
                        format_func=lambda x: next(d['nombre'] for d in departamentos if d['id'] == x)
                    )
                else:
                    st.warning("No hay departamentos disponibles")

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Guardar Presupuesto", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and nombre and monto_asignado > 0:
                presupuesto = {
                    'nombre': nombre,
                    'descripcion': descripcion,
                    'categoria': categoria,
                    'monto_asignado': monto_asignado,
                    'fecha_inicio': fecha_inicio.isoformat(),
                    'fecha_fin': fecha_fin.isoformat(),
                    'periodo': periodo,
                    'tipo_asignacion': tipo_asignacion,
                    'asignacion_id': asignacion_id
                }
                data_manager.add_presupuesto(presupuesto)
                st.success(f"Presupuesto '{nombre}' creado exitosamente!")
                st.session_state.show_new_presupuesto_form = False
                st.rerun()
            elif submit:
                st.error("El nombre y monto del presupuesto son obligatorios")

            if cancel:
                st.session_state.show_new_presupuesto_form = False
                st.rerun()

    # Mostrar presupuestos
    presupuestos = data_manager.get_presupuestos()

    if presupuestos:
        # Filtro por categoría
        categorias_unicas = list(set([p['categoria'] for p in presupuestos]))
        filtro_categoria = st.multiselect(
            "Filtrar por Categoría",
            categorias_unicas,
            default=None
        )

        presupuestos_filtrados = presupuestos
        if filtro_categoria:
            presupuestos_filtrados = [p for p in presupuestos if p['categoria'] in filtro_categoria]

        # Mostrar presupuestos en tarjetas
        for presupuesto in presupuestos_filtrados:
            # Calcular gastos totales
            gastos = data_manager.get_gastos(presupuesto['id'])
            total_gastado = sum([g['monto'] for g in gastos])
            monto_asignado = presupuesto['monto_asignado']
            porcentaje_usado = (total_gastado / monto_asignado * 100) if monto_asignado > 0 else 0
            restante = monto_asignado - total_gastado

            # Color según el uso
            if porcentaje_usado >= 90:
                color_indicador = "🔴"
            elif porcentaje_usado >= 70:
                color_indicador = "🟡"
            else:
                color_indicador = "🟢"

            with st.expander(f"{color_indicador} {presupuesto['nombre']} - {presupuesto['categoria']}", expanded=False):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.write(f"**Descripción:** {presupuesto.get('descripcion', 'Sin descripción')}")
                    st.write(f"**Categoría:** {presupuesto['categoria']}")
                    st.write(f"**Período:** {presupuesto.get('periodo', 'N/A')}")
                    st.write(f"**Fecha Inicio:** {presupuesto.get('fecha_inicio', 'N/A')}")
                    st.write(f"**Fecha Fin:** {presupuesto.get('fecha_fin', 'N/A')}")

                    st.write("---")
                    st.write(f"**Monto Asignado:** ${monto_asignado:,.2f}")
                    st.write(f"**Total Gastado:** ${total_gastado:,.2f}")
                    st.write(f"**Restante:** ${restante:,.2f}")
                    st.write(f"**Uso:** {porcentaje_usado:.1f}%")

                    # Barra de progreso
                    st.progress(min(porcentaje_usado / 100, 1.0))

                    # Mostrar asignación
                    if presupuesto.get('tipo_asignacion') == 'Proyecto':
                        proyectos = data_manager.get_proyectos()
                        proyecto = next((p for p in proyectos if p['id'] == presupuesto.get('asignacion_id')), None)
                        if proyecto:
                            st.write(f"**Asignado a Proyecto:** {proyecto['nombre']}")
                    elif presupuesto.get('tipo_asignacion') == 'Departamento':
                        departamentos = data_manager.get_departamentos()
                        depto = next((d for d in departamentos if d['id'] == presupuesto.get('asignacion_id')), None)
                        if depto:
                            st.write(f"**Asignado a Departamento:** {depto['nombre']}")

                with col2:
                    st.metric("Gastos", len(gastos))
    else:
        st.info("No hay presupuestos registrados. Crea tu primer presupuesto!")


def render_gastos_tab(data_manager: DataManager):
    """Renderiza la pestaña de gastos"""

    st.subheader("Registro de Gastos")

    presupuestos = data_manager.get_presupuestos()

    if not presupuestos:
        st.warning("Primero debes crear un presupuesto antes de registrar gastos.")
        return

    # Botón para agregar nuevo gasto
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nuevo Gasto", use_container_width=True):
            st.session_state.show_new_gasto_form = True

    # Formulario para nuevo gasto
    if st.session_state.get('show_new_gasto_form', False):
        with st.form("new_gasto_form"):
            st.subheader("Nuevo Gasto")

            presupuesto_id = st.selectbox(
                "Presupuesto*",
                options=[p['id'] for p in presupuestos],
                format_func=lambda x: next(p['nombre'] for p in presupuestos if p['id'] == x)
            )

            col1, col2 = st.columns(2)
            with col1:
                descripcion = st.text_input("Descripción del Gasto*")
                monto = st.number_input("Monto*", min_value=0.0, step=10.0)

            with col2:
                fecha = st.date_input("Fecha", value=date.today())
                categoria = st.selectbox(
                    "Categoría",
                    ["Servicios", "Compras", "Salarios", "Equipamiento", "Marketing", "Capacitación", "Otro"]
                )

            proveedor = st.text_input("Proveedor/Beneficiario")
            notas = st.text_area("Notas")

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Registrar Gasto", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and descripcion and monto > 0:
                gasto = {
                    'presupuesto_id': presupuesto_id,
                    'descripcion': descripcion,
                    'monto': monto,
                    'fecha': fecha.isoformat(),
                    'categoria': categoria,
                    'proveedor': proveedor,
                    'notas': notas
                }
                data_manager.add_gasto(gasto)
                st.success(f"Gasto registrado exitosamente!")
                st.session_state.show_new_gasto_form = False
                st.rerun()
            elif submit:
                st.error("La descripción y monto del gasto son obligatorios")

            if cancel:
                st.session_state.show_new_gasto_form = False
                st.rerun()

    # Mostrar gastos
    gastos = data_manager.get_gastos()

    if gastos:
        # Filtro por presupuesto
        presupuesto_filtro = st.selectbox(
            "Filtrar por Presupuesto",
            options=[0] + [p['id'] for p in presupuestos],
            format_func=lambda x: "Todos los presupuestos" if x == 0 else next(p['nombre'] for p in presupuestos if p['id'] == x)
        )

        gastos_filtrados = gastos if presupuesto_filtro == 0 else [g for g in gastos if g['presupuesto_id'] == presupuesto_filtro]

        if gastos_filtrados:
            # Crear DataFrame
            df = pd.DataFrame(gastos_filtrados)
            df['presupuesto'] = df['presupuesto_id'].apply(
                lambda x: next((p['nombre'] for p in presupuestos if p['id'] == x), 'N/A')
            )

            # Seleccionar columnas
            columnas_mostrar = ['fecha', 'presupuesto', 'descripcion', 'categoria', 'monto', 'proveedor']
            df_mostrar = df[[col for col in columnas_mostrar if col in df.columns]]

            # Formatear monto
            if 'monto' in df_mostrar.columns:
                df_mostrar['monto'] = df_mostrar['monto'].apply(lambda x: f"${x:,.2f}")

            st.dataframe(df_mostrar, use_container_width=True)

            # Resumen
            st.write("---")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Gastos", len(gastos_filtrados))
            with col2:
                total = sum([g['monto'] for g in gastos_filtrados])
                st.metric("Monto Total", f"${total:,.2f}")
            with col3:
                promedio = total / len(gastos_filtrados) if gastos_filtrados else 0
                st.metric("Promedio", f"${promedio:,.2f}")
        else:
            st.info("No hay gastos para este presupuesto.")
    else:
        st.info("No hay gastos registrados. Registra tu primer gasto!")


def render_analisis_financiero(data_manager: DataManager):
    """Renderiza análisis financiero"""

    st.subheader("Análisis Financiero")

    presupuestos = data_manager.get_presupuestos()
    gastos = data_manager.get_gastos()

    if not presupuestos:
        st.info("No hay datos suficientes para mostrar análisis.")
        return

    # KPIs generales
    total_presupuestado = sum([p['monto_asignado'] for p in presupuestos])
    total_gastado = sum([g['monto'] for g in gastos])
    total_restante = total_presupuestado - total_gastado
    porcentaje_ejecutado = (total_gastado / total_presupuestado * 100) if total_presupuestado > 0 else 0

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Presupuestado", f"${total_presupuestado:,.2f}")

    with col2:
        st.metric("Total Gastado", f"${total_gastado:,.2f}")

    with col3:
        st.metric("Restante", f"${total_restante:,.2f}")

    with col4:
        st.metric("% Ejecutado", f"{porcentaje_ejecutado:.1f}%")

    st.write("---")

    # Gráficos
    col1, col2 = st.columns(2)

    with col1:
        # Presupuesto por categoría
        df_presupuestos = pd.DataFrame(presupuestos)
        if not df_presupuestos.empty:
            presupuesto_por_categoria = df_presupuestos.groupby('categoria')['monto_asignado'].sum().reset_index()
            presupuesto_por_categoria.columns = ['Categoría', 'Monto']

            fig = px.pie(
                presupuesto_por_categoria,
                values='Monto',
                names='Categoría',
                title='Distribución de Presupuesto por Categoría'
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Gastos por categoría
        if gastos:
            df_gastos = pd.DataFrame(gastos)
            if not df_gastos.empty and 'categoria' in df_gastos.columns:
                gastos_por_categoria = df_gastos.groupby('categoria')['monto'].sum().reset_index()
                gastos_por_categoria.columns = ['Categoría', 'Monto']

                fig = px.bar(
                    gastos_por_categoria,
                    x='Categoría',
                    y='Monto',
                    title='Gastos por Categoría',
                    color='Monto',
                    color_continuous_scale='Reds'
                )
                st.plotly_chart(fig, use_container_width=True)

    # Comparación presupuesto vs gastos
    st.write("---")
    st.subheader("Presupuesto vs Gastos por Presupuesto")

    datos_comparacion = []
    for presupuesto in presupuestos:
        gastos_presupuesto = [g for g in gastos if g['presupuesto_id'] == presupuesto['id']]
        total_gastado_p = sum([g['monto'] for g in gastos_presupuesto])

        datos_comparacion.append({
            'Presupuesto': presupuesto['nombre'],
            'Asignado': presupuesto['monto_asignado'],
            'Gastado': total_gastado_p,
            'Restante': presupuesto['monto_asignado'] - total_gastado_p
        })

    if datos_comparacion:
        df_comparacion = pd.DataFrame(datos_comparacion)

        fig = go.Figure(data=[
            go.Bar(name='Asignado', x=df_comparacion['Presupuesto'], y=df_comparacion['Asignado']),
            go.Bar(name='Gastado', x=df_comparacion['Presupuesto'], y=df_comparacion['Gastado'])
        ])

        fig.update_layout(
            barmode='group',
            title='Comparación: Presupuesto Asignado vs Gastado',
            xaxis_title='Presupuesto',
            yaxis_title='Monto ($)'
        )

        st.plotly_chart(fig, use_container_width=True)

        # Tabla resumen
        st.dataframe(df_comparacion, use_container_width=True)

    # Tendencia de gastos en el tiempo
    if gastos:
        st.write("---")
        st.subheader("Tendencia de Gastos")

        df_gastos = pd.DataFrame(gastos)
        if not df_gastos.empty and 'fecha' in df_gastos.columns:
            df_gastos['fecha'] = pd.to_datetime(df_gastos['fecha'])
            gastos_por_fecha = df_gastos.groupby('fecha')['monto'].sum().reset_index()

            fig = px.line(
                gastos_por_fecha,
                x='fecha',
                y='monto',
                title='Evolución de Gastos en el Tiempo',
                labels={'fecha': 'Fecha', 'monto': 'Monto ($)'}
            )
            st.plotly_chart(fig, use_container_width=True)
