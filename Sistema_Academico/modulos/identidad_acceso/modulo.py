"""Módulo Identidad y Acceso: composición de sus dependencias y registro de su interfaz."""
from modulos.identidad_acceso.aplicacion.cuenta_usuario_app_service import CuentaUsuarioAppService
from modulos.identidad_acceso.aplicacion.gestion_usuarios_app_service import GestionUsuariosAppService
from modulos.identidad_acceso.aplicacion.token_acceso_app_service import TokenAccesoAppService
from modulos.identidad_acceso.infraestructura.emisor_tokens_jwt import EmisorTokensJWT
from modulos.identidad_acceso.infraestructura.persistencia.cuenta_usuario_orm_repositorio import CuentaUsuarioORMRepositorio
from modulos.identidad_acceso.infraestructura.persistencia.gestion_usuarios_repositorio import GestionUsuariosRepositorio
from modulos.identidad_acceso.infraestructura.protector_credenciales_werkzeug import ProtectorCredencialesWerkzeug
from modulos.identidad_acceso.presentacion import web
from modulos.identidad_acceso.presentacion.api import crear_api
from modulos.identidad_acceso.presentacion.seguridad_api import EXTENSION_ACCESO, EXTENSION_TOKENS

NOMBRE = 'identidad_acceso'


def construir_servicios(motor, configuracion, puertos):
    protector = ProtectorCredencialesWerkzeug()
    return {
        'acceso': CuentaUsuarioAppService(CuentaUsuarioORMRepositorio(motor), protector),
        'usuarios': GestionUsuariosAppService(GestionUsuariosRepositorio(motor), protector, puertos['consulta_organizacion'],
                                              puertos['eventos']),
    }


def registrar(app, proteger, servicios):
    """Registra la interfaz web (HTML) y devuelve el Blueprint de la API REST del módulo."""
    app.extensions[EXTENSION_ACCESO] = servicios.acceso
    clave = app.config.get('JWT_SECRET_KEY') or app.secret_key
    vigencia = int(app.config.get('JWT_VIGENCIA_SEGUNDOS', 3600))
    app.extensions[EXTENSION_TOKENS] = TokenAccesoAppService(servicios.acceso, EmisorTokensJWT(clave, vigencia)) if servicios.acceso else None
    web.registrar(app, proteger, servicios)
    return crear_api(servicios)
