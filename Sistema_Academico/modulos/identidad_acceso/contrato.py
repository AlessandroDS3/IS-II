"""Contrato público del módulo Identidad y Acceso.

Es lo ÚNICO que otros módulos (y el núcleo compartido) pueden importar de este contexto:
los nombres de rol (lenguaje publicado), la regla de autorización por rol y el evento RolesAsignados y el decorador que protege las API REST.
"""
from dataclasses import dataclass

from modulos.identidad_acceso.dominio.autorizacion import Autorizacion
from modulos.identidad_acceso.dominio.rol import Rol
from modulos.identidad_acceso.presentacion.seguridad_api import requiere_autenticacion


def puede_acceder(roles, requerido):
    return Autorizacion.puede_acceder(roles, requerido)


@dataclass(frozen=True)
class RolesAsignados:
    """Evento de dominio: a la cuenta id_usuario se le asignaron estos roles (al crearla o al cambiarlos)."""
    id_usuario: int
    roles: tuple


__all__ = ['Rol', 'RolesAsignados', 'puede_acceder', 'requiere_autenticacion']
