"""
Módulo de Calendario y Cronogramas
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from modules.data_manager import DataManager
import plotly.figure_factory as ff
import plotly.express as px

def render_calendario(data_manager: DataManager):
    """Renderiza la interfaz de calendario y cronogramas"""

    st.header("Calendario y Cronogramas")

    # Tabs
    tab1, tab2, tab3 = st.tabs(["📅 Calendario", "⏱️ Cronograma de Proyectos", "📋 Vista de Eventos"])

    with tab1:
        render_calendario_tab(data_manager)

    with tab2:
        render_cronograma_tab(data_manager)

    with tab3:
        render_eventos_tab(data_manager)


def render_calendario_tab(data_manager: DataManager):
    """Renderiza la pestaña de calendario"""

    st.subheader("Calendario de Eventos")

    # Botón para agregar nuevo evento
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nuevo Evento", use_container_width=True):
            st.session_state.show_new_evento_form = True

    # Formulario para nuevo evento
    if st.session_state.get('show_new_evento_form', False):
        with st.form("new_evento_form"):
            st.subheader("Nuevo Evento")

            titulo = st.text_input("Título del Evento*")
            descripcion = st.text_area("Descripción")

            col1, col2 = st.columns(2)
            with col1:
                fecha_inicio = st.date_input("Fecha de Inicio", value=date.today())
                hora_inicio = st.time_input("Hora de Inicio")

            with col2:
                fecha_fin = st.date_input("Fecha de Fin", value=date.today())
                hora_fin = st.time_input("Hora de Fin")

            tipo = st.selectbox(
                "Tipo de Evento",
                ["Reunión", "Capacitación", "Hito de Proyecto", "Deadline", "Evento Corporativo", "Otro"]
            )

            # Asignar a proyecto
            proyectos = data_manager.get_proyectos()
            if proyectos:
                asignar_proyecto = st.checkbox("Asignar a un proyecto")
                proyecto_id = None
                if asignar_proyecto:
                    proyecto_id = st.selectbox(
                        "Proyecto",
                        options=[p['id'] for p in proyectos],
                        format_func=lambda x: next(p['nombre'] for p in proyectos if p['id'] == x)
                    )
            else:
                proyecto_id = None

            ubicacion = st.text_input("Ubicación")
            participantes = st.text_area("Participantes (separados por coma)")

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Guardar Evento", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and titulo:
                evento = {
                    'titulo': titulo,
                    'descripcion': descripcion,
                    'fecha_inicio': fecha_inicio.isoformat(),
                    'hora_inicio': hora_inicio.strftime("%H:%M"),
                    'fecha_fin': fecha_fin.isoformat(),
                    'hora_fin': hora_fin.strftime("%H:%M"),
                    'tipo': tipo,
                    'proyecto_id': proyecto_id,
                    'ubicacion': ubicacion,
                    'participantes': participantes
                }
                data_manager.add_evento(evento)
                st.success(f"Evento '{titulo}' creado exitosamente!")
                st.session_state.show_new_evento_form = False
                st.rerun()
            elif submit:
                st.error("El título del evento es obligatorio")

            if cancel:
                st.session_state.show_new_evento_form = False
                st.rerun()

    # Mostrar eventos próximos
    eventos = data_manager.get_eventos()

    if eventos:
        # Ordenar eventos por fecha
        eventos_ordenados = sorted(eventos, key=lambda x: x.get('fecha_inicio', ''))

        # Filtro por tipo
        tipos_unicos = list(set([e['tipo'] for e in eventos]))
        filtro_tipo = st.multiselect(
            "Filtrar por Tipo",
            tipos_unicos,
            default=None
        )

        eventos_filtrados = eventos_ordenados
        if filtro_tipo:
            eventos_filtrados = [e for e in eventos_filtrados if e['tipo'] in filtro_tipo]

        # Filtro por fecha
        col1, col2 = st.columns(2)
        with col1:
            fecha_desde = st.date_input("Desde", value=date.today() - timedelta(days=30))
        with col2:
            fecha_hasta = st.date_input("Hasta", value=date.today() + timedelta(days=90))

        eventos_filtrados = [
            e for e in eventos_filtrados
            if fecha_desde.isoformat() <= e.get('fecha_inicio', '') <= fecha_hasta.isoformat()
        ]

        if eventos_filtrados:
            # Mostrar eventos en tarjetas
            st.write(f"**{len(eventos_filtrados)} eventos encontrados**")

            for evento in eventos_filtrados:
                # Determinar si el evento es pasado, presente o futuro
                fecha_evento = datetime.fromisoformat(evento['fecha_inicio']).date()
                if fecha_evento < date.today():
                    icono = "✅"
                elif fecha_evento == date.today():
                    icono = "🔵"
                else:
                    icono = "📅"

                with st.expander(f"{icono} {evento['titulo']} - {evento['fecha_inicio']}", expanded=False):
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.write(f"**Tipo:** {evento['tipo']}")
                        st.write(f"**Descripción:** {evento.get('descripcion', 'Sin descripción')}")
                        st.write(f"**Fecha:** {evento['fecha_inicio']} al {evento.get('fecha_fin', evento['fecha_inicio'])}")
                        st.write(f"**Hora:** {evento.get('hora_inicio', 'N/A')} - {evento.get('hora_fin', 'N/A')}")

                        if evento.get('ubicacion'):
                            st.write(f"**Ubicación:** {evento['ubicacion']}")

                        if evento.get('participantes'):
                            st.write(f"**Participantes:** {evento['participantes']}")

                        if evento.get('proyecto_id'):
                            proyectos = data_manager.get_proyectos()
                            proyecto = next((p for p in proyectos if p['id'] == evento['proyecto_id']), None)
                            if proyecto:
                                st.write(f"**Proyecto:** {proyecto['nombre']}")

                    with col2:
                        if st.button("🗑️ Eliminar", key=f"del_evento_{evento['id']}"):
                            data_manager.delete_evento(evento['id'])
                            st.success("Evento eliminado")
                            st.rerun()
        else:
            st.info("No hay eventos en el rango de fechas seleccionado.")
    else:
        st.info("No hay eventos registrados. Crea tu primer evento!")


def render_cronograma_tab(data_manager: DataManager):
    """Renderiza el cronograma de proyectos (Gantt)"""

    st.subheader("Cronograma de Proyectos")

    proyectos = data_manager.get_proyectos()

    if not proyectos:
        st.info("No hay proyectos para mostrar en el cronograma.")
        return

    # Filtro de proyectos
    proyectos_seleccionados = st.multiselect(
        "Seleccionar proyectos para visualizar",
        options=[p['id'] for p in proyectos],
        format_func=lambda x: next(p['nombre'] for p in proyectos if p['id'] == x),
        default=[p['id'] for p in proyectos[:5]]  # Mostrar primeros 5 por defecto
    )

    if proyectos_seleccionados:
        # Preparar datos para el diagrama de Gantt
        datos_gantt = []

        for proyecto_id in proyectos_seleccionados:
            proyecto = next((p for p in proyectos if p['id'] == proyecto_id), None)
            if proyecto and proyecto.get('fecha_inicio') and proyecto.get('fecha_fin'):
                datos_gantt.append({
                    'Task': proyecto['nombre'],
                    'Start': proyecto['fecha_inicio'],
                    'Finish': proyecto['fecha_fin'],
                    'Resource': proyecto.get('estado', 'N/A')
                })

                # Agregar tareas del proyecto
                tareas = data_manager.get_tareas(proyecto_id)
                for tarea in tareas:
                    if tarea.get('fecha_vencimiento'):
                        # Usar fecha de creación como inicio y vencimiento como fin
                        fecha_inicio = tarea.get('fecha_creacion', proyecto['fecha_inicio'])[:10]
                        datos_gantt.append({
                            'Task': f"  └─ {tarea['nombre']}",
                            'Start': fecha_inicio,
                            'Finish': tarea['fecha_vencimiento'],
                            'Resource': tarea.get('estado', 'N/A')
                        })

        if datos_gantt:
            # Crear diagrama de Gantt
            df_gantt = pd.DataFrame(datos_gantt)

            # Colores por estado
            colors = {
                'Planificación': 'rgb(220, 220, 220)',
                'En Progreso': 'rgb(46, 137, 205)',
                'En Pausa': 'rgb(255, 165, 0)',
                'Completado': 'rgb(114, 186, 94)',
                'Cancelado': 'rgb(255, 99, 71)',
                'Por Hacer': 'rgb(220, 220, 220)',
                'En Revisión': 'rgb(255, 215, 0)',
                'Completada': 'rgb(114, 186, 94)',
                'N/A': 'rgb(200, 200, 200)'
            }

            fig = ff.create_gantt(
                df_gantt,
                colors=colors,
                index_col='Resource',
                show_colorbar=True,
                group_tasks=True,
                title='Cronograma de Proyectos y Tareas'
            )

            fig.update_layout(
                xaxis_title="Fecha",
                height=max(400, len(datos_gantt) * 30),
                showlegend=True
            )

            st.plotly_chart(fig, use_container_width=True)

            # Leyenda de estados
            st.write("**Leyenda de Estados:**")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write("🔵 En Progreso")
                st.write("⚪ Planificación")
            with col2:
                st.write("✅ Completado")
                st.write("🟠 En Pausa")
            with col3:
                st.write("🔴 Cancelado")
                st.write("🟡 En Revisión")
        else:
            st.warning("Los proyectos seleccionados no tienen fechas definidas.")
    else:
        st.info("Selecciona al menos un proyecto para visualizar.")


def render_eventos_tab(data_manager: DataManager):
    """Renderiza vista de lista de eventos"""

    st.subheader("Vista de Eventos")

    eventos = data_manager.get_eventos()

    if not eventos:
        st.info("No hay eventos registrados.")
        return

    # Crear DataFrame
    df_eventos = pd.DataFrame(eventos)

    # Agregar nombre del proyecto si existe
    proyectos = data_manager.get_proyectos()
    if 'proyecto_id' in df_eventos.columns and proyectos:
        df_eventos['proyecto'] = df_eventos['proyecto_id'].apply(
            lambda x: next((p['nombre'] for p in proyectos if p['id'] == x), 'N/A') if x else 'N/A'
        )

    # Filtros
    col1, col2 = st.columns(2)

    with col1:
        # Filtro por tipo
        if 'tipo' in df_eventos.columns:
            tipos = df_eventos['tipo'].unique().tolist()
            filtro_tipo = st.multiselect("Filtrar por Tipo", tipos, default=tipos)
            df_eventos = df_eventos[df_eventos['tipo'].isin(filtro_tipo)]

    with col2:
        # Filtro temporal
        periodo = st.selectbox(
            "Período",
            ["Todos", "Próximos 7 días", "Próximos 30 días", "Mes actual", "Eventos pasados"]
        )

    # Aplicar filtro temporal
    if periodo != "Todos":
        hoy = date.today()

        if periodo == "Próximos 7 días":
            fecha_limite = (hoy + timedelta(days=7)).isoformat()
            df_eventos = df_eventos[
                (df_eventos['fecha_inicio'] >= hoy.isoformat()) &
                (df_eventos['fecha_inicio'] <= fecha_limite)
            ]
        elif periodo == "Próximos 30 días":
            fecha_limite = (hoy + timedelta(days=30)).isoformat()
            df_eventos = df_eventos[
                (df_eventos['fecha_inicio'] >= hoy.isoformat()) &
                (df_eventos['fecha_inicio'] <= fecha_limite)
            ]
        elif periodo == "Mes actual":
            primer_dia = date(hoy.year, hoy.month, 1).isoformat()
            if hoy.month == 12:
                ultimo_dia = date(hoy.year, 12, 31).isoformat()
            else:
                ultimo_dia = (date(hoy.year, hoy.month + 1, 1) - timedelta(days=1)).isoformat()
            df_eventos = df_eventos[
                (df_eventos['fecha_inicio'] >= primer_dia) &
                (df_eventos['fecha_inicio'] <= ultimo_dia)
            ]
        elif periodo == "Eventos pasados":
            df_eventos = df_eventos[df_eventos['fecha_inicio'] < hoy.isoformat()]

    # Mostrar tabla
    if not df_eventos.empty:
        # Seleccionar columnas para mostrar
        columnas_mostrar = ['fecha_inicio', 'titulo', 'tipo', 'hora_inicio', 'ubicacion', 'proyecto']
        df_mostrar = df_eventos[[col for col in columnas_mostrar if col in df_eventos.columns]]

        st.dataframe(df_mostrar, use_container_width=True)

        # Estadísticas
        st.write("---")
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total Eventos", len(df_eventos))

        with col2:
            if 'tipo' in df_eventos.columns:
                tipo_mas_comun = df_eventos['tipo'].mode()[0] if not df_eventos['tipo'].mode().empty else 'N/A'
                st.metric("Tipo más común", tipo_mas_comun)

        with col3:
            # Próximo evento
            eventos_futuros = df_eventos[df_eventos['fecha_inicio'] >= date.today().isoformat()]
            if not eventos_futuros.empty:
                proximo = eventos_futuros.iloc[0]['titulo'] if 'titulo' in eventos_futuros.columns else 'N/A'
                st.metric("Próximo Evento", proximo)

        # Gráfico de eventos por tipo
        if 'tipo' in df_eventos.columns:
            st.write("---")
            eventos_por_tipo = df_eventos['tipo'].value_counts().reset_index()
            eventos_por_tipo.columns = ['Tipo', 'Cantidad']

            fig = px.bar(
                eventos_por_tipo,
                x='Tipo',
                y='Cantidad',
                title='Eventos por Tipo',
                color='Cantidad',
                color_continuous_scale='Viridis'
            )
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay eventos que coincidan con los filtros.")
