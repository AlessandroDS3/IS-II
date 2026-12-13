"""Módulo Diseño de Evaluaciones: composición de sus dependencias y registro de su interfaz."""
from modulos.diseno_evaluaciones.aplicacion.diseno_examen_app_service import DisenoExamenAppService
from modulos.diseno_evaluaciones.aplicacion.simulacro_app_service import SimulacroAppService
from modulos.diseno_evaluaciones.infraestructura.persistencia.catalogo_examenes_sql import CatalogoExamenesSQL
from modulos.diseno_evaluaciones.infraestructura.persistencia.diseno_examen_repositorio import DisenoExamenRepositorio
from modulos.diseno_evaluaciones.infraestructura.persistencia.examen_orm_repositorio import ExamenORMRepositorio
from modulos.diseno_evaluaciones.infraestructura.persistencia.simulacro_orm_repositorio import SimulacroORMRepositorio
from modulos.diseno_evaluaciones.presentacion import web
from modulos.diseno_evaluaciones.presentacion.api import crear_api

NOMBRE = 'diseno_evaluaciones'


def publicar_puertos(motor, puertos):
    """Puertos de consulta que este módulo ofrece a los demás (ver contrato.ICatalogoExamenes)."""
    return {'catalogo_examenes': CatalogoExamenesSQL(motor, puertos['consulta_organizacion'])}


def construir_servicios(motor, configuracion, puertos):
    return {
        'simulacros': SimulacroAppService(SimulacroORMRepositorio(motor), ExamenORMRepositorio(motor),
                                          puertos['consulta_organizacion']),
        'diseno': DisenoExamenAppService(DisenoExamenRepositorio(motor)),
    }


def registrar(app, proteger, servicios):
    """Registra la interfaz web (HTML) y devuelve el Blueprint de la API REST del módulo."""
    web.registrar(app, proteger, servicios)
    return crear_api(servicios)
