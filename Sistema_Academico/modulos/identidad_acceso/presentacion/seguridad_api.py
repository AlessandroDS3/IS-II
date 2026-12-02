"""Autenticación y autorización de la API REST. La usan las API de todos los módulos (vía el contrato).

- Semana 3 (principal): token sin estado `Authorization: Bearer <JWT>` emitido por POST /api/v1/auth/token.
  Lo usan el cliente SPA y futuras apps móviles; no depende de cookies ni de la sesión del servidor.
- Compatibilidad: la sesión del servidor (cookie HttpOnly + SameSite=Lax) sigue aceptada mientras la web
  HTML antigua conviva con el cliente nuevo. Con cookie, toda petición que modifica datos debe ser JSON
  (un formulario de otro sitio no puede enviarla: protección CSRF).
"""
from functools import wraps

from flask import current_app, g, request, session
from sqlalchemy.exc import SQLAlchemyError

from compartido.presentacion.api_json import error
from modulos.identidad_acceso.dominio.autorizacion import Autorizacion

EXTENSION_ACCESO = 'identidad_acceso'
EXTENSION_TOKENS = 'identidad_tokens'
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


def token_bearer():
    """Token de la cabecera Authorization: Bearer <token>, o None si no viene."""
    tipo, _, token = request.headers.get('Authorization', '').partition(' ')
    return token.strip() if tipo.lower() == 'bearer' and token.strip() else None


def autenticar_peticion():
    """(reclamos, None) o (None, respuesta de error). Acepta token Bearer (JWT) o, por compatibilidad, la sesión."""
    acceso = current_app.extensions.get(EXTENSION_ACCESO)
    tokens = current_app.extensions.get(EXTENSION_TOKENS)
    if acceso is None or tokens is None:
        return None, error('La autenticación no está disponible (base de datos sin configurar).', 503)
    token = token_bearer()
    try:
        usuario = tokens.validar(token) if token else _usuario_de_la_sesion(acceso)
    except SQLAlchemyError:
        current_app.logger.exception('No se pudo verificar la identidad')
        return None, error('La base de datos no está disponible.', 503)
    if not usuario:
        if token:
            return None, error('Token inválido, vencido o de una cuenta inactiva.', 401)
        return None, error('Falta el token de acceso: POST /api/v1/auth/token y envíe Authorization: Bearer <token>.', 401)
    return usuario, None


def requiere_autenticacion(rol=None):
    """Exige un usuario autenticado y, si se indica, el rol. Deja los reclamos en flask.g.usuario."""
    def decorador(funcion):
        @wraps(funcion)
        def vista(*args, **kwargs):
            if (request.method in METODOS_QUE_MODIFICAN and not token_bearer() and request.content_length
                    and not request.is_json):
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
