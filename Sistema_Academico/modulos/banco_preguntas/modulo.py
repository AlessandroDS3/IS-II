"""Módulo Banco de Preguntas: composición de sus dependencias y registro de su interfaz."""
from modulos.banco_preguntas.aplicacion.autoria_preguntas_app_service import AutoriaPreguntasAppService
from modulos.banco_preguntas.aplicacion.pregunta_app_service import PreguntaAppService
from modulos.banco_preguntas.infraestructura.imagenes_preguntas import ImagenesPreguntas
from modulos.banco_preguntas.infraestructura.persistencia.pendientes_banco_sql import PendientesBancoSQL
from modulos.banco_preguntas.infraestructura.persistencia.pregunta_orm_repositorio import PreguntaORMRepositorio
from modulos.banco_preguntas.infraestructura.persistencia.preguntas_docente_repositorio import PreguntasDocenteRepositorio
from modulos.banco_preguntas.presentacion import web
from modulos.banco_preguntas.presentacion.api import crear_api

NOMBRE = 'banco_preguntas'


def publicar_puertos(motor, puertos):
    """Puertos de consulta que este módulo ofrece a los demás (ver contrato.IPendientesBanco)."""
    return {'pendientes_banco': PendientesBancoSQL(motor)}


def construir_servicios(motor, configuracion, puertos):
    return {
        'preguntas': PreguntaAppService(PreguntaORMRepositorio(motor)),
        'autoria': AutoriaPreguntasAppService(PreguntasDocenteRepositorio(motor), puertos['catalogo_examenes'],
                                              puertos['consulta_organizacion']),
        'imagenes_preguntas': ImagenesPreguntas(configuracion.datos_privados / 'preguntas'),
    }


def registrar(app, proteger, servicios):
    """Registra la interfaz web (HTML) y devuelve el Blueprint de la API REST del módulo."""
    web.registrar(app, proteger, servicios)
    return crear_api(servicios)
