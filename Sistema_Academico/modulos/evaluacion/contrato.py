"""Contrato público del módulo Evaluación (cartillas, lecturas OMR y cálculo de resultados).

Publicación y Ranking consume los resultados calculados por id_resultado / id_examen; no hay
otras dependencias entrantes, por eso el contrato solo publica los estados de cálculo.
"""
from modulos.evaluacion.dominio.estado_calculo import EstadoCalculo

__all__ = ['EstadoCalculo']
