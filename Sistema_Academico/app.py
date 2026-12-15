"""Composición de la aplicación Flask y de sus dependencias."""
import logging
import os
import secrets
from pathlib import Path

from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# Raíz de composición: único lugar que conoce las clases internas de todos los módulos.
from banco_preguntas.aplicacion.autoria_preguntas_app_service import AutoriaPreguntasAppService
from banco_preguntas.aplicacion.pregunta_app_service import PreguntaAppService
from banco_preguntas.infraestructura.imagenes_preguntas import ImagenesPreguntas
from banco_preguntas.infraestructura.pregunta_orm_repositorio import PreguntaORMRepositorio
from banco_preguntas.infraestructura.preguntas_docente_repositorio import PreguntasDocenteRepositorio
from compartido.web.servicios_web import ServiciosWeb
from diseno_evaluaciones.aplicacion.diseno_examen_app_service import DisenoExamenAppService
from diseno_evaluaciones.aplicacion.simulacro_app_service import SimulacroAppService
from diseno_evaluaciones.infraestructura.catalogo_examenes_repositorio import CatalogoExamenesRepositorio
from diseno_evaluaciones.infraestructura.diseno_examen_repositorio import DisenoExamenRepositorio
from diseno_evaluaciones.infraestructura.examen_orm_repositorio import ExamenORMRepositorio
from diseno_evaluaciones.infraestructura.simulacro_orm_repositorio import SimulacroORMRepositorio
from evaluacion.aplicacion.calculo_resultado_app_service import CalculoResultadoAppService
from evaluacion.aplicacion.importacion_cartillas_app_service import ImportacionCartillasAppService
from evaluacion.aplicacion.panel_pendientes_app_service import PanelPendientesAppService
from evaluacion.aplicacion.revision_lecturas_app_service import RevisionLecturasAppService
from evaluacion.infraestructura.calculo_resultados_repositorio import CalculoResultadosRepositorio
from evaluacion.infraestructura.cargas_omr_repositorio import CargasOMRRepositorio
from evaluacion.infraestructura.panel_pendientes_repositorio import PanelPendientesRepositorio
from evaluacion.infraestructura.preparador_cartillas import PreparadorCartillas
from evaluacion.infraestructura.revision_lecturas_repositorio import RevisionLecturasRepositorio
from evaluacion.infraestructura.vision.lector_burbujas_opencv import LectorBurbujasOpenCV
from identidad_acceso.aplicacion.cuenta_usuario_app_service import CuentaUsuarioAppService
from identidad_acceso.aplicacion.gestion_usuarios_app_service import GestionUsuariosAppService
from identidad_acceso.infraestructura.cuenta_usuario_orm_repositorio import CuentaUsuarioORMRepositorio
from identidad_acceso.infraestructura.gestion_usuarios_repositorio import GestionUsuariosRepositorio
from identidad_acceso.infraestructura.protector_credenciales_werkzeug import ProtectorCredencialesWerkzeug
from organizacion_academica.aplicacion.estudiante_app_service import EstudianteAppService
from organizacion_academica.aplicacion.organizacion_app_service import OrganizacionAppService
from organizacion_academica.infraestructura.estudiante_orm_repositorio import EstudianteORMRepositorio
from organizacion_academica.infraestructura.organizacion_repositorio import OrganizacionRepositorio
from publicacion_ranking.aplicacion.publicacion_examen_app_service import PublicacionExamenAppService
from publicacion_ranking.aplicacion.resultados_estudiante_app_service import ResultadosEstudianteAppService
from publicacion_ranking.infraestructura.publicacion_examen_orm_repositorio import PublicacionExamenORMRepositorio
from publicacion_ranking.infraestructura.resultados_estudiante_repositorio import ResultadosEstudianteRepositorio
from rutas import registrar_api, registrar_rutas

logger = logging.getLogger(__name__)

RAIZ = Path(__file__).parent
DATOS_PRIVADOS = RAIZ / 'datos_privados'
MAX_SUBIDA_BYTES = 40 * 1024 * 1024
CABECERAS_SEGURIDAD = {
    # Las plantillas clásicas usan atributos style; los scripts solo se cargan desde archivos propios.
    'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                               "img-src 'self' data: blob:; object-src 'none'; base-uri 'self'; "
                               "form-action 'self'; frame-ancestors 'none'",
    'X-Frame-Options': 'DENY',
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'same-origin',
}


def _clave_secreta():
    clave = os.environ.get('SISTEMA_SECRET_KEY')
    if clave:
        return clave
    logger.warning('SISTEMA_SECRET_KEY no está definida: se usa una clave temporal y los tokens vencerán al reiniciar. '
                   'Defínela en producción y cuando se usen varios procesos.')
    return secrets.token_hex(32)


