"""Crea el perfil docente (tabla propia docentes) de una cuenta que recibió el rol DOCENTE."""
from sqlalchemy import text

SQL_ASEGURAR_DOCENTE = text('INSERT INTO docentes(id_usuario) SELECT :id WHERE NOT EXISTS (SELECT 1 FROM docentes WHERE id_usuario=:id)')


class PerfilDocenteSQL:
    def __init__(self, motor):
        self.motor = motor

    def asegurar(self, id_usuario):
        with self.motor.begin() as conexion:
            conexion.execute(SQL_ASEGURAR_DOCENTE, {'id': id_usuario})
