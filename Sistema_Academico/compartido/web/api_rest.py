"""Registro de operaciones HTTP, validación de entrada y contrato OpenAPI del cliente."""
import re
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import date
from decimal import Decimal

from flask import Blueprint, Response, abort, jsonify, request
from sqlalchemy.exc import DataError, DBAPIError, IntegrityError, NoResultFound, SQLAlchemyError
from werkzeug.exceptions import HTTPException


def texto(titulo, *opciones, formato=None):
    campo = {'title': titulo, 'type': 'string'}
    if opciones:
        campo['enum'] = list(opciones)
    if formato:
        campo['format'] = formato
    return campo


def numero(titulo):
    return {'title': titulo, 'type': 'integer', 'minimum': 1}


def lista(titulo, item):
    return {'title': titulo, 'type': 'array', 'items': item}


def mapa(titulo):
    return {'title': titulo, 'type': 'object', 'additionalProperties': {'type': 'string'}}


def opcional(campo):
    return {**campo, 'x-opcional': True}


def esquema_respuesta(clave):
    """Tipos compartidos por los documentos de respuesta del contrato v1."""
    if clave in ('id', 'calculados', 'creadas', 'expires_in'):
        return {'type': 'integer'}
    if clave == 'hay_siguiente':
        return {'type': 'boolean'}
    if clave in ('siguiente', 'access_token', 'token_type'):
        return {'type': 'string'}
    if clave == 'cuenta':
        return {'type': 'object', 'required': ['id', 'usuario', 'nombre', 'roles'],
                'properties': {'id': {'type':'integer'}, 'usuario': {'type':'string'},
                               'nombre': {'type':'string'}, 'roles': {'type':'array','items':{'type':'string'}}}}
    if clave in ('estudiante', 'pregunta', 'catalogos', 'contexto', 'resumen', 'configuracion', 'entrada',
                 'resultado', 'pendientes'):
        return {'type': 'object', 'additionalProperties': True}
    return {'type': 'array', 'items': {'type': 'object', 'additionalProperties': True}}


def convertir(valor):
    if isinstance(valor, Mapping):
        return {str(k): convertir(v) for k, v in valor.items()}
    if is_dataclass(valor):
        return {c.name: convertir(getattr(valor, c.name)) for c in fields(valor)}
    if isinstance(valor, (list, tuple)):
        return [convertir(v) for v in valor]
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return str(valor)
    return valor


def _validar(valor, campo):
    tipo = campo['type']
    titulo = campo.get('title', 'Valor')
    if campo.get('format') == 'binary' and getattr(valor, 'filename', ''):
        return valor
    if tipo == 'integer' and not isinstance(valor, bool) and str(valor).isascii() and str(valor).isdigit() and int(valor) > 0:
        return int(valor)
    if tipo == 'array' and isinstance(valor, list) and valor:
        return [_validar(v, campo['items']) for v in valor]
    if tipo == 'object' and isinstance(valor, dict) and all(isinstance(v, str) for v in valor.values()):
        return valor
    if tipo == 'string' and campo.get('format') != 'binary' and isinstance(valor, str) and valor.strip():
        if 'enum' not in campo or valor in campo['enum']:
            return valor
    raise ValueError(f'Valor no válido para {titulo}.')


def _entrada(campos, metodo, multipart):
    if metodo == 'GET':
        fuente = request.args
    elif multipart:
        if request.mimetype != 'multipart/form-data':
            abort(415)
        fuente = request.form
    elif request.mimetype and not request.is_json:
        abort(415, 'Se requiere Content-Type application/json.')
    elif request.data:
        fuente = request.get_json()
        if not isinstance(fuente, dict):
            raise ValueError('Se esperaba un objeto JSON.')
    else:
        fuente = {}
    datos = {}
    for nombre, campo in campos.items():
        origen = request.files if multipart and (campo.get('format') == 'binary' or
                 campo.get('items', {}).get('format') == 'binary') else fuente
        valor = origen.get(nombre)
        if valor is None or valor == '':
            if campo.get('x-opcional'):
                continue
            raise ValueError(f'Falta el campo {campo["title"]}.')
        if campo['type'] == 'array' and hasattr(origen, 'getlist'):
            valor = origen.getlist(nombre)
        datos[nombre] = _validar(valor, campo)
    return datos


