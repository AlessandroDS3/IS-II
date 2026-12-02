"""Módulo Evaluación: composición de sus dependencias y registro de su interfaz."""
from modulos.evaluacion.aplicacion.calculo_resultado_app_service import CalculoResultadoAppService
from modulos.evaluacion.aplicacion.importacion_cartillas_app_service import ImportacionCartillasAppService
from modulos.evaluacion.aplicacion.revision_lecturas_app_service import RevisionLecturasAppService
from modulos.evaluacion.infraestructura.persistencia.calculo_resultados_repositorio import CalculoResultadosRepositorio
from modulos.evaluacion.infraestructura.persistencia.cargas_omr_repositorio import CargasOMRRepositorio
from modulos.evaluacion.infraestructura.persistencia.revision_lecturas_repositorio import RevisionLecturasRepositorio
from modulos.evaluacion.infraestructura.preparador_cartillas import PreparadorCartillas
from modulos.evaluacion.infraestructura.vision.lector_burbujas_opencv import LectorBurbujasOpenCV
from modulos.evaluacion.presentacion import web

NOMBRE = 'evaluacion'


def construir_servicios(motor, configuracion):
    return {
        'cartillas': ImportacionCartillasAppService(CargasOMRRepositorio(motor),
                                                    PreparadorCartillas(configuracion.datos_privados / 'cartillas'),
                                                    LectorBurbujasOpenCV()),
        'revision_lecturas': RevisionLecturasAppService(RevisionLecturasRepositorio(motor)),
        'calculo': CalculoResultadoAppService(CalculoResultadosRepositorio(motor)),
    }


def registrar(app, proteger, servicios):
    web.registrar(app, proteger, servicios)
