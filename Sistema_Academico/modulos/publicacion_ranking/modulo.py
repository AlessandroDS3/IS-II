"""Módulo Publicación y Ranking: composición de sus dependencias y registro de su interfaz."""
from modulos.publicacion_ranking.aplicacion.publicacion_examen_app_service import PublicacionExamenAppService
from modulos.publicacion_ranking.aplicacion.resultados_estudiante_app_service import ResultadosEstudianteAppService
from modulos.publicacion_ranking.infraestructura.persistencia.publicacion_examen_orm_repositorio import PublicacionExamenORMRepositorio
from modulos.publicacion_ranking.infraestructura.persistencia.resultados_estudiante_repositorio import ResultadosEstudianteRepositorio
from modulos.publicacion_ranking.presentacion import web

NOMBRE = 'publicacion_ranking'


def construir_servicios(motor, configuracion):
    return {
        'publicacion': PublicacionExamenAppService(PublicacionExamenORMRepositorio(motor)),
        'resultados_estudiante': ResultadosEstudianteAppService(ResultadosEstudianteRepositorio(motor)),
    }


def registrar(app, proteger, servicios):
    web.registrar(app, proteger, servicios)
