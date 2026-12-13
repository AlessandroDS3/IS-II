"""Contrato público del módulo Diseño de Evaluaciones.

- Evaluación usa ESTADOS_CON_CLAVE y ConjuntoCalificacion para validar que un examen se pueda calificar.
- Banco de Preguntas, Evaluación y Publicación obtienen la lista de exámenes por ICatalogoExamenes,
  en lugar de consultar con JOIN las tablas examenes/simulacros de este módulo.
"""
from typing import Protocol

from modulos.diseno_evaluaciones.dominio.conjunto_calificacion import ConjuntoCalificacion
from modulos.diseno_evaluaciones.dominio.estado_examen import ESTADOS_CON_CLAVE, ESTADOS_CONFIGURABLES


class ICatalogoExamenes(Protocol):
    def examenes(self, por_fecha: bool = False) -> list[dict]:
        """Exámenes con su área y simulacro: id_examen, nombre, fecha_programada, estado, admite_preguntas,
        id_area, area, id_simulacro, simulacro, estado_simulacro. Por defecto del más reciente (id) al más antiguo."""


__all__ = ['ConjuntoCalificacion', 'ESTADOS_CON_CLAVE', 'ESTADOS_CONFIGURABLES', 'ICatalogoExamenes']
