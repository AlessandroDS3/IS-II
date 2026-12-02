"""Contrato público del módulo Banco de Preguntas.

Otros módulos (Diseño de Evaluaciones) solo referencian preguntas por id_pregunta / id_version
y conocen los estados publicados; nunca las clases Pregunta o VersionPregunta.
"""
from modulos.banco_preguntas.dominio.estado_pregunta import EstadoPregunta

__all__ = ['EstadoPregunta']
