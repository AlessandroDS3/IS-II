"""Contrato público del módulo Organización Académica.

Los demás módulos no usan sus entidades (Estudiante, Docente, Materia...): solo conocen los
identificadores (id_estudiante, id_area, id_materia, id_ciclo) y los estados publicados aquí.
"""
from modulos.organizacion_academica.dominio.estado_registro import EstadoRegistro

__all__ = ['EstadoRegistro']
