"""Interfaz pública del módulo Identidad y acceso.

Los demás módulos solo importan desde aquí; el resto del paquete es interno.
"""
from identidad_acceso.dominio.autorizacion import Autorizacion
from identidad_acceso.dominio.rol import Rol

__all__ = ['Autorizacion', 'Rol']
