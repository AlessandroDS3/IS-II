"""Contrato público del módulo Identidad y Acceso.

Es lo ÚNICO que otros módulos (y el núcleo compartido) pueden importar de este contexto:
los nombres de rol (lenguaje publicado) y la regla de autorización por rol.
"""
from modulos.identidad_acceso.dominio.autorizacion import Autorizacion
from modulos.identidad_acceso.dominio.rol import Rol


def puede_acceder(roles, requerido):
    return Autorizacion.puede_acceder(roles, requerido)


__all__ = ['Rol', 'puede_acceder']
