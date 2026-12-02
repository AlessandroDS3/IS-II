"""Utilidades compartidas por las API REST de los módulos (respuestas JSON y errores uniformes).

Cada módulo publica su propio Blueprint bajo /api/v1; este archivo solo define el formato común
del contrato HTTP: los datos se devuelven en JSON y los errores como {"error": "...", "codigo": 4xx}.
"""
from dataclasses import asdict, is_dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from functools import wraps
from types import SimpleNamespace

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

PREFIJO_API = '/api/v1'


def a_json(valor):
    """Convierte filas de SQLAlchemy, dataclasses, fechas, decimales y enums en tipos serializables."""
    if valor is None or isinstance(valor, (bool, int, float, str)):
        return valor
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    if isinstance(valor, timedelta):
        return valor.total_seconds()
    if isinstance(valor, bytes):
        return None
    if is_dataclass(valor) and not isinstance(valor, type):
        return a_json(asdict(valor))
    if isinstance(valor, SimpleNamespace):
        return a_json(vars(valor))
    if hasattr(valor, 'keys') and hasattr(valor, '__getitem__'):
        return {str(clave): a_json(valor[clave]) for clave in valor.keys()}
    if isinstance(valor, (list, tuple, set)):
        return [a_json(elemento) for elemento in valor]
    if hasattr(valor, '_mapping'):
        return a_json(dict(valor._mapping))
    return str(valor)


def ok(datos=None, codigo=200):
    return jsonify(a_json(datos)), codigo


def error(mensaje, codigo):
    return jsonify({'error': mensaje, 'codigo': codigo}), codigo


def cuerpo_json():
    """Cuerpo JSON de la petición (un objeto vacío si no se envió)."""
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else {}


def entero(valor, nombre, minimo=1):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ValueError(f'El campo {nombre} debe ser un número entero.') from None
    if numero < minimo:
        raise ValueError(f'El campo {nombre} no es válido.')
    return numero


def caso_de_uso(funcion):
    """Traduce las excepciones de los casos de uso a respuestas HTTP JSON."""
    @wraps(funcion)
    def vista(*args, **kwargs):
        try:
            return funcion(*args, **kwargs)
        except ValueError as excepcion:
            return error(str(excepcion), 400)
        except PermissionError as excepcion:
            return error(str(excepcion), 403)
        except IntegrityError:
            return error('El recurso ya existe o viola una restricción de integridad.', 409)
        except SQLAlchemyError:
            return error('La base de datos no está disponible.', 503)
    return vista


def requiere_servicio(*servicios):
    """Responde 503 si algún servicio no está configurado (base de datos sin configurar)."""
    def decorador(funcion):
        @wraps(funcion)
        def vista(*args, **kwargs):
            if any(servicio is None for servicio in servicios):
                return error('Servicio no disponible: configure la base de datos.', 503)
            return funcion(*args, **kwargs)
        return vista
    return decorador


def no_encontrado(recurso='Recurso'):
    return error(f'{recurso} no encontrado.', 404)


def crear_blueprint(nombre):
    return Blueprint(f'api_{nombre}', __name__, url_prefix=PREFIJO_API)


def registrar_manejadores_api(app):
    """Las rutas bajo /api responden errores en JSON en lugar de páginas HTML."""
    @app.errorhandler(HTTPException)
    def manejar(excepcion):
        if request.path.startswith('/api/'):
            return error(excepcion.description or excepcion.name, excepcion.code)
        return excepcion
