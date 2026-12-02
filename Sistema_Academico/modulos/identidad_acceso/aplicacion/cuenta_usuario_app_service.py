"""Autenticación de cuentas (la administración de cuentas está en GestionUsuariosAppService)."""
from modulos.identidad_acceso.aplicacion.puertos.i_protector_credenciales import IProtectorCredenciales
from modulos.identidad_acceso.dominio.i_cuenta_repositorio import ICuentaRepositorio


class CuentaUsuarioAppService:
    def __init__(self, repositorio: ICuentaRepositorio, protector: IProtectorCredenciales):
        self.repositorio = repositorio
        self.protector = protector

    def iniciar_sesion(self, usuario, credencial):
        cuenta = self.repositorio.buscar_por_nombre(usuario.strip())
        if not cuenta or not cuenta['activa'] or not self.protector.verificar(cuenta['password_hash'], credencial):
            return None
        return cuenta

    def consultar_cuenta_activa(self, usuario):
        cuenta = self.repositorio.buscar_por_nombre(usuario)
        return cuenta if cuenta and cuenta['activa'] else None
