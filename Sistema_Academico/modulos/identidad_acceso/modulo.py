"""Módulo Identidad y Acceso: composición de sus dependencias y registro de su interfaz."""
from modulos.identidad_acceso.aplicacion.cuenta_usuario_app_service import CuentaUsuarioAppService
from modulos.identidad_acceso.aplicacion.gestion_usuarios_app_service import GestionUsuariosAppService
from modulos.identidad_acceso.infraestructura.persistencia.cuenta_usuario_orm_repositorio import CuentaUsuarioORMRepositorio
from modulos.identidad_acceso.infraestructura.persistencia.gestion_usuarios_repositorio import GestionUsuariosRepositorio
from modulos.identidad_acceso.infraestructura.protector_credenciales_werkzeug import ProtectorCredencialesWerkzeug
from modulos.identidad_acceso.presentacion import web

NOMBRE = 'identidad_acceso'


def construir_servicios(motor, configuracion):
    protector = ProtectorCredencialesWerkzeug()
    return {
        'acceso': CuentaUsuarioAppService(CuentaUsuarioORMRepositorio(motor), protector),
        'usuarios': GestionUsuariosAppService(GestionUsuariosRepositorio(motor), protector),
    }


def registrar(app, proteger, servicios):
    web.registrar(app, proteger, servicios)
