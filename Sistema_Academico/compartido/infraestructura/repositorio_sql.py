"""Utilidades compartidas por los repositorios basados en SQLAlchemy Core."""
from sqlalchemy import text


class RepositorioSQL:
    """Base con el motor y un ayudante de consultas de solo lectura (sin consultas de negocio de ningún módulo)."""

    def __init__(self, motor):
        self.motor = motor

    def _consultar(self, sql, parametros=None):
        with self.motor.connect() as conexion:
            return conexion.execute(text(sql), parametros or {}).mappings().all()
