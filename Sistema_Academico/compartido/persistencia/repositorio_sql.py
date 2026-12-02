"""Utilidades compartidas por los repositorios basados en SQLAlchemy Core."""
from sqlalchemy import text


class RepositorioSQL:
    """Base técnica con el motor y una consulta de solo lectura reutilizable. No contiene consultas de negocio."""

    def __init__(self, motor):
        self.motor = motor

    def _consultar(self, sql, parametros=None):
        with self.motor.connect() as conexion:
            return conexion.execute(text(sql), parametros or {}).mappings().all()
