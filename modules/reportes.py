"""
Módulo de Reportes y Análisis
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date
from modules.data_manager import DataManager
import plotly.express as px
import plotly.graph_objects as go

def render_reportes(data_manager: DataManager):
    """Renderiza la interfaz de reportes y análisis"""

    st.header("Reportes y Análisis")

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Dashboard General",
        "📈 Indicadores Clave",
        "📑 Reportes Personalizados",
        "💾 Exportar Datos"
    ])

    with tab1:
        render_dashboard(data_manager)

    with tab2:
        render_kpis(data_manager)

    with tab3:
        render_reportes_personalizados(data_manager)

    with tab4:
        render_exportar_datos(data_manager)


def render_dashboard(data_manager: DataManager):
    """Renderiza el dashboard general"""

    st.subheader("Dashboard General de Operaciones")

    # Obtener todos los datos
    proyectos = data_manager.get_proyectos()
    tareas = data_manager.get_tareas()
    empleados = data_manager.get_empleados()
    departamentos = data_manager.get_departamentos()
    presupuestos = data_manager.get_presupuestos()
    gastos = data_manager.get_gastos()
    eventos = data_manager.get_eventos()

    # KPIs principales
    st.write("### Resumen Ejecutivo")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Proyectos Activos", len([p for p in proyectos if p.get('estado') == 'En Progreso']))
        st.metric("Total Proyectos", len(proyectos))

    with col2:
        tareas_pendientes = len([t for t in tareas if t.get('estado') in ['Por Hacer', 'En Progreso']])
        st.metric("Tareas Pendientes", tareas_pendientes)
        st.metric("Total Tareas", len(tareas))

    with col3:
        empleados_activos = len([e for e in empleados if e.get('estado') == 'Activo'])
        st.metric("Empleados Activos", empleados_activos)
        st.metric("Total Empleados", len(empleados))

    with col4:
        total_presupuestado = sum([p.get('monto_asignado', 0) for p in presupuestos])
        total_gastado = sum([g.get('monto', 0) for g in gastos])
        st.metric("Presupuesto Total", f"${total_presupuestado:,.0f}")
        st.metric("Gastado", f"${total_gastado:,.0f}")

    st.write("---")

    # Gráficos principales
    col1, col2 = st.columns(2)

    with col1:
        # Estado de proyectos
        if proyectos:
            df_proyectos = pd.DataFrame(proyectos)
            if 'estado' in df_proyectos.columns:
                estado_proyectos = df_proyectos['estado'].value_counts().reset_index()
                estado_proyectos.columns = ['Estado', 'Cantidad']

                fig = px.pie(
                    estado_proyectos,
                    values='Cantidad',
                    names='Estado',
                    title='Estado de Proyectos',
                    hole=0.4
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de proyectos")

    with col2:
        # Estado de tareas
        if tareas:
            df_tareas = pd.DataFrame(tareas)
            if 'estado' in df_tareas.columns:
                estado_tareas = df_tareas['estado'].value_counts().reset_index()
                estado_tareas.columns = ['Estado', 'Cantidad']

                fig = px.bar(
                    estado_tareas,
                    x='Estado',
                    y='Cantidad',
                    title='Estado de Tareas',
                    color='Cantidad',
                    color_continuous_scale='Blues'
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de tareas")

    st.write("---")

    col1, col2 = st.columns(2)

    with col1:
        # Empleados por departamento
        if empleados and departamentos:
            df_empleados = pd.DataFrame(empleados)
            if 'departamento_id' in df_empleados.columns:
                df_empleados['departamento'] = df_empleados['departamento_id'].apply(
                    lambda x: next((d['nombre'] for d in departamentos if d['id'] == x), 'Sin departamento') if x else 'Sin departamento'
                )

                empleados_por_depto = df_empleados['departamento'].value_counts().reset_index()
                empleados_por_depto.columns = ['Departamento', 'Empleados']

                fig = px.bar(
                    empleados_por_depto,
                    x='Departamento',
                    y='Empleados',
                    title='Empleados por Departamento',
                    color='Empleados',
                    color_continuous_scale='Greens'
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de empleados o departamentos")

    with col2:
        # Ejecución presupuestaria
        if presupuestos and gastos:
            datos_presupuesto = []
            for presupuesto in presupuestos:
                gastos_presupuesto = [g for g in gastos if g.get('presupuesto_id') == presupuesto['id']]
                total_gastado = sum([g.get('monto', 0) for g in gastos_presupuesto])
                datos_presupuesto.append({
                    'Presupuesto': presupuesto['nombre'][:20],
                    'Asignado': presupuesto.get('monto_asignado', 0),
                    'Gastado': total_gastado
                })

            if datos_presupuesto:
                df_presupuesto = pd.DataFrame(datos_presupuesto)

                fig = go.Figure(data=[
                    go.Bar(name='Asignado', x=df_presupuesto['Presupuesto'], y=df_presupuesto['Asignado']),
                    go.Bar(name='Gastado', x=df_presupuesto['Presupuesto'], y=df_presupuesto['Gastado'])
                ])

                fig.update_layout(
                    barmode='group',
                    title='Ejecución Presupuestaria',
                    xaxis_title='Presupuesto',
                    yaxis_title='Monto ($)'
                )

                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay datos de presupuestos")

    # Próximos eventos
    st.write("---")
    st.write("### Próximos Eventos")

    if eventos:
        hoy = date.today().isoformat()
        eventos_proximos = [e for e in eventos if e.get('fecha_inicio', '') >= hoy]
        eventos_proximos = sorted(eventos_proximos, key=lambda x: x.get('fecha_inicio', ''))[:5]

        if eventos_proximos:
            for evento in eventos_proximos:
                st.write(f"📅 **{evento['titulo']}** - {evento.get('fecha_inicio')} ({evento.get('tipo', 'N/A')})")
        else:
            st.info("No hay eventos próximos")
    else:
        st.info("No hay eventos registrados")


def render_kpis(data_manager: DataManager):
    """Renderiza indicadores clave de rendimiento"""

    st.subheader("Indicadores Clave de Rendimiento (KPIs)")

    # Obtener datos
    proyectos = data_manager.get_proyectos()
    tareas = data_manager.get_tareas()
    empleados = data_manager.get_empleados()
    presupuestos = data_manager.get_presupuestos()
    gastos = data_manager.get_gastos()

    # KPIs de Proyectos
    st.write("### KPIs de Proyectos")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        tasa_completados = (len([p for p in proyectos if p.get('estado') == 'Completado']) / len(proyectos) * 100) if proyectos else 0
        st.metric("Tasa de Proyectos Completados", f"{tasa_completados:.1f}%")

    with col2:
        proyectos_en_progreso = len([p for p in proyectos if p.get('estado') == 'En Progreso'])
        st.metric("Proyectos en Progreso", proyectos_en_progreso)

    with col3:
        proyectos_atrasados = 0
        hoy = date.today().isoformat()
        for p in proyectos:
            if p.get('estado') != 'Completado' and p.get('fecha_fin', '9999-12-31') < hoy:
                proyectos_atrasados += 1
        st.metric("Proyectos Atrasados", proyectos_atrasados)

    with col4:
        prioridad_critica = len([p for p in proyectos if p.get('prioridad') == 'Crítica'])
        st.metric("Proyectos Críticos", prioridad_critica)

    # KPIs de Tareas
    st.write("---")
    st.write("### KPIs de Tareas")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        tasa_tareas_completadas = (len([t for t in tareas if t.get('estado') == 'Completada']) / len(tareas) * 100) if tareas else 0
        st.metric("Tasa de Tareas Completadas", f"{tasa_tareas_completadas:.1f}%")

    with col2:
        tareas_en_progreso = len([t for t in tareas if t.get('estado') == 'En Progreso'])
        st.metric("Tareas en Progreso", tareas_en_progreso)

    with col3:
        tareas_vencidas = 0
        for t in tareas:
            if t.get('estado') != 'Completada' and t.get('fecha_vencimiento', '9999-12-31') < hoy:
                tareas_vencidas += 1
        st.metric("Tareas Vencidas", tareas_vencidas)

    with col4:
        promedio_tareas_por_proyecto = len(tareas) / len(proyectos) if proyectos else 0
        st.metric("Promedio Tareas/Proyecto", f"{promedio_tareas_por_proyecto:.1f}")

    # KPIs Financieros
    st.write("---")
    st.write("### KPIs Financieros")
    col1, col2, col3, col4 = st.columns(4)

    total_presupuestado = sum([p.get('monto_asignado', 0) for p in presupuestos])
    total_gastado = sum([g.get('monto', 0) for g in gastos])

    with col1:
        st.metric("Presupuesto Total", f"${total_presupuestado:,.2f}")

    with col2:
        st.metric("Total Ejecutado", f"${total_gastado:,.2f}")

    with col3:
        porcentaje_ejecucion = (total_gastado / total_presupuestado * 100) if total_presupuestado > 0 else 0
        st.metric("% Ejecución Presupuestaria", f"{porcentaje_ejecucion:.1f}%")

    with col4:
        disponible = total_presupuestado - total_gastado
        st.metric("Presupuesto Disponible", f"${disponible:,.2f}")

    # KPIs de Recursos Humanos
    st.write("---")
    st.write("### KPIs de Recursos Humanos")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Empleados", len(empleados))

    with col2:
        empleados_activos = len([e for e in empleados if e.get('estado') == 'Activo'])
        tasa_activos = (empleados_activos / len(empleados) * 100) if empleados else 0
        st.metric("Tasa de Empleados Activos", f"{tasa_activos:.1f}%")

    with col3:
        nomina_mensual = sum([e.get('salario', 0) for e in empleados])
        st.metric("Nómina Total", f"${nomina_mensual:,.2f}")

    with col4:
        salario_promedio = nomina_mensual / len(empleados) if empleados else 0
        st.metric("Salario Promedio", f"${salario_promedio:,.2f}")

    # Gráfico de tendencias
    st.write("---")
    st.write("### Tendencias")

    if gastos:
        df_gastos = pd.DataFrame(gastos)
        if 'fecha' in df_gastos.columns:
            df_gastos['fecha'] = pd.to_datetime(df_gastos['fecha'])
            df_gastos['mes'] = df_gastos['fecha'].dt.to_period('M').astype(str)

            gastos_por_mes = df_gastos.groupby('mes')['monto'].sum().reset_index()

            fig = px.line(
                gastos_por_mes,
                x='mes',
                y='monto',
                title='Tendencia de Gastos Mensuales',
                labels={'mes': 'Mes', 'monto': 'Monto ($)'},
                markers=True
            )
            st.plotly_chart(fig, use_container_width=True)


def render_reportes_personalizados(data_manager: DataManager):
    """Renderiza reportes personalizados"""

    st.subheader("Reportes Personalizados")

    tipo_reporte = st.selectbox(
        "Seleccionar tipo de reporte",
        [
            "Reporte de Proyectos por Estado",
            "Reporte de Tareas por Empleado",
            "Reporte de Gastos por Categoría",
            "Reporte de Recursos Humanos",
            "Reporte de Utilización de Presupuesto"
        ]
    )

    if tipo_reporte == "Reporte de Proyectos por Estado":
        generar_reporte_proyectos(data_manager)

    elif tipo_reporte == "Reporte de Tareas por Empleado":
        generar_reporte_tareas_empleado(data_manager)

    elif tipo_reporte == "Reporte de Gastos por Categoría":
        generar_reporte_gastos_categoria(data_manager)

    elif tipo_reporte == "Reporte de Recursos Humanos":
        generar_reporte_rrhh(data_manager)

    elif tipo_reporte == "Reporte de Utilización de Presupuesto":
        generar_reporte_presupuesto(data_manager)


def generar_reporte_proyectos(data_manager: DataManager):
    """Genera reporte de proyectos por estado"""

    proyectos = data_manager.get_proyectos()
    tareas = data_manager.get_tareas()

    if not proyectos:
        st.info("No hay proyectos para reportar")
        return

    df_proyectos = pd.DataFrame(proyectos)

    # Agregar estadísticas de tareas
    df_proyectos['total_tareas'] = df_proyectos['id'].apply(
        lambda x: len([t for t in tareas if t.get('proyecto_id') == x])
    )
    df_proyectos['tareas_completadas'] = df_proyectos['id'].apply(
        lambda x: len([t for t in tareas if t.get('proyecto_id') == x and t.get('estado') == 'Completada'])
    )

    # Seleccionar columnas
    columnas = ['nombre', 'estado', 'prioridad', 'fecha_inicio', 'fecha_fin', 'presupuesto', 'total_tareas', 'tareas_completadas']
    df_reporte = df_proyectos[[col for col in columnas if col in df_proyectos.columns]]

    st.dataframe(df_reporte, use_container_width=True)

    # Visualización
    if 'estado' in df_proyectos.columns:
        estado_count = df_proyectos['estado'].value_counts().reset_index()
        estado_count.columns = ['Estado', 'Cantidad']

        fig = px.bar(
            estado_count,
            x='Estado',
            y='Cantidad',
            title='Proyectos por Estado',
            color='Cantidad'
        )
        st.plotly_chart(fig, use_container_width=True)


def generar_reporte_tareas_empleado(data_manager: DataManager):
    """Genera reporte de tareas por empleado"""

    tareas = data_manager.get_tareas()

    if not tareas:
        st.info("No hay tareas para reportar")
        return

    df_tareas = pd.DataFrame(tareas)

    if 'asignado_a' in df_tareas.columns:
        # Agrupar por empleado
        tareas_por_empleado = df_tareas.groupby('asignado_a').agg({
            'nombre': 'count',
            'estado': lambda x: (x == 'Completada').sum()
        }).reset_index()

        tareas_por_empleado.columns = ['Empleado', 'Total Tareas', 'Tareas Completadas']
        tareas_por_empleado['Pendientes'] = tareas_por_empleado['Total Tareas'] - tareas_por_empleado['Tareas Completadas']
        tareas_por_empleado['% Completado'] = (tareas_por_empleado['Tareas Completadas'] / tareas_por_empleado['Total Tareas'] * 100).round(2)

        st.dataframe(tareas_por_empleado, use_container_width=True)

        # Gráfico
        fig = px.bar(
            tareas_por_empleado,
            x='Empleado',
            y=['Tareas Completadas', 'Pendientes'],
            title='Tareas por Empleado',
            barmode='stack'
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No hay información de asignación de tareas")


def generar_reporte_gastos_categoria(data_manager: DataManager):
    """Genera reporte de gastos por categoría"""

    gastos = data_manager.get_gastos()

    if not gastos:
        st.info("No hay gastos para reportar")
        return

    df_gastos = pd.DataFrame(gastos)

    # Agrupar por categoría
    gastos_por_categoria = df_gastos.groupby('categoria').agg({
        'monto': ['sum', 'count', 'mean']
    }).reset_index()

    gastos_por_categoria.columns = ['Categoría', 'Total', 'Cantidad', 'Promedio']
    gastos_por_categoria = gastos_por_categoria.round(2)

    st.dataframe(gastos_por_categoria, use_container_width=True)

    # Gráficos
    col1, col2 = st.columns(2)

    with col1:
        fig = px.pie(
            gastos_por_categoria,
            values='Total',
            names='Categoría',
            title='Distribución de Gastos por Categoría'
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(
            gastos_por_categoria,
            x='Categoría',
            y='Cantidad',
            title='Cantidad de Gastos por Categoría',
            color='Cantidad'
        )
        st.plotly_chart(fig, use_container_width=True)


def generar_reporte_rrhh(data_manager: DataManager):
    """Genera reporte de recursos humanos"""

    empleados = data_manager.get_empleados()
    departamentos = data_manager.get_departamentos()

    if not empleados:
        st.info("No hay empleados para reportar")
        return

    df_empleados = pd.DataFrame(empleados)

    # Agregar nombre del departamento
    if departamentos and 'departamento_id' in df_empleados.columns:
        df_empleados['departamento'] = df_empleados['departamento_id'].apply(
            lambda x: next((d['nombre'] for d in departamentos if d['id'] == x), 'Sin departamento') if x else 'Sin departamento'
        )

    # Seleccionar columnas
    columnas = ['nombre', 'cargo', 'departamento', 'estado', 'fecha_contratacion', 'salario']
    df_reporte = df_empleados[[col for col in columnas if col in df_empleados.columns]]

    st.dataframe(df_reporte, use_container_width=True)

    # Estadísticas
    st.write("---")
    st.write("### Estadísticas")

    col1, col2 = st.columns(2)

    with col1:
        if 'departamento' in df_empleados.columns:
            empleados_por_depto = df_empleados['departamento'].value_counts().reset_index()
            empleados_por_depto.columns = ['Departamento', 'Cantidad']

            fig = px.bar(
                empleados_por_depto,
                x='Departamento',
                y='Cantidad',
                title='Empleados por Departamento',
                color='Cantidad'
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        if 'estado' in df_empleados.columns:
            empleados_por_estado = df_empleados['estado'].value_counts().reset_index()
            empleados_por_estado.columns = ['Estado', 'Cantidad']

            fig = px.pie(
                empleados_por_estado,
                values='Cantidad',
                names='Estado',
                title='Empleados por Estado'
            )
            st.plotly_chart(fig, use_container_width=True)


def generar_reporte_presupuesto(data_manager: DataManager):
    """Genera reporte de utilización de presupuesto"""

    presupuestos = data_manager.get_presupuestos()
    gastos = data_manager.get_gastos()

    if not presupuestos:
        st.info("No hay presupuestos para reportar")
        return

    datos = []
    for presupuesto in presupuestos:
        gastos_presupuesto = [g for g in gastos if g.get('presupuesto_id') == presupuesto['id']]
        total_gastado = sum([g.get('monto', 0) for g in gastos_presupuesto])
        monto_asignado = presupuesto.get('monto_asignado', 0)

        datos.append({
            'Presupuesto': presupuesto['nombre'],
            'Categoría': presupuesto.get('categoria', 'N/A'),
            'Asignado': monto_asignado,
            'Gastado': total_gastado,
            'Disponible': monto_asignado - total_gastado,
            '% Utilizado': (total_gastado / monto_asignado * 100) if monto_asignado > 0 else 0,
            'Gastos': len(gastos_presupuesto)
        })

    df_reporte = pd.DataFrame(datos)
    df_reporte = df_reporte.round(2)

    st.dataframe(df_reporte, use_container_width=True)

    # Gráfico
    fig = go.Figure(data=[
        go.Bar(name='Asignado', x=df_reporte['Presupuesto'], y=df_reporte['Asignado']),
        go.Bar(name='Gastado', x=df_reporte['Presupuesto'], y=df_reporte['Gastado'])
    ])

    fig.update_layout(
        barmode='group',
        title='Utilización de Presupuesto',
        xaxis_title='Presupuesto',
        yaxis_title='Monto ($)'
    )

    st.plotly_chart(fig, use_container_width=True)


def render_exportar_datos(data_manager: DataManager):
    """Renderiza opciones para exportar datos"""

    st.subheader("Exportar Datos")

    st.write("Exporta todos los datos del sistema a un archivo Excel para análisis externo.")

    if st.button("📥 Exportar a Excel", use_container_width=True):
        try:
            filename = f"reporte_completo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = data_manager.export_to_excel(filename)
            st.success(f"Datos exportados exitosamente a: {filepath}")

            # Opción para descargar
            with open(filepath, 'rb') as f:
                st.download_button(
                    label="⬇️ Descargar Archivo Excel",
                    data=f,
                    file_name=filename,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
        except Exception as e:
            st.error(f"Error al exportar datos: {str(e)}")

    st.write("---")
    st.write("**El archivo incluirá las siguientes hojas:**")
    st.write("- Proyectos")
    st.write("- Tareas")
    st.write("- Empleados")
    st.write("- Departamentos")
    st.write("- Presupuestos")
    st.write("- Gastos")
    st.write("- Eventos")
