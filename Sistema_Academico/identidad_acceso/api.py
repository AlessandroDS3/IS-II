"""Interfaz pública del módulo Identidad y acceso.

Los demás módulos solo importan desde aquí; el resto del paquete es interno.
"""
from typing import Protocol

from identidad_acceso.dominio.autorizacion import Autorizacion
from identidad_acceso.dominio.rol import Rol


class IConsultaUsuarios(Protocol):
    """Consulta pública de nombres de usuario para otros módulos."""

    def usernames_por_id(self, ids: tuple[int, ...]) -> dict[int, str]:
        """Devuelve el username de las cuentas existentes, incluido si están inactivas."""


__all__ = ['Autorizacion', 'IConsultaUsuarios', 'Rol']
