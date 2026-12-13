"""Puerto de persistencia de simulacros."""
from typing import Protocol


class ISimulacroRepositorio(Protocol):
    def simulacros(self):
        """(simulacros con id_ciclo, exámenes con id_area); solo tablas propias del módulo."""

    def crear_simulacro(self, datos, usuario_id):
        """Registra un simulacro con un examen por cada área indicada."""

    def agregar_areas(self, simulacro, areas, usuario_id):
        """Añade exámenes de nuevas áreas a un simulacro abierto."""