def _cookie_segura():
    return os.environ.get('SISTEMA_COOKIE_SECURE', '').lower() in ('1', 'true', 'si', 'sí')


def construir_servicios(motor, protector):
    """Crea los servicios de aplicación conectados a sus repositorios."""
    catalogo_examenes = CatalogoExamenesRepositorio(motor)  # interfaz pública de Diseño de evaluaciones
    cuentas = CuentaUsuarioORMRepositorio(motor)
    return ServiciosWeb(
        acceso=CuentaUsuarioAppService(cuentas, protector),
        usuarios=GestionUsuariosAppService(GestionUsuariosRepositorio(motor), protector),
        estudiantes=EstudianteAppService(EstudianteORMRepositorio(motor)),
        organizacion=OrganizacionAppService(OrganizacionRepositorio(motor)),
        panel=PanelPendientesAppService(PanelPendientesRepositorio(motor)),
        simulacros=SimulacroAppService(SimulacroORMRepositorio(motor), ExamenORMRepositorio(motor)),
        diseno=DisenoExamenAppService(DisenoExamenRepositorio(motor)),
        preguntas=PreguntaAppService(PreguntaORMRepositorio(motor)),
        autoria=AutoriaPreguntasAppService(PreguntasDocenteRepositorio(motor)),
        imagenes_preguntas=ImagenesPreguntas(DATOS_PRIVADOS / 'preguntas'),
        cartillas=ImportacionCartillasAppService(CargasOMRRepositorio(motor), PreparadorCartillas(DATOS_PRIVADOS / 'cartillas'),
                                                 LectorBurbujasOpenCV(), catalogo_examenes, usuarios=cuentas),
        revision_lecturas=RevisionLecturasAppService(RevisionLecturasRepositorio(motor), catalogo_examenes,
                                                    usuarios=cuentas),
        calculo=CalculoResultadoAppService(CalculoResultadosRepositorio(motor)),
        publicacion=PublicacionExamenAppService(PublicacionExamenORMRepositorio(motor), catalogo_examenes),
        resultados_estudiante=ResultadosEstudianteAppService(ResultadosEstudianteRepositorio(motor)),
    )


def _agregar_cabeceras(respuesta):
    for nombre, valor in CABECERAS_SEGURIDAD.items():
        respuesta.headers.setdefault(nombre, valor)
    return respuesta


def _registrar_salud(app, motor):
    """Ruta que consulta el despliegue para saber si la aplicación y MySQL responden."""
    @app.get('/salud')
    def salud():
        if motor is None:
            return jsonify(estado='sin base de datos'), 503
        try:
            with motor.connect() as conexion:
                conexion.execute(text('SELECT 1'))
        except SQLAlchemyError:
            app.logger.exception('La base de datos no responde')
            return jsonify(estado='sin base de datos'), 503
        return jsonify(estado='disponible')


def crear_app(servicio_prueba=None, database_url=None, *, interfaz_clasica=False):
    """Crea la aplicación. database_url tiene prioridad sobre la variable SISTEMA_DATABASE_URL."""
    app = Flask(__name__, template_folder='compartido/web/vistas', static_folder='compartido/web/vistas/recursos', static_url_path='/recursos')
    app.secret_key = _clave_secreta()
    app.json.sort_keys = False
    csrf = CSRFProtect(app)
    app.config['DIRECTORIO_CARTILLAS'] = DATOS_PRIVADOS / 'cartillas'
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=_cookie_segura(),
                      MAX_CONTENT_LENGTH=MAX_SUBIDA_BYTES)
    url = database_url or os.environ.get('SISTEMA_DATABASE_URL')
    motor = create_engine(url, pool_pre_ping=True) if url else None
    if motor is not None:
        servicios = construir_servicios(motor, ProtectorCredencialesWerkzeug())
    else:
        servicios = ServiciosWeb(acceso=servicio_prueba)
    app.after_request(_agregar_cabeceras)
    _registrar_salud(app, motor)
    csrf.exempt(registrar_api(app, servicios))
    if interfaz_clasica:
        registrar_rutas(app, servicios)
    else:
        def inicio():
            return app.send_static_file('portal/index.html')
        for entrada in ('/', '/elegir-rol', '/coordinador', '/director', '/docente', '/estudiante'):
            app.add_url_rule(entrada, 'inicio', inicio, methods=['GET'])
    return app


if __name__ == '__main__':
    crear_app().run(debug=False)
