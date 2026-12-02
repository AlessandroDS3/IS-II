"""Módulo Evaluación: composición de sus dependencias y registro de su interfaz."""
from modulos.evaluacion.aplicacion.calculo_resultado_app_service import CalculoResultadoAppService
from modulos.evaluacion.aplicacion.importacion_cartillas_app_service import ImportacionCartillasAppService
from modulos.evaluacion.aplicacion.revision_lecturas_app_service import RevisionLecturasAppService
from modulos.evaluacion.infraestructura.persistencia.calculo_resultados_repositorio import CalculoResultadosRepositorio
from modulos.evaluacion.infraestructura.persistencia.cargas_omr_repositorio import CargasOMRRepositorio
from modulos.evaluacion.infraestructura.persistencia.pendientes_evaluacion_sql import PendientesEvaluacionSQL
from modulos.evaluacion.infraestructura.persistencia.revision_lecturas_repositorio import RevisionLecturasRepositorio
from modulos.evaluacion.infraestructura.preparador_cartillas import PreparadorCartillas
from modulos.evaluacion.infraestructura.vision.lector_burbujas_opencv import LectorBurbujasOpenCV
from modulos.evaluacion.presentacion import web
from modulos.evaluacion.presentacion.api import crear_api

NOMBRE = 'evaluacion'


def publicar_puertos(motor, puertos):
    """Puertos de consulta que este módulo ofrece a los demás (ver contrato.IPendientesEvaluacion)."""
    return {'pendientes_evaluacion': PendientesEvaluacionSQL(motor)}


def construir_servicios(motor, configuracion, puertos):
    catalogo = puertos['catalogo_examenes']
    return {
        'cartillas': ImportacionCartillasAppService(CargasOMRRepositorio(motor),
                                                    PreparadorCartillas(configuracion.datos_privados / 'cartillas'),
                                                    LectorBurbujasOpenCV(), catalogo),
        'revision_lecturas': RevisionLecturasAppService(RevisionLecturasRepositorio(motor), catalogo),
        'calculo': CalculoResultadoAppService(CalculoResultadosRepositorio(motor)),
    }


def registrar(app, proteger, servicios):
    """Registra la interfaz web (HTML) y devuelve el Blueprint de la API REST del módulo."""
    web.registrar(app, proteger, servicios)
    return crear_api(servicios)
