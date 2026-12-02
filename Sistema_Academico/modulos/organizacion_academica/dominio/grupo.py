"""Grupo académico de un ciclo."""
from dataclasses import dataclass

from modulos.organizacion_academica.dominio.registro_activable import RegistroActivable


@dataclass
class Grupo(RegistroActivable):
    ciclo_id: int | None = None
    horario: str | None = None
    aula: str | None = None
