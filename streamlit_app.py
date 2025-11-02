"""
Sistema de Planificación de Operaciones Administrativas
Aplicación completa para gestionar todos los aspectos operativos de una empresa
"""

import streamlit as st
from modules.data_manager import DataManager
from modules.proyectos import render_proyectos
from modules.recursos_humanos import render_recursos_humanos
from modules.presupuestos import render_presupuestos
from modules.calendario import render_calendario
from modules.reportes import render_reportes

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Gestión Administrativa",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicializar el gestor de datos
@st.cache_resource
def get_data_manager():
    return DataManager()

data_manager = get_data_manager()

# Título principal
st.title("📊 Sistema de Planificación de Operaciones Administrativas")

# Sidebar para navegación
with st.sidebar:
    st.header("Navegación")

    # Logo o información de la empresa
    st.markdown("---")
    st.write("### Módulos del Sistema")

    opcion = st.radio(
        "Selecciona un módulo:",
        [
            "🏠 Inicio",
            "📋 Proyectos y Tareas",
            "👥 Recursos Humanos",
            "💰 Gestión Presupuestaria",
            "📅 Calendario y Cronogramas",
            "📊 Reportes y Análisis"
        ]
    )

    st.markdown("---")
    st.write("### Acerca del Sistema")
    st.write("Versión 1.0")
    st.write("Sistema integral de gestión administrativa para optimizar las operaciones de tu empresa.")

# Renderizar contenido según la opción seleccionada
if opcion == "🏠 Inicio":
    st.header("Bienvenido al Sistema de Gestión Administrativa")

    st.write("""
    Este sistema te permite planificar y gestionar todas las operaciones administrativas de tu empresa
    de manera integrada y eficiente.
    """)

    # Resumen rápido
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        proyectos = data_manager.get_proyectos()
        st.metric("Proyectos Totales", len(proyectos))
        proyectos_activos = len([p for p in proyectos if p.get('estado') == 'En Progreso'])
        st.write(f"✅ {proyectos_activos} en progreso")

    with col2:
        tareas = data_manager.get_tareas()
        st.metric("Tareas Totales", len(tareas))
        tareas_pendientes = len([t for t in tareas if t.get('estado') in ['Por Hacer', 'En Progreso']])
        st.write(f"⏳ {tareas_pendientes} pendientes")

    with col3:
        empleados = data_manager.get_empleados()
        st.metric("Empleados", len(empleados))
        empleados_activos = len([e for e in empleados if e.get('estado') == 'Activo'])
        st.write(f"👤 {empleados_activos} activos")

    with col4:
        presupuestos = data_manager.get_presupuestos()
        gastos = data_manager.get_gastos()
        total_presupuesto = sum([p.get('monto_asignado', 0) for p in presupuestos])
        total_gastado = sum([g.get('monto', 0) for g in gastos])
        st.metric("Presupuesto Total", f"${total_presupuesto:,.0f}")
        st.write(f"💸 ${total_gastado:,.0f} gastado")

    st.markdown("---")

    # Módulos disponibles
    st.write("## Módulos Disponibles")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("### 📋 Proyectos y Tareas")
        st.write("""
        - Gestión de proyectos
        - Seguimiento de tareas
        - Tablero Kanban
        - Asignación de recursos
        """)

        st.write("### 💰 Gestión Presupuestaria")
        st.write("""
        - Presupuestos por área
        - Control de gastos
        - Análisis financiero
        - Alertas de sobregasto
        """)

    with col2:
        st.write("### 👥 Recursos Humanos")
        st.write("""
        - Base de datos de empleados
        - Gestión de departamentos
        - Nómina y salarios
        - Análisis de RRHH
        """)

        st.write("### 📊 Reportes y Análisis")
        st.write("""
        - Dashboard ejecutivo
        - KPIs clave
        - Reportes personalizados
        - Exportación a Excel
        """)

    with col3:
        st.write("### 📅 Calendario y Cronogramas")
        st.write("""
        - Calendario de eventos
        - Cronograma de proyectos
        - Diagrama de Gantt
        - Recordatorios
        """)

    st.markdown("---")

    st.write("## Primeros Pasos")
    st.write("""
    1. **Configura tu organización**: Comienza creando departamentos en el módulo de Recursos Humanos
    2. **Agrega empleados**: Registra a tu equipo de trabajo
    3. **Crea proyectos**: Define los proyectos que tu empresa ejecutará
    4. **Establece presupuestos**: Asigna recursos financieros a cada área
    5. **Planifica actividades**: Utiliza el calendario para organizar eventos y deadlines
    6. **Monitorea el progreso**: Revisa los reportes y KPIs regularmente
    """)

    st.info("💡 Tip: Usa el menú lateral para navegar entre los diferentes módulos del sistema.")

elif opcion == "📋 Proyectos y Tareas":
    render_proyectos(data_manager)

elif opcion == "👥 Recursos Humanos":
    render_recursos_humanos(data_manager)

elif opcion == "💰 Gestión Presupuestaria":
    render_presupuestos(data_manager)

elif opcion == "📅 Calendario y Cronogramas":
    render_calendario(data_manager)

elif opcion == "📊 Reportes y Análisis":
    render_reportes(data_manager)

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
        <p>Sistema de Gestión Administrativa | Desarrollado con Streamlit</p>
    </div>
    """,
    unsafe_allow_html=True
)
