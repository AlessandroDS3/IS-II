"""Contrato público del módulo Diseño de Evaluaciones.

Lo usa Evaluación para saber si un examen ya tiene clave confirmada y para validar que el
conjunto examen + clave + política de puntaje sea coherente antes de calificar.
"""
from modulos.diseno_evaluaciones.dominio.conjunto_calificacion import ConjuntoCalificacion
from modulos.diseno_evaluaciones.dominio.estado_examen import ESTADOS_CON_CLAVE, ESTADOS_CONFIGURABLES

__all__ = ['ConjuntoCalificacion', 'ESTADOS_CON_CLAVE', 'ESTADOS_CONFIGURABLES']
