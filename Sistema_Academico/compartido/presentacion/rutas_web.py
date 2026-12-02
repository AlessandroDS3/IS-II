"""Registro de las interfaces de los módulos (web HTML y API REST) y del menú contextual del examen.

No conoce los módulos concretos: recibe la lista desde la raíz de composición (app.py).
"""
from pathlib import Path

from flask import abort, request, send_from_directory, session

from compartido.presentacion.api_json import PREFIJO_API, registrar_manejadores_api
from compartido.presentacion.soporte_web import ETAPAS_EXAMEN, crear_proteger
from modulos.identidad_acceso.contrato import Rol, puede_acceder

CARPETA_OPENAPI = Path(__file__).resolve().parents[2] / 'presentacion' / 'openapi'

# Páginas de detalle que se muestran dentro de la etapa indicada del espacio del examen.
ETAPA_DE_DETALLE = {'detalle_resultado_coordinador': 'resultados_coordinador', 'detalle_carga': 'cartillas'}


def _registrar_contexto_examen(app, servicios):
    simulacros = servicios.simulacros
    cartillas = servicios.cartillas

    def examen_de_la_peticion():
        if request.endpoint == 'detalle_carga' and cartillas:
            entrada = cartillas.obtener(request.view_args['id'])
            return entrada['examen_id'] if entrada else 0
        return request.values.get('examen', type=int)

    @app.context_processor
    def contexto_navegacion():
        etapa = ETAPA_DE_DETALLE.get(request.endpoint, request.endpoint)
        if (etapa not in ETAPAS_EXAMEN or request.endpoint == 'espacio_examen'
                or not simulacros or not session.get('usuario')
                or not puede_acceder(session.get('roles', []), Rol.COORDINADOR)):
            return {}
        examen = examen_de_la_peticion()
        if not examen:
            return {}
        contexto = simulacros.contexto_examen(examen)
        if not contexto:
            abort(404)
        return {'contexto_examen': contexto, 'etapas_examen': ETAPAS_EXAMEN, 'etapa_examen': etapa}


def _registrar_api(app, apis, modulos):
    """Registra el Blueprint /api/v1 de cada módulo. La API no usa el token CSRF de los formularios: exige
    cuerpos JSON (semana 2) o tokens Bearer (semana 3), que un formulario de otro sitio no puede enviar."""
    csrf = app.extensions.get('csrf')
    for api in apis:
        app.register_blueprint(api)
        if csrf:
            csrf.exempt(api)
    registrar_manejadores_api(app)

    @app.get(PREFIJO_API)
    def indice_api():
        return {'api': 'Sistema Académico', 'version': 'v1', 'modulos': [modulo.NOMBRE for modulo in modulos],
                'documentacion': '/api/docs', 'openapi': PREFIJO_API + '/openapi.yaml'}

    @app.get(PREFIJO_API + '/openapi.yaml')
    def especificacion_openapi():
        return send_from_directory(CARPETA_OPENAPI, 'openapi.yaml', mimetype='application/yaml')

    @app.get('/api/docs')
    def documentacion_api():
        return send_from_directory(CARPETA_OPENAPI, 'swagger.html')


def registrar_rutas(app, servicios, modulos):
    """Registra el menú contextual del examen y las interfaces (web y API) de cada módulo."""
    _registrar_contexto_examen(app, servicios)
    proteger = crear_proteger(app, servicios.acceso)
    apis = [api for api in (modulo.registrar(app, proteger, servicios) for modulo in modulos) if api is not None]
    _registrar_api(app, apis, modulos)
