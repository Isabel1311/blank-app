"""
Módulo de Gestión de Recursos Humanos
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date
from modules.data_manager import DataManager
import plotly.express as px

def render_recursos_humanos(data_manager: DataManager):
    """Renderiza la interfaz de gestión de recursos humanos"""

    st.header("Gestión de Recursos Humanos")

    # Tabs
    tab1, tab2, tab3 = st.tabs(["👥 Empleados", "🏢 Departamentos", "📊 Análisis"])

    with tab1:
        render_empleados_tab(data_manager)

    with tab2:
        render_departamentos_tab(data_manager)

    with tab3:
        render_analisis_tab(data_manager)


def render_empleados_tab(data_manager: DataManager):
    """Renderiza la pestaña de empleados"""

    st.subheader("Empleados")

    # Botón para agregar nuevo empleado
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nuevo Empleado", use_container_width=True):
            st.session_state.show_new_empleado_form = True

    # Formulario para nuevo empleado
    if st.session_state.get('show_new_empleado_form', False):
        with st.form("new_empleado_form"):
            st.subheader("Nuevo Empleado")

            col1, col2 = st.columns(2)
            with col1:
                nombre = st.text_input("Nombre Completo*")
                email = st.text_input("Email")
                telefono = st.text_input("Teléfono")
                cargo = st.text_input("Cargo")

            with col2:
                departamentos = data_manager.get_departamentos()
                if departamentos:
                    departamento_id = st.selectbox(
                        "Departamento",
                        options=[0] + [d['id'] for d in departamentos],
                        format_func=lambda x: "Sin departamento" if x == 0 else next((d['nombre'] for d in departamentos if d['id'] == x), 'N/A')
                    )
                else:
                    st.warning("No hay departamentos. Crea uno primero.")
                    departamento_id = 0

                fecha_contratacion = st.date_input("Fecha de Contratación", value=date.today())
                salario = st.number_input("Salario", min_value=0.0, step=1000.0)
                estado = st.selectbox("Estado", ["Activo", "Inactivo", "Vacaciones", "Licencia"])

            direccion = st.text_area("Dirección")
            notas = st.text_area("Notas")

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Guardar Empleado", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and nombre:
                empleado = {
                    'nombre': nombre,
                    'email': email,
                    'telefono': telefono,
                    'cargo': cargo,
                    'departamento_id': departamento_id if departamento_id != 0 else None,
                    'fecha_contratacion': fecha_contratacion.isoformat(),
                    'salario': salario,
                    'estado': estado,
                    'direccion': direccion,
                    'notas': notas
                }
                data_manager.add_empleado(empleado)
                st.success(f"Empleado '{nombre}' agregado exitosamente!")
                st.session_state.show_new_empleado_form = False
                st.rerun()
            elif submit:
                st.error("El nombre del empleado es obligatorio")

            if cancel:
                st.session_state.show_new_empleado_form = False
                st.rerun()

    # Mostrar empleados
    empleados = data_manager.get_empleados()
    departamentos = data_manager.get_departamentos()

    if empleados:
        # Filtros
        col1, col2 = st.columns(2)
        with col1:
            filtro_estado = st.multiselect(
                "Filtrar por Estado",
                ["Activo", "Inactivo", "Vacaciones", "Licencia"],
                default=None
            )
        with col2:
            if departamentos:
                filtro_departamento = st.multiselect(
                    "Filtrar por Departamento",
                    [d['id'] for d in departamentos],
                    format_func=lambda x: next((d['nombre'] for d in departamentos if d['id'] == x), 'N/A'),
                    default=None
                )
            else:
                filtro_departamento = []

        # Aplicar filtros
        empleados_filtrados = empleados
        if filtro_estado:
            empleados_filtrados = [e for e in empleados_filtrados if e.get('estado') in filtro_estado]
        if filtro_departamento:
            empleados_filtrados = [e for e in empleados_filtrados if e.get('departamento_id') in filtro_departamento]

        # Crear DataFrame para mostrar
        df = pd.DataFrame(empleados_filtrados)
        if not df.empty:
            # Agregar nombre del departamento
            if departamentos:
                df['departamento'] = df['departamento_id'].apply(
                    lambda x: next((d['nombre'] for d in departamentos if d['id'] == x), 'Sin departamento') if x else 'Sin departamento'
                )

            # Seleccionar columnas
            columnas_mostrar = ['nombre', 'cargo', 'departamento', 'email', 'telefono', 'estado', 'salario']
            df_mostrar = df[[col for col in columnas_mostrar if col in df.columns]]

            st.dataframe(df_mostrar, use_container_width=True)

            # Detalles del empleado seleccionado
            st.write("---")
            empleado_seleccionado = st.selectbox(
                "Ver detalles del empleado",
                options=[e['id'] for e in empleados_filtrados],
                format_func=lambda x: next((e['nombre'] for e in empleados_filtrados if e['id'] == x), 'N/A')
            )

            empleado = next((e for e in empleados_filtrados if e['id'] == empleado_seleccionado), None)

            if empleado:
                col1, col2 = st.columns([2, 1])

                with col1:
                    st.write(f"**Nombre:** {empleado['nombre']}")
                    st.write(f"**Cargo:** {empleado.get('cargo', 'N/A')}")
                    st.write(f"**Email:** {empleado.get('email', 'N/A')}")
                    st.write(f"**Teléfono:** {empleado.get('telefono', 'N/A')}")
                    depto_nombre = next((d['nombre'] for d in departamentos if d['id'] == empleado.get('departamento_id')), 'Sin departamento') if empleado.get('departamento_id') else 'Sin departamento'
                    st.write(f"**Departamento:** {depto_nombre}")
                    st.write(f"**Fecha de Contratación:** {empleado.get('fecha_contratacion', 'N/A')}")
                    st.write(f"**Salario:** ${empleado.get('salario', 0):,.2f}")
                    st.write(f"**Estado:** {empleado.get('estado', 'N/A')}")
                    st.write(f"**Dirección:** {empleado.get('direccion', 'N/A')}")
                    st.write(f"**Notas:** {empleado.get('notas', 'N/A')}")

                with col2:
                    if st.button("🗑️ Eliminar Empleado", use_container_width=True):
                        data_manager.delete_empleado(empleado['id'])
                        st.success("Empleado eliminado")
                        st.rerun()
        else:
            st.info("No hay empleados que coincidan con los filtros.")
    else:
        st.info("No hay empleados registrados. Agrega tu primer empleado!")


def render_departamentos_tab(data_manager: DataManager):
    """Renderiza la pestaña de departamentos"""

    st.subheader("Departamentos")

    # Botón para agregar nuevo departamento
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("➕ Nuevo Departamento", use_container_width=True):
            st.session_state.show_new_departamento_form = True

    # Formulario para nuevo departamento
    if st.session_state.get('show_new_departamento_form', False):
        with st.form("new_departamento_form"):
            st.subheader("Nuevo Departamento")

            nombre = st.text_input("Nombre del Departamento*")
            descripcion = st.text_area("Descripción")
            responsable = st.text_input("Responsable")
            presupuesto = st.number_input("Presupuesto Anual", min_value=0.0, step=10000.0)

            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("Guardar Departamento", use_container_width=True)
            with col2:
                cancel = st.form_submit_button("Cancelar", use_container_width=True)

            if submit and nombre:
                departamento = {
                    'nombre': nombre,
                    'descripcion': descripcion,
                    'responsable': responsable,
                    'presupuesto': presupuesto
                }
                data_manager.add_departamento(departamento)
                st.success(f"Departamento '{nombre}' creado exitosamente!")
                st.session_state.show_new_departamento_form = False
                st.rerun()
            elif submit:
                st.error("El nombre del departamento es obligatorio")

            if cancel:
                st.session_state.show_new_departamento_form = False
                st.rerun()

    # Mostrar departamentos
    departamentos = data_manager.get_departamentos()
    empleados = data_manager.get_empleados()

    if departamentos:
        for depto in departamentos:
            with st.expander(f"🏢 {depto['nombre']}", expanded=False):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.write(f"**Descripción:** {depto.get('descripcion', 'Sin descripción')}")
                    st.write(f"**Responsable:** {depto.get('responsable', 'Sin asignar')}")
                    st.write(f"**Presupuesto Anual:** ${depto.get('presupuesto', 0):,.2f}")

                    # Contar empleados
                    num_empleados = len([e for e in empleados if e.get('departamento_id') == depto['id']])
                    st.write(f"**Número de Empleados:** {num_empleados}")

                    # Listar empleados
                    if num_empleados > 0:
                        st.write("**Empleados:**")
                        empleados_depto = [e for e in empleados if e.get('departamento_id') == depto['id']]
                        for emp in empleados_depto:
                            st.write(f"- {emp['nombre']} ({emp.get('cargo', 'Sin cargo')})")

                with col2:
                    if st.button("🗑️ Eliminar", key=f"del_depto_{depto['id']}"):
                        # Verificar si hay empleados
                        if num_empleados > 0:
                            st.error("No puedes eliminar un departamento con empleados asignados")
                        else:
                            data_manager.delete_departamento(depto['id'])
                            st.success("Departamento eliminado")
                            st.rerun()
    else:
        st.info("No hay departamentos registrados. Crea tu primer departamento!")


def render_analisis_tab(data_manager: DataManager):
    """Renderiza análisis y estadísticas de RRHH"""

    st.subheader("Análisis de Recursos Humanos")

    empleados = data_manager.get_empleados()
    departamentos = data_manager.get_departamentos()

    if not empleados:
        st.info("No hay datos suficientes para mostrar análisis.")
        return

    # KPIs
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Empleados", len(empleados))

    with col2:
        empleados_activos = len([e for e in empleados if e.get('estado') == 'Activo'])
        st.metric("Empleados Activos", empleados_activos)

    with col3:
        total_salarios = sum([e.get('salario', 0) for e in empleados])
        st.metric("Nómina Total", f"${total_salarios:,.0f}")

    with col4:
        st.metric("Departamentos", len(departamentos))

    st.write("---")

    # Gráficos
    col1, col2 = st.columns(2)

    with col1:
        # Empleados por departamento
        if departamentos:
            df_empleados = pd.DataFrame(empleados)
            df_empleados['departamento'] = df_empleados['departamento_id'].apply(
                lambda x: next((d['nombre'] for d in departamentos if d['id'] == x), 'Sin departamento') if x else 'Sin departamento'
            )

            empleados_por_depto = df_empleados['departamento'].value_counts().reset_index()
            empleados_por_depto.columns = ['Departamento', 'Cantidad']

            fig = px.bar(
                empleados_por_depto,
                x='Departamento',
                y='Cantidad',
                title='Empleados por Departamento',
                color='Cantidad',
                color_continuous_scale='Blues'
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Empleados por estado
        df_empleados = pd.DataFrame(empleados)
        if 'estado' in df_empleados.columns:
            empleados_por_estado = df_empleados['estado'].value_counts().reset_index()
            empleados_por_estado.columns = ['Estado', 'Cantidad']

            fig = px.pie(
                empleados_por_estado,
                values='Cantidad',
                names='Estado',
                title='Distribución por Estado'
            )
            st.plotly_chart(fig, use_container_width=True)

    # Tabla de salarios por departamento
    if departamentos:
        st.write("---")
        st.subheader("Análisis Salarial por Departamento")

        df_salarios = pd.DataFrame(empleados)
        if not df_salarios.empty and 'salario' in df_salarios.columns:
            df_salarios['departamento'] = df_salarios['departamento_id'].apply(
                lambda x: next((d['nombre'] for d in departamentos if d['id'] == x), 'Sin departamento') if x else 'Sin departamento'
            )

            resumen_salarios = df_salarios.groupby('departamento').agg({
                'salario': ['count', 'sum', 'mean', 'min', 'max']
            }).round(2)

            resumen_salarios.columns = ['Empleados', 'Total', 'Promedio', 'Mínimo', 'Máximo']
            st.dataframe(resumen_salarios, use_container_width=True)
