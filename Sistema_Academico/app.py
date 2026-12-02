"""Composición de la aplicación Flask y de sus dependencias."""
import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from flask import Flask, redirect, request, send_from_directory
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import create_engine

from compartido.aplicacion.eventos import BusEventos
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
CLIENTE_SPA = Path(os.environ.get('SISTEMA_CLIENTE_SPA', RAIZ.parent / 'cliente_spa'))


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


def motores_por_modulo(motor_comun, modulos=MODULOS, entorno=os.environ):
    """Modularización física: cada módulo puede usar su propia conexión (usuario o base de datos de MySQL)
    con la variable SISTEMA_DATABASE_URL_<MODULO>; si no está definida, usa la conexión común."""
    motores = {}
    for modulo in modulos:
        url = entorno.get(f'SISTEMA_DATABASE_URL_{modulo.NOMBRE.upper()}')
        motores[modulo.NOMBRE] = create_engine(url, pool_pre_ping=True) if url else motor_comun
    return motores


def publicar_puertos(motores, modulos=MODULOS):
    """Fase 1: cada módulo publica los puertos de consulta de su contrato (en orden de dependencia)."""
    puertos = {}
    for modulo in modulos:
        if hasattr(modulo, 'publicar_puertos'):
            puertos.update(modulo.publicar_puertos(motores[modulo.NOMBRE], puertos))
    return puertos


def construir_servicios(motor, modulos=MODULOS, configuracion=None, entorno=os.environ):
    """Fase 2: cada módulo construye sus servicios, con SU conexión y con los puertos publicados por los
    demás. Para datos de otro contexto recibe por inyección la interfaz pública del módulo dueño."""
    configuracion = configuracion or Configuracion(DATOS_PRIVADOS)
    motores = motores_por_modulo(motor, modulos, entorno)
    puertos = {'eventos': BusEventos(), **publicar_puertos(motores, modulos)}
    servicios = {}
    for modulo in modulos:
        servicios.update(modulo.construir_servicios(motores[modulo.NOMBRE], configuracion, puertos))
    return ServiciosWeb(**servicios)


def _registrar_cliente_spa(app):
    """Sirve el cliente SPA (carpeta cliente_spa/) en /app. Es estático y solo usa la API REST: puede
    publicarse en cualquier otro servidor web sin cambiar el backend."""
    if not CLIENTE_SPA.is_dir():
        return

    @app.get('/app')
    def cliente_spa_inicio():
        return redirect('/app/')

    @app.get('/app/')
    @app.get('/app/<path:archivo>')
    def cliente_spa(archivo='index.html'):
        return send_from_directory(CLIENTE_SPA, archivo)


def _configurar_cors(app):
    """CORS para la API cuando el cliente se publica en otro origen (SISTEMA_CORS_ORIGENES separados por comas)."""
    origenes = {o.strip() for o in os.environ.get('SISTEMA_CORS_ORIGENES', '').split(',') if o.strip()}
    if not origenes:
        return

    @app.after_request
    def cabeceras_cors(respuesta):
        origen = request.headers.get('Origin')
        if request.path.startswith('/api/') and origen in origenes:
            respuesta.headers.update({'Access-Control-Allow-Origin': origen, 'Vary': 'Origin',
                                      'Access-Control-Allow-Headers': 'Authorization, Content-Type',
                                      'Access-Control-Allow-Methods': 'GET, POST, PUT, PATCH, DELETE, OPTIONS'})
        return respuesta


def crear_app(servicio_prueba=None, database_url=None, servicios=None):
    """Crea la aplicación. database_url tiene prioridad sobre la variable SISTEMA_DATABASE_URL.
    `servicios` permite inyectar otros adaptadores (por ejemplo, los de memoria de demo/memoria.py)."""
    app = Flask(__name__, template_folder='presentacion/vistas', static_folder='presentacion/vistas/recursos', static_url_path='/recursos')
    app.secret_key = _clave_secreta()
    app.config['JWT_SECRET_KEY'] = os.environ.get('SISTEMA_JWT_SECRET') or app.secret_key
    app.config['JWT_VIGENCIA_SEGUNDOS'] = int(os.environ.get('SISTEMA_JWT_VIGENCIA', '3600'))
    CSRFProtect(app)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=_cookie_segura(),
                      MAX_CONTENT_LENGTH=MAX_SUBIDA_BYTES)
    url = database_url or os.environ.get('SISTEMA_DATABASE_URL')
    if servicios is not None:
        pass
    elif url:
        servicios = construir_servicios(create_engine(url, pool_pre_ping=True))
    else:
        servicios = ServiciosWeb(acceso=servicio_prueba)
    registrar_rutas(app, servicios, MODULOS)
    _registrar_cliente_spa(app)
    _configurar_cors(app)
    return app


if __name__ == '__main__':
    crear_app().run(debug=False)
