from datetime import datetime, timedelta, timezone

import jwt
from flask import abort, current_app, g, request

from compartido.web.api_rest import lista, texto
from identidad_acceso.dominio.autorizacion import Autorizacion
from identidad_acceso.dominio.limitador_intentos import LimitadorIntentos
from identidad_acceso.dominio.rol import ROLES_CON_PANEL, Rol

EMISOR = 'sistema-academico'
AUDIENCIA = 'api-v1'
DURACION = timedelta(minutes=30)
ROLES = lista('Roles', texto('Rol', *(r.value for r in Rol)))


def autenticar(acceso, rol):
    auth = request.authorization
    if not auth or auth.type.lower() != 'bearer' or not auth.token:
        abort(401, 'Se requiere un token de acceso.')
    try:
        token = jwt.decode(auth.token, current_app.secret_key, algorithms=['HS256'], audience=AUDIENCIA,
                           issuer=EMISOR, options={'require': ['sub', 'usuario', 'iat', 'exp']})
    except jwt.InvalidTokenError:
        abort(401, 'Token inválido o vencido.')
    if acceso is None:
        abort(503)
    cuenta = acceso.consultar_cuenta_activa(token['usuario'])
    if not cuenta or str(cuenta['id']) != token['sub']:
        abort(401, 'Cuenta inactiva o inexistente.')
    if not Autorizacion.puede_acceder(cuenta['roles'], rol):
        abort(403, 'El rol de la cuenta no permite esta operación.')
    g.cuenta = cuenta


def registrar(api):
    modulo = 'Identidad y acceso'
    limitador = LimitadorIntentos()

    @api.operacion(modulo, 'POST', '/auth/token', 'Iniciar sesión', 'acceso', rol=None,
                   campos={'usuario': texto('Usuario'), 'contrasena': texto('Contraseña', formato='password')},
                   devuelve=('access_token', 'token_type', 'expires_in', 'cuenta'))
    def iniciar_sesion(servicio, datos):
        usuario = datos['usuario'].strip()
        if limitador.bloqueado(usuario.casefold()):
            abort(429, 'Demasiados intentos. Inténtalo más tarde.')
        cuenta = servicio.iniciar_sesion(usuario, datos['contrasena'])
        if not cuenta:
            limitador.registrar_fallo(usuario.casefold())
            abort(401, 'Usuario o contraseña incorrectos, o cuenta inactiva.')
        limitador.reiniciar(usuario.casefold())
        if not any(r in ROLES_CON_PANEL for r in cuenta['roles']):
            abort(403, 'La cuenta no tiene acceso a un panel.')
        ahora = datetime.now(timezone.utc)
        token = jwt.encode({'sub': str(cuenta['id']), 'usuario': cuenta['usuario'], 'iat': ahora, 'exp': ahora + DURACION,
                            'iss': EMISOR, 'aud': AUDIENCIA}, current_app.secret_key, algorithm='HS256')
        return {'access_token': token, 'token_type': 'Bearer', 'expires_in': int(DURACION.total_seconds()),
                'cuenta': {k: cuenta[k] for k in ('id', 'usuario', 'nombre', 'roles')}}

    @api.operacion(modulo, 'GET', '/usuarios', 'Consultar usuarios', 'usuarios', devuelve=('usuarios',))
    def usuarios(servicio, datos):
        return {'usuarios': servicio.listar()}

    @api.operacion(modulo, 'POST', '/usuarios', 'Crear usuario', 'usuarios', estado=201, devuelve=('id',),
                   campos={'username': texto('Usuario'), 'nombres': texto('Nombres'), 'apellidos': texto('Apellidos'),
                           'contrasena': texto('Contraseña', formato='password'), 'roles': ROLES})
    def crear_usuario(servicio, datos):
        return {'id': servicio.crear(datos, Rol.DIRECTOR in g.cuenta['roles'])}

    @api.operacion(modulo, 'PUT', '/usuarios/<int:id>/roles', 'Cambiar roles', 'usuarios', estado=204, campos={'roles': ROLES})
    def roles_usuario(servicio, datos, id):
        servicio.cambiar_roles(id, datos['roles'], Rol.DIRECTOR in g.cuenta['roles'], g.cuenta['id'])

    @api.operacion(modulo, 'PUT', '/usuarios/<int:id>/estado', 'Cambiar estado de cuenta', 'usuarios', estado=204,
                   campos={'estado': texto('Estado', 'ACTIVO', 'INACTIVO')})
    def estado_usuario(servicio, datos, id):
        servicio.cambiar_estado(id, datos['estado'], Rol.DIRECTOR in g.cuenta['roles'])
