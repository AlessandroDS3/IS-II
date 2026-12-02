"""Implementación de IConsultaOrganizacion: solo lee tablas propias de Organización Académica."""
from sqlalchemy import bindparam, text

SQL_AREAS = text('SELECT id_area,nombre FROM areas ORDER BY nombre')
SQL_AREAS_ACTIVAS = text("SELECT id_area,nombre FROM areas WHERE estado='ACTIVO' ORDER BY nombre")
SQL_CICLOS = text('SELECT id_ciclo,nombre FROM ciclos_preparacion ORDER BY nombre')
SQL_CICLOS_ACTIVOS = text("SELECT id_ciclo,nombre FROM ciclos_preparacion WHERE estado='ACTIVO' ORDER BY nombre")
SQL_NOMBRES_AREAS = text('SELECT id_area AS id,nombre FROM areas WHERE id_area IN :ids').bindparams(bindparam('ids', expanding=True))
SQL_NOMBRES_CICLOS = text('SELECT id_ciclo AS id,nombre FROM ciclos_preparacion WHERE id_ciclo IN :ids').bindparams(
    bindparam('ids', expanding=True))
SQL_CUENTA_DE_ESTUDIANTE = text('SELECT COUNT(*) FROM estudiantes WHERE id_usuario=:id')


class ConsultaOrganizacionSQL:
    def __init__(self, motor):
        self.motor = motor

    def _filas(self, sql, parametros=None):
        with self.motor.connect() as conexion:
            return [dict(fila) for fila in conexion.execute(sql, parametros or {}).mappings().all()]

    def areas(self, solo_activas=False):
        return self._filas(SQL_AREAS_ACTIVAS if solo_activas else SQL_AREAS)

    def ciclos(self, solo_activos=False):
        return self._filas(SQL_CICLOS_ACTIVOS if solo_activos else SQL_CICLOS)

    def _nombres(self, sql, ids):
        ids = sorted({int(i) for i in ids if i is not None})
        if not ids:
            return {}
        return {fila['id']: fila['nombre'] for fila in self._filas(sql, {'ids': ids})}

    def nombres_areas(self, ids):
        return self._nombres(SQL_NOMBRES_AREAS, ids)

    def nombres_ciclos(self, ids):
        return self._nombres(SQL_NOMBRES_CICLOS, ids)

    def cuenta_vinculada_a_estudiante(self, id_usuario):
        with self.motor.connect() as conexion:
            return bool(conexion.execute(SQL_CUENTA_DE_ESTUDIANTE, {'id': id_usuario}).scalar_one())