class ApiRest:
    def __init__(self, app, servicios, autenticar):
        self.bp = Blueprint('api_v1', __name__, url_prefix='/api/v1')
        self.servicios = servicios
        self.autenticar = autenticar
        self.paths = {}
        self.bp.get('/openapi.json')(self.contrato)

        @self.bp.errorhandler(ValueError)
        def entrada_invalida(error):
            return jsonify(error=str(error)), 400

        @self.bp.errorhandler(PermissionError)
        def prohibido(error):
            return jsonify(error=str(error)), 403

        @self.bp.errorhandler(SQLAlchemyError)
        def fallo_bd(error):
            if isinstance(error, NoResultFound):
                return jsonify(error='El recurso solicitado no existe.'), 404
            if isinstance(error, IntegrityError):
                return jsonify(error='El registro está duplicado o incumple una relación.'), 409
            if isinstance(error, DataError):
                return jsonify(error='Los datos exceden el formato admitido.'), 400
            if isinstance(error, DBAPIError) and getattr(error.orig, 'args', ())[:1] == (1644,):
                return jsonify(error='El estado actual impide la operación.'), 409
            app.logger.exception('Fallo de persistencia en la API')
            return jsonify(error='Servicio de datos no disponible.'), 503

        @app.errorhandler(HTTPException)
        def error_http(error):
            if not request.path.startswith('/api/'):
                return error
            respuesta = error.get_response()
            respuesta.data = app.json.dumps({'error': error.description})
            respuesta.content_type = 'application/json'
            if error.code == 401:
                respuesta.headers['WWW-Authenticate'] = 'Bearer'
            return respuesta

        @self.bp.after_request
        def privada(respuesta):
            respuesta.headers['Cache-Control'] = 'no-store'
            return respuesta

    def contrato(self):
        return {'openapi': '3.0.3', 'info': {'title': 'Sistema académico', 'version': '1.0'},
                'servers': [{'url': '/api/v1'}], 'components': {'securitySchemes': {
                    'bearer': {'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT'}}}, 'paths': self.paths}

    def operacion(self, modulo, metodo, ruta, titulo, servicio, *, rol='COORDINADOR', campos=None,
                  estado=200, devuelve=(), multipart=False, descarga=None):
        campos = campos or {}
        parametros = [{'name': n, 'in': 'path', 'required': True, 'schema': numero(n)}
                      for n in re.findall(r'<int:(\w+)>', ruta)]
        necesarios = [k for k, v in campos.items() if not v.get('x-opcional')]
        contenido = {'application/json': {'schema': {'type': 'object', 'required': list(devuelve),
                     'properties': {k: esquema_respuesta(k) for k in devuelve}}}} if devuelve else {}
        if descarga:
            contenido = {descarga: {'schema': {'type': 'string', 'format': 'binary'}}}
        operacion = {'tags': [modulo], 'summary': titulo, 'x-rol': rol, 'security': [{'bearer': []}] if rol else [],
                     'parameters': parametros, 'responses': {str(estado): {'description': titulo},
                     'default': {'description': 'Error de solicitud, autorización o persistencia', 'content': {
                         'application/json': {'schema': {'type': 'object', 'required': ['error'],
                         'properties': {'error': {'type': 'string'}}}}}}}}
        if contenido:
            operacion['responses'][str(estado)]['content'] = contenido
        if metodo == 'GET':
            parametros.extend({'name': k, 'in': 'query', 'required': k in necesarios, 'schema': v} for k, v in campos.items())
        elif campos:
            esquema = {'type': 'object', 'properties': campos}
            if necesarios:
                esquema['required'] = necesarios
            operacion['requestBody'] = {'required': bool(necesarios), 'content': {
                'multipart/form-data' if multipart else 'application/json': {'schema': esquema}}}
        path = re.sub(r'<int:(\w+)>', r'{\1}', ruta)
        self.paths.setdefault(path, {})[metodo.lower()] = operacion

        def registrar(funcion):
            operacion['operationId'] = funcion.__name__

            def vista(**ids):
                if rol:
                    self.autenticar(rol)
                instancia = getattr(self.servicios, servicio)
                if instancia is None:
                    abort(503, 'Servicio de datos no disponible.')
                if any(valor < 1 for valor in ids.values()):
                    abort(400, 'El identificador debe ser positivo.')
                resultado = funcion(instancia, _entrada(campos, metodo, multipart), **ids)
                if isinstance(resultado, Response):
                    return resultado
                if estado == 204:
                    return '', 204
                return jsonify(convertir(resultado)), estado
            self.bp.add_url_rule(ruta, funcion.__name__, vista, methods=[metodo])
            return funcion
        return registrar
