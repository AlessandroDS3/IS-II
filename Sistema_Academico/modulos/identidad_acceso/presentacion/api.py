"""API REST del módulo Identidad y Acceso: inicio y cierre de sesión, y administración de cuentas."""
from flask import current_app, g, session

from compartido.presentacion.api_json import caso_de_uso, crear_blueprint, cuerpo_json, error, ok, requiere_servicio
from modulos.identidad_acceso.dominio.limitador_intentos import LimitadorIntentos
from modulos.identidad_acceso.dominio.rol import ROLES_CON_PANEL, Rol
from modulos.identidad_acceso.presentacion.seguridad_api import EXTENSION_ACCESO, EXTENSION_TOKENS, requiere_autenticacion

COORDINADOR = Rol.COORDINADOR


def _es_director():
    return Rol.DIRECTOR in g.usuario['roles']


def _lista(valor, nombre):
    if not isinstance(valor, list):
        raise ValueError(f'{nombre} debe ser una lista.')
    return valor


def crear_api(servicios):
    api = crear_blueprint('identidad')
    usuarios = servicios.usuarios
    limitador = LimitadorIntentos()

    def credenciales():
        """(cuenta, None) si usuario y contraseña son válidos; (None, respuesta de error) en otro caso."""
        acceso = current_app.extensions.get(EXTENSION_ACCESO)
        if acceso is None:
            return None, error('Configure la conexión a la base de datos para iniciar sesión.', 503)
        datos = cuerpo_json()
        usuario = str(datos.get('usuario', '')).strip()
        if not usuario or not datos.get('contrasena'):
            return None, error('Indique usuario y contrasena.', 400)
        if limitador.bloqueado(usuario):
            return None, error('Demasiados intentos fallidos. Espere unos minutos.', 429)
        cuenta = acceso.iniciar_sesion(usuario, str(datos['contrasena']))
        if not cuenta:
            limitador.registrar_fallo(usuario)
            return None, error('Usuario o contraseña incorrectos, o cuenta inactiva.', 401)
        limitador.reiniciar(usuario)
        roles = [rol for rol in cuenta['roles'] if rol in ROLES_CON_PANEL]
        if not roles:
            return None, error('Esta cuenta no tiene acceso a los paneles disponibles.', 403)
        return {'id': cuenta['id'], 'usuario': cuenta['usuario'], 'nombre': cuenta['nombre'], 'roles': roles}, None

    @api.post('/auth/token')
    @caso_de_uso
    def emitir_token():
        """Autenticación sin estado: devuelve un JWT para enviar en Authorization: Bearer <token>."""
        cuenta, respuesta_error = credenciales()
        if respuesta_error:
            return respuesta_error
        return ok(current_app.extensions[EXTENSION_TOKENS].emitir(cuenta))

    @api.post('/auth/sesion')
    @caso_de_uso
    def iniciar_sesion():
        cuenta, respuesta_error = credenciales()
        if respuesta_error:
            return respuesta_error
        session.clear()
        session.update(usuario=cuenta['usuario'], usuario_id=cuenta['id'], nombre=cuenta['nombre'], roles=cuenta['roles'])
        return ok({'usuario': cuenta})

    @api.delete('/auth/sesion')
    def cerrar_sesion():
        session.clear()
        return '', 204

    @api.get('/auth/yo')
    @requiere_autenticacion()
    def yo():
        return ok({'id': g.usuario['uid'], 'usuario': g.usuario['sub'], 'nombre': g.usuario.get('nombre'), 'roles': g.usuario['roles']})

    @api.get('/usuarios')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(usuarios)
    @caso_de_uso
    def listar_usuarios():
        return ok(usuarios.listar())

    @api.post('/usuarios')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(usuarios)
    @caso_de_uso
    def crear_usuario():
        datos = cuerpo_json()
        _lista(datos.get('roles', []), 'roles')
        usuarios.crear(datos, _es_director())
        return ok({'mensaje': 'Cuenta creada correctamente.', 'username': datos.get('username')}, 201)

    @api.patch('/usuarios/<int:id_usuario>/estado')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(usuarios)
    @caso_de_uso
    def cambiar_estado(id_usuario):
        estado = cuerpo_json().get('estado', '')
        usuarios.cambiar_estado(id_usuario, estado, _es_director())
        return ok({'id': id_usuario, 'estado': estado})

    @api.put('/usuarios/<int:id_usuario>/roles')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(usuarios)
    @caso_de_uso
    def cambiar_roles(id_usuario):
        roles = _lista(cuerpo_json().get('roles', []), 'roles')
        usuarios.cambiar_roles(id_usuario, roles, _es_director(), g.usuario['uid'])
        return ok({'id': id_usuario, 'roles': roles})

    return api
