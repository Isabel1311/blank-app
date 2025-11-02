# 📊 Sistema de Planificación de Operaciones Administrativas

Sistema integral de gestión administrativa desarrollado con Streamlit que permite planificar, organizar y monitorear todas las operaciones de una empresa de manera eficiente.

## 🎯 Características Principales

Este sistema incluye módulos completos para:

### 📋 Gestión de Proyectos y Tareas
- Creación y seguimiento de proyectos
- Gestión de tareas con estados y prioridades
- Tablero Kanban interactivo
- Asignación de responsables
- Seguimiento de deadlines

### 👥 Recursos Humanos
- Base de datos completa de empleados
- Gestión de departamentos
- Control de nómina y salarios
- Análisis de distribución de personal
- Estadísticas de RRHH

### 💰 Gestión Presupuestaria
- Creación de presupuestos por categoría
- Registro y control de gastos
- Análisis de ejecución presupuestaria
- Alertas de sobregasto
- Gráficos de tendencias financieras

### 📅 Calendario y Cronogramas
- Calendario de eventos corporativos
- Cronograma de proyectos (Diagrama de Gantt)
- Gestión de hitos y deadlines
- Vista integrada de actividades

### 📊 Reportes y Análisis
- Dashboard ejecutivo con KPIs
- Indicadores clave de rendimiento
- Reportes personalizados por módulo
- Exportación a Excel
- Gráficos interactivos

## 🚀 Instalación

### Requisitos Previos
- Python 3.8 o superior
- pip (gestor de paquetes de Python)

### Pasos de Instalación

1. Clona el repositorio o descarga los archivos

2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Ejecuta la aplicación:
   ```bash
   streamlit run streamlit_app.py
   ```

4. Abre tu navegador en `http://localhost:8501`

## 📁 Estructura del Proyecto

```
.
├── streamlit_app.py          # Aplicación principal
├── requirements.txt          # Dependencias del proyecto
├── modules/                  # Módulos del sistema
│   ├── data_manager.py      # Gestión de datos y persistencia
│   ├── proyectos.py         # Módulo de proyectos y tareas
│   ├── recursos_humanos.py  # Módulo de RRHH
│   ├── presupuestos.py      # Módulo de gestión financiera
│   ├── calendario.py        # Módulo de calendario y cronogramas
│   └── reportes.py          # Módulo de reportes y análisis
├── data/                     # Archivos de datos (JSON)
│   ├── proyectos.json
│   ├── tareas.json
│   ├── empleados.json
│   ├── departamentos.json
│   ├── presupuestos.json
│   ├── gastos.json
│   └── eventos.json
└── README.md                 # Esta documentación
```

## 📖 Guía de Uso

### Inicio Rápido

1. **Configuración Inicial**
   - Accede al módulo de Recursos Humanos
   - Crea los departamentos de tu empresa
   - Agrega los empleados a cada departamento

2. **Gestión de Proyectos**
   - Ve al módulo de Proyectos y Tareas
   - Crea tus primeros proyectos
   - Agrega tareas y asígnalas a empleados
   - Utiliza el tablero Kanban para seguimiento visual

3. **Control Presupuestario**
   - Accede a Gestión Presupuestaria
   - Define presupuestos por categoría o proyecto
   - Registra gastos a medida que ocurren
   - Monitorea la ejecución en tiempo real

4. **Planificación de Actividades**
   - Usa el módulo de Calendario
   - Crea eventos importantes
   - Visualiza cronogramas de proyectos
   - Consulta el diagrama de Gantt

5. **Análisis y Reportes**
   - Revisa el Dashboard General
   - Consulta KPIs y métricas clave
   - Genera reportes personalizados
   - Exporta datos a Excel para análisis externo

### Funcionalidades Detalladas

#### Gestión de Proyectos
- Estados: Planificación, En Progreso, En Pausa, Completado, Cancelado
- Prioridades: Baja, Media, Alta, Crítica
- Filtros por estado y prioridad
- Vista detallada de cada proyecto

#### Gestión de Tareas
- Estados: Por Hacer, En Progreso, En Revisión, Completada
- Asignación a proyectos y empleados
- Fechas de vencimiento
- Vista de tablero Kanban

#### Recursos Humanos
- Información completa de empleados
- Estados: Activo, Inactivo, Vacaciones, Licencia
- Gestión de salarios y nómina
- Análisis de distribución por departamento

#### Presupuestos
- Categorías predefinidas
- Asignación a proyectos o departamentos
- Períodos: Mensual, Trimestral, Semestral, Anual
- Indicadores de ejecución con alertas

#### Calendario
- Tipos de eventos: Reunión, Capacitación, Hito, Deadline, etc.
- Filtros por tipo y fecha
- Asociación con proyectos
- Vista de lista y cronograma

## 💾 Gestión de Datos

- Los datos se almacenan en archivos JSON en la carpeta `data/`
- Persistencia automática al guardar cambios
- Exportación completa a Excel disponible
- Backup recomendado de la carpeta `data/`

## 🔧 Personalización

Puedes personalizar el sistema:

1. **Categorías y Estados**: Modifica las opciones en cada módulo
2. **Campos adicionales**: Agrega campos en `data_manager.py`
3. **Visualizaciones**: Personaliza gráficos en los módulos
4. **Estilos**: Ajusta colores y diseño en los archivos de módulos

## 📊 Reportes Disponibles

- Reporte de Proyectos por Estado
- Reporte de Tareas por Empleado
- Reporte de Gastos por Categoría
- Reporte de Recursos Humanos
- Reporte de Utilización de Presupuesto
- Dashboard General con KPIs
- Exportación completa a Excel

## 🛠️ Tecnologías Utilizadas

- **Streamlit**: Framework de aplicación web
- **Pandas**: Análisis y manipulación de datos
- **Plotly**: Gráficos interactivos
- **Python**: Lenguaje de programación
- **JSON**: Almacenamiento de datos

## 📝 Notas Importantes

- Los datos se guardan automáticamente en cada operación
- Se recomienda hacer backup periódico de la carpeta `data/`
- La aplicación funciona completamente en local
- No requiere conexión a internet después de la instalación

## 🤝 Contribuciones

Este proyecto es de código abierto. Sugerencias y mejoras son bienvenidas.

## 📄 Licencia

Ver archivo LICENSE para más detalles.

## 🆘 Soporte

Para reportar problemas o solicitar funcionalidades:
- Crea un issue en el repositorio
- Consulta la documentación en el código
- Revisa los comentarios en cada módulo

---

**Desarrollado con ❤️ usando Streamlit**
