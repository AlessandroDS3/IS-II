"""Módulo Organización Académica: composición de sus dependencias y registro de su interfaz."""
from modulos.organizacion_academica.aplicacion.estudiante_app_service import EstudianteAppService
from modulos.organizacion_academica.aplicacion.organizacion_app_service import OrganizacionAppService
from modulos.organizacion_academica.aplicacion.panel_pendientes_app_service import PanelPendientesAppService
from modulos.organizacion_academica.infraestructura.persistencia.estudiante_orm_repositorio import EstudianteORMRepositorio
from modulos.organizacion_academica.infraestructura.persistencia.organizacion_repositorio import OrganizacionRepositorio
from modulos.organizacion_academica.infraestructura.persistencia.panel_pendientes_repositorio import PanelPendientesRepositorio
from modulos.organizacion_academica.presentacion import web

NOMBRE = 'organizacion_academica'


def construir_servicios(motor, configuracion):
    return {
        'estudiantes': EstudianteAppService(EstudianteORMRepositorio(motor)),
        'organizacion': OrganizacionAppService(OrganizacionRepositorio(motor)),
        'panel': PanelPendientesAppService(PanelPendientesRepositorio(motor)),
    }


def registrar(app, proteger, servicios):
    web.registrar(app, proteger, servicios)
