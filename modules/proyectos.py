"""
Módulo de Gestión de Proyectos y Tareas
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date
from modules.data_manager import DataManager

def render_proyectos(data_manager: DataManager):
    """Renderiza la interfaz de gestión de proyectos"""

    st.header("Gestión de Proyectos y Tareas")

    # Tabs para diferentes vistas
    tab1, tab2, tab3 = st.tabs(["📋 Proyectos", "✅ Tareas", "📊 Tablero Kanban"])

    with tab1:
        render_proyectos_tab(data_manager)

    with tab2:
        render_tareas_tab(data_manager)

    with tab3:
        render_kanban_board(data_manager)


def render_proyectos_tab(data_manager: DataManager):
    """Renderiza la pestaña de proyectos"""

    st.subheader("Proyectos")

    # Botón para agregar nuevo proyecto
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nuevo Proyecto", use_container_width=True):
            st.session_state.show_new_proyecto_form = True

    # Formulario para nuevo proyecto
    if st.session_state.get('show_new_proyecto_form', False):
        with st.form("new_proyecto_form"):
            st.subheader("Nuevo Proyecto")
            nombre = st.text_input("Nombre del Proyecto*")
            descripcion = st.text_area("Descripción")
            fecha_inicio = st.date_input("Fecha de Inicio")
            fecha_fin = st.date_input("Fecha de Fin Estimada")
            estado = st.selectbox("Estado", ["Planificación", "En Progreso", "En Pausa", "Completado", "Cancelado"])
            prioridad = st.selectbox("Prioridad", ["Baja", "Media", "Alta", "Crítica"])
            presupuesto = st.number_input("Presupuesto", min_value=0.0, step=1000.0)

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Guardar Proyecto", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and nombre:
                proyecto = {
                    'nombre': nombre,
                    'descripcion': descripcion,
                    'fecha_inicio': fecha_inicio.isoformat(),
                    'fecha_fin': fecha_fin.isoformat(),
                    'estado': estado,
                    'prioridad': prioridad,
                    'presupuesto': presupuesto
                }
                data_manager.add_proyecto(proyecto)
                st.success(f"Proyecto '{nombre}' creado exitosamente!")
                st.session_state.show_new_proyecto_form = False
                st.rerun()
            elif submit:
                st.error("El nombre del proyecto es obligatorio")

            if cancel:
                st.session_state.show_new_proyecto_form = False
                st.rerun()

    # Mostrar proyectos existentes
    proyectos = data_manager.get_proyectos()

    if proyectos:
        # Filtros
        col1, col2, col3 = st.columns(3)
        with col1:
            filtro_estado = st.multiselect(
                "Filtrar por Estado",
                ["Planificación", "En Progreso", "En Pausa", "Completado", "Cancelado"],
                default=None
            )
        with col2:
            filtro_prioridad = st.multiselect(
                "Filtrar por Prioridad",
                ["Baja", "Media", "Alta", "Crítica"],
                default=None
            )

        # Aplicar filtros
        proyectos_filtrados = proyectos
        if filtro_estado:
            proyectos_filtrados = [p for p in proyectos_filtrados if p['estado'] in filtro_estado]
        if filtro_prioridad:
            proyectos_filtrados = [p for p in proyectos_filtrados if p['prioridad'] in filtro_prioridad]

        # Mostrar proyectos en tarjetas
        for proyecto in proyectos_filtrados:
            with st.expander(f"📁 {proyecto['nombre']} - {proyecto['estado']}", expanded=False):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.write(f"**Descripción:** {proyecto.get('descripcion', 'Sin descripción')}")
                    st.write(f"**Estado:** {proyecto['estado']}")
                    st.write(f"**Prioridad:** {proyecto['prioridad']}")
                    st.write(f"**Fecha Inicio:** {proyecto.get('fecha_inicio', 'N/A')}")
                    st.write(f"**Fecha Fin:** {proyecto.get('fecha_fin', 'N/A')}")
                    st.write(f"**Presupuesto:** ${proyecto.get('presupuesto', 0):,.2f}")

                with col2:
                    if st.button("🗑️ Eliminar", key=f"del_proyecto_{proyecto['id']}"):
                        data_manager.delete_proyecto(proyecto['id'])
                        st.success("Proyecto eliminado")
                        st.rerun()

                # Mostrar tareas del proyecto
                tareas = data_manager.get_tareas(proyecto['id'])
                if tareas:
                    st.write(f"**Tareas ({len(tareas)}):**")
                    for tarea in tareas:
                        st.write(f"- {tarea['nombre']} ({tarea['estado']})")
    else:
        st.info("No hay proyectos registrados. Crea tu primer proyecto!")


def render_tareas_tab(data_manager: DataManager):
    """Renderiza la pestaña de tareas"""

    st.subheader("Tareas")

    proyectos = data_manager.get_proyectos()

    if not proyectos:
        st.warning("Primero debes crear un proyecto antes de agregar tareas.")
        return

    # Botón para agregar nueva tarea
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nueva Tarea", use_container_width=True):
            st.session_state.show_new_tarea_form = True

    # Formulario para nueva tarea
    if st.session_state.get('show_new_tarea_form', False):
        with st.form("new_tarea_form"):
            st.subheader("Nueva Tarea")

            proyecto_id = st.selectbox(
                "Proyecto*",
                options=[p['id'] for p in proyectos],
                format_func=lambda x: next(p['nombre'] for p in proyectos if p['id'] == x)
            )
            nombre = st.text_input("Nombre de la Tarea*")
            descripcion = st.text_area("Descripción")
            asignado_a = st.text_input("Asignado a")
            fecha_vencimiento = st.date_input("Fecha de Vencimiento")
            estado = st.selectbox("Estado", ["Por Hacer", "En Progreso", "En Revisión", "Completada"])
            prioridad = st.selectbox("Prioridad", ["Baja", "Media", "Alta", "Crítica"])

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Guardar Tarea", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and nombre:
                tarea = {
                    'proyecto_id': proyecto_id,
                    'nombre': nombre,
                    'descripcion': descripcion,
                    'asignado_a': asignado_a,
                    'fecha_vencimiento': fecha_vencimiento.isoformat(),
                    'estado': estado,
                    'prioridad': prioridad
                }
                data_manager.add_tarea(tarea)
                st.success(f"Tarea '{nombre}' creada exitosamente!")
                st.session_state.show_new_tarea_form = False
                st.rerun()
            elif submit:
                st.error("El nombre de la tarea es obligatorio")

            if cancel:
                st.session_state.show_new_tarea_form = False
                st.rerun()

    # Mostrar tareas
    tareas = data_manager.get_tareas()

    if tareas:
        # Filtro por proyecto
        proyecto_filtro = st.selectbox(
            "Filtrar por Proyecto",
            options=[0] + [p['id'] for p in proyectos],
            format_func=lambda x: "Todos los proyectos" if x == 0 else next(p['nombre'] for p in proyectos if p['id'] == x)
        )

        tareas_filtradas = tareas if proyecto_filtro == 0 else [t for t in tareas if t['proyecto_id'] == proyecto_filtro]

        # Mostrar tareas en tabla
        if tareas_filtradas:
            df = pd.DataFrame(tareas_filtradas)
            # Agregar nombre del proyecto
            df['proyecto'] = df['proyecto_id'].apply(
                lambda x: next((p['nombre'] for p in proyectos if p['id'] == x), 'N/A')
            )

            # Seleccionar columnas para mostrar
            columnas_mostrar = ['nombre', 'proyecto', 'estado', 'prioridad', 'asignado_a', 'fecha_vencimiento']
            df_mostrar = df[[col for col in columnas_mostrar if col in df.columns]]

            st.dataframe(df_mostrar, use_container_width=True)

            # Opciones para gestionar tareas
            st.write("---")
            tarea_seleccionada = st.selectbox(
                "Seleccionar tarea para gestionar",
                options=[t['id'] for t in tareas_filtradas],
                format_func=lambda x: next(t['nombre'] for t in tareas_filtradas if t['id'] == x)
            )

            tarea = next((t for t in tareas_filtradas if t['id'] == tarea_seleccionada), None)

            if tarea:
                col1, col2, col3 = st.columns(3)
                with col1:
                    nuevo_estado = st.selectbox(
                        "Cambiar Estado",
                        ["Por Hacer", "En Progreso", "En Revisión", "Completada"],
                        index=["Por Hacer", "En Progreso", "En Revisión", "Completada"].index(tarea['estado'])
                    )
                    if st.button("Actualizar Estado"):
                        data_manager.update_tarea(tarea['id'], {'estado': nuevo_estado})
                        st.success("Estado actualizado")
                        st.rerun()

                with col2:
                    if st.button("🗑️ Eliminar Tarea", use_container_width=True):
                        data_manager.delete_tarea(tarea['id'])
                        st.success("Tarea eliminada")
                        st.rerun()
        else:
            st.info("No hay tareas para este filtro.")
    else:
        st.info("No hay tareas registradas. Crea tu primera tarea!")


def render_kanban_board(data_manager: DataManager):
    """Renderiza un tablero Kanban simple"""

    st.subheader("Tablero Kanban")

    tareas = data_manager.get_tareas()
    proyectos = data_manager.get_proyectos()

    if not tareas:
        st.info("No hay tareas para mostrar en el tablero.")
        return

    # Filtro por proyecto
    proyecto_filtro = st.selectbox(
        "Seleccionar Proyecto",
        options=[0] + [p['id'] for p in proyectos],
        format_func=lambda x: "Todos los proyectos" if x == 0 else next((p['nombre'] for p in proyectos if p['id'] == x), 'N/A'),
        key="kanban_proyecto_filtro"
    )

    tareas_filtradas = tareas if proyecto_filtro == 0 else [t for t in tareas if t['proyecto_id'] == proyecto_filtro]

    # Columnas del Kanban
    columnas = ["Por Hacer", "En Progreso", "En Revisión", "Completada"]
    cols = st.columns(4)

    for idx, columna in enumerate(columnas):
        with cols[idx]:
            st.markdown(f"### {columna}")
            tareas_columna = [t for t in tareas_filtradas if t['estado'] == columna]

            for tarea in tareas_columna:
                # Color según prioridad
                color = {
                    "Baja": "🟢",
                    "Media": "🟡",
                    "Alta": "🟠",
                    "Crítica": "🔴"
                }.get(tarea.get('prioridad', 'Media'), "⚪")

                proyecto_nombre = next((p['nombre'] for p in proyectos if p['id'] == tarea['proyecto_id']), 'N/A')

                with st.container():
                    st.markdown(f"""
                    <div style='padding: 10px; margin: 5px 0; border-radius: 5px; background-color: #f0f2f6;'>
                        <b>{color} {tarea['nombre']}</b><br>
                        <small>Proyecto: {proyecto_nombre}</small><br>
                        <small>Asignado: {tarea.get('asignado_a', 'Sin asignar')}</small>
                    </div>
                    """, unsafe_allow_html=True)
