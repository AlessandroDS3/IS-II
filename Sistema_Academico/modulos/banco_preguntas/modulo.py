"""Módulo Banco de Preguntas: composición de sus dependencias y registro de su interfaz."""
from modulos.banco_preguntas.aplicacion.autoria_preguntas_app_service import AutoriaPreguntasAppService
from modulos.banco_preguntas.aplicacion.pregunta_app_service import PreguntaAppService
from modulos.banco_preguntas.infraestructura.imagenes_preguntas import ImagenesPreguntas
from modulos.banco_preguntas.infraestructura.persistencia.pregunta_orm_repositorio import PreguntaORMRepositorio
from modulos.banco_preguntas.infraestructura.persistencia.preguntas_docente_repositorio import PreguntasDocenteRepositorio
from modulos.banco_preguntas.presentacion import web

NOMBRE = 'banco_preguntas'


def construir_servicios(motor, configuracion):
    return {
        'preguntas': PreguntaAppService(PreguntaORMRepositorio(motor)),
        'autoria': AutoriaPreguntasAppService(PreguntasDocenteRepositorio(motor)),
        'imagenes_preguntas': ImagenesPreguntas(configuracion.datos_privados / 'preguntas'),
    }


def registrar(app, proteger, servicios):
    web.registrar(app, proteger, servicios)
