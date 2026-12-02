"""Módulo Diseño de Evaluaciones: composición de sus dependencias y registro de su interfaz."""
from modulos.diseno_evaluaciones.aplicacion.diseno_examen_app_service import DisenoExamenAppService
from modulos.diseno_evaluaciones.aplicacion.simulacro_app_service import SimulacroAppService
from modulos.diseno_evaluaciones.infraestructura.persistencia.diseno_examen_repositorio import DisenoExamenRepositorio
from modulos.diseno_evaluaciones.infraestructura.persistencia.examen_orm_repositorio import ExamenORMRepositorio
from modulos.diseno_evaluaciones.infraestructura.persistencia.simulacro_orm_repositorio import SimulacroORMRepositorio
from modulos.diseno_evaluaciones.presentacion import web

NOMBRE = 'diseno_evaluaciones'


def construir_servicios(motor, configuracion):
    return {
        'simulacros': SimulacroAppService(SimulacroORMRepositorio(motor), ExamenORMRepositorio(motor)),
        'diseno': DisenoExamenAppService(DisenoExamenRepositorio(motor)),
    }


def registrar(app, proteger, servicios):
    web.registrar(app, proteger, servicios)
