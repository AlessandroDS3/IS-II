"""Área académica (Ingenierías, Biomédicas, Sociales...)."""
from dataclasses import dataclass

from modulos.organizacion_academica.dominio.registro_activable import RegistroActivable


@dataclass
class AreaAcademica(RegistroActivable):
    codigo: str = ''
