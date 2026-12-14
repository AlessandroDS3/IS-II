"""Interfaz pública del módulo Diseño de evaluaciones.

Los demás módulos solo importan desde aquí; el resto del paquete es interno.
"""
from typing import Protocol

from diseno_evaluaciones.dominio.conjunto_calificacion import ConjuntoCalificacion
from diseno_evaluaciones.dominio.estado_examen import ESTADOS_CON_CLAVE


class ICatalogoExamenes(Protocol):
    """Consulta de exámenes que ofrece Diseño de evaluaciones a Evaluación y a Publicación."""

    def examenes(self):
        """Exámenes con el nombre de su área, del más reciente al más antiguo."""


__all__ = ['ConjuntoCalificacion', 'ESTADOS_CON_CLAVE', 'ICatalogoExamenes']
