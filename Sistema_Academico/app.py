"""Composición de la aplicación Flask y de sus dependencias."""
import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from flask import Flask
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import create_engine

from compartido.presentacion.rutas_web import registrar_rutas
from compartido.presentacion.servicios_web import ServiciosWeb
from modulos.banco_preguntas import modulo as banco_preguntas
from modulos.diseno_evaluaciones import modulo as diseno_evaluaciones
from modulos.evaluacion import modulo as evaluacion
from modulos.identidad_acceso import modulo as identidad_acceso
from modulos.organizacion_academica import modulo as organizacion_academica
from modulos.publicacion_ranking import modulo as publicacion_ranking

logger = logging.getLogger(__name__)

RAIZ = Path(__file__).parent
DATOS_PRIVADOS = RAIZ / 'datos_privados'
MAX_SUBIDA_BYTES = 40 * 1024 * 1024


def _clave_secreta():
    clave = os.environ.get('SISTEMA_SECRET_KEY')
    if clave:
        return clave
    logger.warning('SISTEMA_SECRET_KEY no está definida: se usa una clave temporal y las sesiones se perderán al reiniciar. '
                   'Defínela en producción y cuando se usen varios procesos.')
    return secrets.token_hex(32)


def _cookie_segura():
    return os.environ.get('SISTEMA_COOKIE_SECURE', '').lower() in ('1', 'true', 'si', 'sí')


# Módulos del monolito modular (un contexto delimitado de DDD cada uno), en orden de registro.
MODULOS = (identidad_acceso, organizacion_academica, banco_preguntas, diseno_evaluaciones, evaluacion, publicacion_ranking)


@dataclass(frozen=True)
class Configuracion:
    datos_privados: Path


def construir_servicios(motor, modulos=MODULOS, configuracion=None):
    """Cada módulo construye sus propios servicios; aquí solo se reúnen (raíz de composición)."""
    configuracion = configuracion or Configuracion(DATOS_PRIVADOS)
    servicios = {}
    for modulo in modulos:
        servicios.update(modulo.construir_servicios(motor, configuracion))
    return ServiciosWeb(**servicios)


def crear_app(servicio_prueba=None, database_url=None):
    """Crea la aplicación. database_url tiene prioridad sobre la variable SISTEMA_DATABASE_URL."""
    app = Flask(__name__, template_folder='presentacion/vistas', static_folder='presentacion/vistas/recursos', static_url_path='/recursos')
    app.secret_key = _clave_secreta()
    CSRFProtect(app)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=_cookie_segura(),
                      MAX_CONTENT_LENGTH=MAX_SUBIDA_BYTES)
    url = database_url or os.environ.get('SISTEMA_DATABASE_URL')
    if url:
        servicios = construir_servicios(create_engine(url, pool_pre_ping=True))
    else:
        servicios = ServiciosWeb(acceso=servicio_prueba)
    registrar_rutas(app, servicios, MODULOS)
    return app


if __name__ == '__main__':
    crear_app().run(debug=False)
