"""
Módulo de Gestión de Datos
Este módulo maneja la persistencia y gestión de todos los datos del sistema
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any
import pandas as pd

class DataManager:
    """Clase para gestionar la persistencia de datos"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self._ensure_data_dir()
        self._initialize_files()

    def _ensure_data_dir(self):
        """Asegura que el directorio de datos existe"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _initialize_files(self):
        """Inicializa los archivos de datos si no existen"""
        files = {
            "proyectos.json": [],
            "tareas.json": [],
            "empleados.json": [],
            "departamentos.json": [],
            "presupuestos.json": [],
            "gastos.json": [],
            "eventos.json": []
        }

        for filename, default_data in files.items():
            filepath = os.path.join(self.data_dir, filename)
            if not os.path.exists(filepath):
                self._save_json(filepath, default_data)

    def _save_json(self, filepath: str, data: Any):
        """Guarda datos en formato JSON"""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _load_json(self, filepath: str) -> Any:
        """Carga datos desde JSON"""
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    # Gestión de Proyectos
    def get_proyectos(self) -> List[Dict]:
        """Obtiene todos los proyectos"""
        filepath = os.path.join(self.data_dir, "proyectos.json")
        return self._load_json(filepath)

    def add_proyecto(self, proyecto: Dict):
        """Agrega un nuevo proyecto"""
        proyectos = self.get_proyectos()
        proyecto['id'] = len(proyectos) + 1
        proyecto['fecha_creacion'] = datetime.now().isoformat()
        proyectos.append(proyecto)
        filepath = os.path.join(self.data_dir, "proyectos.json")
        self._save_json(filepath, proyectos)

    def update_proyecto(self, proyecto_id: int, datos: Dict):
        """Actualiza un proyecto existente"""
        proyectos = self.get_proyectos()
        for i, proyecto in enumerate(proyectos):
            if proyecto['id'] == proyecto_id:
                proyectos[i].update(datos)
                break
        filepath = os.path.join(self.data_dir, "proyectos.json")
        self._save_json(filepath, proyectos)

    def delete_proyecto(self, proyecto_id: int):
        """Elimina un proyecto"""
        proyectos = self.get_proyectos()
        proyectos = [p for p in proyectos if p['id'] != proyecto_id]
        filepath = os.path.join(self.data_dir, "proyectos.json")
        self._save_json(filepath, proyectos)

    # Gestión de Tareas
    def get_tareas(self, proyecto_id: int = None) -> List[Dict]:
        """Obtiene todas las tareas o las de un proyecto específico"""
        filepath = os.path.join(self.data_dir, "tareas.json")
        tareas = self._load_json(filepath)
        if proyecto_id:
            return [t for t in tareas if t.get('proyecto_id') == proyecto_id]
        return tareas

    def add_tarea(self, tarea: Dict):
        """Agrega una nueva tarea"""
        tareas = self.get_tareas()
        tarea['id'] = len(tareas) + 1
        tarea['fecha_creacion'] = datetime.now().isoformat()
        tareas.append(tarea)
        filepath = os.path.join(self.data_dir, "tareas.json")
        self._save_json(filepath, tareas)

    def update_tarea(self, tarea_id: int, datos: Dict):
        """Actualiza una tarea existente"""
        tareas = self.get_tareas()
        for i, tarea in enumerate(tareas):
            if tarea['id'] == tarea_id:
                tareas[i].update(datos)
                break
        filepath = os.path.join(self.data_dir, "tareas.json")
        self._save_json(filepath, tareas)

    def delete_tarea(self, tarea_id: int):
        """Elimina una tarea"""
        tareas = self.get_tareas()
        tareas = [t for t in tareas if t['id'] != tarea_id]
        filepath = os.path.join(self.data_dir, "tareas.json")
        self._save_json(filepath, tareas)

    # Gestión de Empleados
    def get_empleados(self) -> List[Dict]:
        """Obtiene todos los empleados"""
        filepath = os.path.join(self.data_dir, "empleados.json")
        return self._load_json(filepath)

    def add_empleado(self, empleado: Dict):
        """Agrega un nuevo empleado"""
        empleados = self.get_empleados()
        empleado['id'] = len(empleados) + 1
        empleado['fecha_contratacion'] = empleado.get('fecha_contratacion', datetime.now().isoformat())
        empleados.append(empleado)
        filepath = os.path.join(self.data_dir, "empleados.json")
        self._save_json(filepath, empleados)

    def update_empleado(self, empleado_id: int, datos: Dict):
        """Actualiza un empleado existente"""
        empleados = self.get_empleados()
        for i, empleado in enumerate(empleados):
            if empleado['id'] == empleado_id:
                empleados[i].update(datos)
                break
        filepath = os.path.join(self.data_dir, "empleados.json")
        self._save_json(filepath, empleados)

    def delete_empleado(self, empleado_id: int):
        """Elimina un empleado"""
        empleados = self.get_empleados()
        empleados = [e for e in empleados if e['id'] != empleado_id]
        filepath = os.path.join(self.data_dir, "empleados.json")
        self._save_json(filepath, empleados)

    # Gestión de Departamentos
    def get_departamentos(self) -> List[Dict]:
        """Obtiene todos los departamentos"""
        filepath = os.path.join(self.data_dir, "departamentos.json")
        return self._load_json(filepath)

    def add_departamento(self, departamento: Dict):
        """Agrega un nuevo departamento"""
        departamentos = self.get_departamentos()
        departamento['id'] = len(departamentos) + 1
        departamentos.append(departamento)
        filepath = os.path.join(self.data_dir, "departamentos.json")
        self._save_json(filepath, departamentos)

    def update_departamento(self, depto_id: int, datos: Dict):
        """Actualiza un departamento existente"""
        departamentos = self.get_departamentos()
        for i, depto in enumerate(departamentos):
            if depto['id'] == depto_id:
                departamentos[i].update(datos)
                break
        filepath = os.path.join(self.data_dir, "departamentos.json")
        self._save_json(filepath, departamentos)

    def delete_departamento(self, depto_id: int):
        """Elimina un departamento"""
        departamentos = self.get_departamentos()
        departamentos = [d for d in departamentos if d['id'] != depto_id]
        filepath = os.path.join(self.data_dir, "departamentos.json")
        self._save_json(filepath, departamentos)

    # Gestión de Presupuestos
    def get_presupuestos(self) -> List[Dict]:
        """Obtiene todos los presupuestos"""
        filepath = os.path.join(self.data_dir, "presupuestos.json")
        return self._load_json(filepath)

    def add_presupuesto(self, presupuesto: Dict):
        """Agrega un nuevo presupuesto"""
        presupuestos = self.get_presupuestos()
        presupuesto['id'] = len(presupuestos) + 1
        presupuesto['fecha_creacion'] = datetime.now().isoformat()
        presupuestos.append(presupuesto)
        filepath = os.path.join(self.data_dir, "presupuestos.json")
        self._save_json(filepath, presupuestos)

    def update_presupuesto(self, presupuesto_id: int, datos: Dict):
        """Actualiza un presupuesto existente"""
        presupuestos = self.get_presupuestos()
        for i, presupuesto in enumerate(presupuestos):
            if presupuesto['id'] == presupuesto_id:
                presupuestos[i].update(datos)
                break
        filepath = os.path.join(self.data_dir, "presupuestos.json")
        self._save_json(filepath, presupuestos)

    # Gestión de Gastos
    def get_gastos(self, presupuesto_id: int = None) -> List[Dict]:
        """Obtiene todos los gastos o los de un presupuesto específico"""
        filepath = os.path.join(self.data_dir, "gastos.json")
        gastos = self._load_json(filepath)
        if presupuesto_id:
            return [g for g in gastos if g.get('presupuesto_id') == presupuesto_id]
        return gastos

    def add_gasto(self, gasto: Dict):
        """Agrega un nuevo gasto"""
        gastos = self.get_gastos()
        gasto['id'] = len(gastos) + 1
        gasto['fecha'] = gasto.get('fecha', datetime.now().isoformat())
        gastos.append(gasto)
        filepath = os.path.join(self.data_dir, "gastos.json")
        self._save_json(filepath, gastos)

    # Gestión de Eventos (Calendario)
    def get_eventos(self) -> List[Dict]:
        """Obtiene todos los eventos del calendario"""
        filepath = os.path.join(self.data_dir, "eventos.json")
        return self._load_json(filepath)

    def add_evento(self, evento: Dict):
        """Agrega un nuevo evento"""
        eventos = self.get_eventos()
        evento['id'] = len(eventos) + 1
        eventos.append(evento)
        filepath = os.path.join(self.data_dir, "eventos.json")
        self._save_json(filepath, eventos)

    def delete_evento(self, evento_id: int):
        """Elimina un evento"""
        eventos = self.get_eventos()
        eventos = [e for e in eventos if e['id'] != evento_id]
        filepath = os.path.join(self.data_dir, "eventos.json")
        self._save_json(filepath, eventos)

    # Exportar datos
    def export_to_excel(self, filename: str):
        """Exporta todos los datos a un archivo Excel"""
        filepath = os.path.join(self.data_dir, filename)

        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Proyectos
            df_proyectos = pd.DataFrame(self.get_proyectos())
            if not df_proyectos.empty:
                df_proyectos.to_excel(writer, sheet_name='Proyectos', index=False)

            # Tareas
            df_tareas = pd.DataFrame(self.get_tareas())
            if not df_tareas.empty:
                df_tareas.to_excel(writer, sheet_name='Tareas', index=False)

            # Empleados
            df_empleados = pd.DataFrame(self.get_empleados())
            if not df_empleados.empty:
                df_empleados.to_excel(writer, sheet_name='Empleados', index=False)

            # Departamentos
            df_departamentos = pd.DataFrame(self.get_departamentos())
            if not df_departamentos.empty:
                df_departamentos.to_excel(writer, sheet_name='Departamentos', index=False)

            # Presupuestos
            df_presupuestos = pd.DataFrame(self.get_presupuestos())
            if not df_presupuestos.empty:
                df_presupuestos.to_excel(writer, sheet_name='Presupuestos', index=False)

            # Gastos
            df_gastos = pd.DataFrame(self.get_gastos())
            if not df_gastos.empty:
                df_gastos.to_excel(writer, sheet_name='Gastos', index=False)

            # Eventos
            df_eventos = pd.DataFrame(self.get_eventos())
            if not df_eventos.empty:
                df_eventos.to_excel(writer, sheet_name='Eventos', index=False)

        return filepath
