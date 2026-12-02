"""Módulo Organización Académica: composición de sus dependencias y registro de su interfaz."""
from modulos.organizacion_academica.aplicacion.estudiante_app_service import EstudianteAppService
from modulos.organizacion_academica.aplicacion.organizacion_app_service import OrganizacionAppService
from modulos.identidad_acceso.contrato import RolesAsignados
from modulos.organizacion_academica.aplicacion.panel_pendientes_app_service import PanelPendientesAppService
from modulos.organizacion_academica.aplicacion.perfiles_docentes_app_service import PerfilesDocentesAppService
from modulos.organizacion_academica.infraestructura.persistencia.consulta_organizacion_sql import ConsultaOrganizacionSQL
from modulos.organizacion_academica.infraestructura.persistencia.estudiante_orm_repositorio import EstudianteORMRepositorio
from modulos.organizacion_academica.infraestructura.persistencia.organizacion_repositorio import OrganizacionRepositorio
from modulos.organizacion_academica.infraestructura.persistencia.perfil_docente_sql import PerfilDocenteSQL
from modulos.organizacion_academica.presentacion import web
from modulos.organizacion_academica.presentacion.api import crear_api

NOMBRE = 'organizacion_academica'


def publicar_puertos(motor, puertos):
    """Puertos de consulta que este módulo ofrece a los demás (ver contrato.IConsultaOrganizacion)."""
    return {'consulta_organizacion': ConsultaOrganizacionSQL(motor)}


def construir_servicios(motor, configuracion, puertos):
    perfiles = PerfilesDocentesAppService(PerfilDocenteSQL(motor))
    puertos['eventos'].suscribir(RolesAsignados, perfiles.al_asignar_roles)
    return {
        'estudiantes': EstudianteAppService(EstudianteORMRepositorio(motor)),
        'organizacion': OrganizacionAppService(OrganizacionRepositorio(motor)),
        'panel': PanelPendientesAppService(puertos['pendientes_banco'], puertos['pendientes_evaluacion']),
    }


def registrar(app, proteger, servicios):
    """Registra la interfaz web (HTML) y devuelve el Blueprint de la API REST del módulo."""
    web.registrar(app, proteger, servicios)
    return crear_api(servicios)
