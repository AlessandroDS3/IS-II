"""Implementación de IPendientesBanco sobre la tabla propia preguntas."""
from sqlalchemy import text

from modulos.banco_preguntas.dominio.estado_pregunta import EstadoPregunta

SQL_EN_REVISION = text('SELECT COUNT(*) FROM preguntas WHERE estado=:estado')


class PendientesBancoSQL:
    def __init__(self, motor):
        self.motor = motor

    def preguntas_en_revision(self):
        with self.motor.connect() as conexion:
            return conexion.execute(SQL_EN_REVISION, {'estado': EstadoPregunta.REVISION.value}).scalar_one()
