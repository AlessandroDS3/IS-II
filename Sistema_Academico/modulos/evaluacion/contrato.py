"""Contrato público del módulo Evaluación (cartillas, lecturas OMR y cálculo de resultados).

Publicación y Ranking consume los resultados calculados por id_resultado / id_examen. El panel del
coordinador (Organización Académica) consulta los pendientes por IPendientesEvaluacion.
"""
from typing import Protocol

from modulos.evaluacion.dominio.estado_calculo import EstadoCalculo


class IPendientesEvaluacion(Protocol):
    def lecturas_por_revisar(self) -> int:
        """Respuestas leídas que requieren revisión manual en cartillas vigentes no validadas."""

    def calculos_por_revisar(self) -> int:
        """Resultados calculados vigentes aún no revisados."""

    def resultados_por_publicar(self) -> int:
        """Resultados revisados vigentes aún no publicados."""


__all__ = ['EstadoCalculo', 'IPendientesEvaluacion']
