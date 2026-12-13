"""Consultas de cuentas de Identidad y acceso."""
from sqlalchemy import bindparam, text

SQL_USERNAMES = text('SELECT id_usuario, username FROM usuarios WHERE id_usuario IN :ids').bindparams(
    bindparam('ids', expanding=True)
)


class CuentaUsuarioORMRepositorio:
    """Implementa ICuentaRepositorio e IConsultaUsuarios."""

    def __init__(self, motor):
        self.motor = motor

    def usernames_por_id(self, ids: tuple[int, ...]) -> dict[int, str]:
        if not ids:
            return {}
        with self.motor.connect() as conexion:
            filas = conexion.execute(SQL_USERNAMES, {'ids': ids})
            return {usuario_id: username for usuario_id, username in filas}

    def buscar_por_nombre(self, nombre):
        with self.motor.connect() as conexion:
            usuario = conexion.execute(text('SELECT id_usuario, username, password_hash, nombres, estado FROM usuarios WHERE username = :nombre'), {'nombre': nombre}).mappings().first()
            if usuario is None:
                return None
            roles = conexion.execute(text('SELECT r.nombre FROM roles r JOIN usuario_roles ur ON ur.id_rol = r.id_rol WHERE ur.id_usuario = :id'), {'id': usuario['id_usuario']}).scalars().all()
        return {'id': usuario['id_usuario'], 'usuario': usuario['username'], 'nombre': usuario['nombres'],
                'password_hash': usuario['password_hash'], 'activa': usuario['estado'] == 'ACTIVO', 'roles': list(roles)}
