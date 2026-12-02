"""Contrato público del módulo Banco de Preguntas.

Otros módulos (Diseño de Evaluaciones) solo referencian preguntas por id_pregunta / id_version
y conocen los estados publicados; nunca las clases Pregunta o VersionPregunta.
"""
from typing import Protocol

from modulos.banco_preguntas.dominio.estado_pregunta import EstadoPregunta


class IPendientesBanco(Protocol):
    def preguntas_en_revision(self) -> int:
        """Cantidad de preguntas enviadas por docentes que esperan revisión del coordinador."""


__all__ = ['EstadoPregunta', 'IPendientesBanco']
