"""Contrato público del módulo Organización Académica.

Los demás módulos no usan sus entidades (Estudiante, Docente, Materia...) ni sus tablas: solo conocen
identificadores (id_estudiante, id_area, id_ciclo) y consultan lo que necesitan por IConsultaOrganizacion,
que este módulo implementa sobre SUS tablas (sin JOIN con tablas de otros módulos).
"""
from typing import Protocol

from modulos.organizacion_academica.dominio.estado_registro import EstadoRegistro


class IConsultaOrganizacion(Protocol):
    def areas(self, solo_activas: bool = False) -> list[dict]:
        """[{'id_area', 'nombre'}] ordenadas por nombre."""

    def ciclos(self, solo_activos: bool = False) -> list[dict]:
        """[{'id_ciclo', 'nombre'}] ordenados por nombre."""

    def nombres_areas(self, ids) -> dict[int, str]:
        """{id_area: nombre} de las áreas indicadas."""

    def nombres_ciclos(self, ids) -> dict[int, str]:
        """{id_ciclo: nombre} de los ciclos indicados."""

    def cuenta_vinculada_a_estudiante(self, id_usuario: int) -> bool:
        """True si la cuenta de usuario pertenece a un estudiante."""


__all__ = ['EstadoRegistro', 'IConsultaOrganizacion']
