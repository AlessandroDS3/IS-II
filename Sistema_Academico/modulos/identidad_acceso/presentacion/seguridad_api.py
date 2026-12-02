"""Autenticación y autorización de la API REST. La usan las API de todos los módulos (vía el contrato).

Semana 2: la API reutiliza la sesión del servidor (cookie HttpOnly + SameSite=Lax). Toda petición que
modifica datos debe enviar JSON, lo que impide que un formulario de otro sitio la invoque (CSRF).
"""
from functools import wraps

from flask import current_app, g, request, session
from sqlalchemy.exc import SQLAlchemyError

from compartido.presentacion.api_json import error
from modulos.identidad_acceso.dominio.autorizacion import Autorizacion

EXTENSION_ACCESO = 'identidad_acceso'
METODOS_QUE_MODIFICAN = ('POST', 'PUT', 'PATCH', 'DELETE')


def _usuario_de_la_sesion(acceso):
    """Reclamos del usuario en sesión si su cuenta sigue activa; None en otro caso."""
    if not session.get('usuario'):
        return None
    cuenta = acceso.consultar_cuenta_activa(session['usuario'])
    if not cuenta or cuenta['id'] != session.get('usuario_id'):
        session.clear()
        return None
    return {'sub': session['usuario'], 'uid': cuenta['id'], 'nombre': session.get('nombre'), 'roles': list(cuenta['roles'])}


def autenticar_peticion():
    """(reclamos, None) o (None, respuesta de error). Punto único que la semana 3 extiende con JWT."""
    acceso = current_app.extensions.get(EXTENSION_ACCESO)
    if acceso is None:
        return None, error('La autenticación no está disponible (base de datos sin configurar).', 503)
    try:
        usuario = _usuario_de_la_sesion(acceso)
    except SQLAlchemyError:
        current_app.logger.exception('No se pudo verificar la sesión')
        return None, error('La base de datos no está disponible.', 503)
    if not usuario:
        return None, error('Inicie sesión: POST /api/v1/auth/sesion.', 401)
    return usuario, None


def requiere_autenticacion(rol=None):
    """Exige un usuario autenticado y, si se indica, el rol. Deja los reclamos en flask.g.usuario."""
    def decorador(funcion):
        @wraps(funcion)
        def vista(*args, **kwargs):
            if request.method in METODOS_QUE_MODIFICAN and request.content_length and not request.is_json:
                return error('Envíe el cuerpo como application/json.', 415)
            usuario, respuesta_error = autenticar_peticion()
            if respuesta_error:
                return respuesta_error
            if rol and not Autorizacion.puede_acceder(usuario['roles'], rol):
                return error('No tiene permisos para este recurso.', 403)
            g.usuario = usuario
            return funcion(*args, **kwargs)
        return vista
    return decorador
