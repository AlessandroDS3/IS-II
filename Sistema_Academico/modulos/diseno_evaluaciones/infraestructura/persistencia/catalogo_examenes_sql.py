"""Implementación de ICatalogoExamenes: lee solo tablas de Diseño (examenes, simulacros) y obtiene el nombre
del área por el contrato de Organización Académica (sin JOIN con la tabla areas)."""
from sqlalchemy import text

from modulos.organizacion_academica.contrato import IConsultaOrganizacion

SQL_EXAMENES = """SELECT e.id_examen,e.nombre,e.fecha_programada,e.estado,e.admite_preguntas,e.id_area,
    s.id_simulacro,s.nombre simulacro,s.estado estado_simulacro
    FROM examenes e JOIN simulacros s ON s.id_simulacro=e.id_simulacro"""
SQL_POR_ID = text(SQL_EXAMENES + ' ORDER BY e.id_examen DESC')
SQL_POR_FECHA = text(SQL_EXAMENES + ' ORDER BY e.fecha_programada DESC,e.id_examen DESC')


class CatalogoExamenesSQL:
    def __init__(self, motor, organizacion: IConsultaOrganizacion):
        self.motor = motor
        self.organizacion = organizacion

    def examenes(self, por_fecha=False):
        with self.motor.connect() as conexion:
            filas = [dict(f) for f in conexion.execute(SQL_POR_FECHA if por_fecha else SQL_POR_ID).mappings().all()]
        areas = self.organizacion.nombres_areas(fila['id_area'] for fila in filas)
        for fila in filas:
            fila['area'] = areas.get(fila['id_area'], '')
        return filas
