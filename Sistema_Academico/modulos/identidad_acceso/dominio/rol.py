"""Roles del sistema (mismos nombres que la tabla roles)."""
from enum import StrEnum


class Rol(StrEnum):
    ESTUDIANTE = 'ESTUDIANTE'
    DOCENTE = 'DOCENTE'
    COORDINADOR = 'COORDINADOR'
    DIRECTOR = 'DIRECTOR'


ROLES_CON_PANEL = (Rol.COORDINADOR, Rol.DIRECTOR, Rol.ESTUDIANTE, Rol.DOCENTE)
# Perfiles propios de Identidad. El perfil docente pertenece a Organización Académica, que lo crea al recibir
# el evento RolesAsignados.
ROLES_CON_PERFIL = ((Rol.COORDINADOR, 'coordinadores'), (Rol.DIRECTOR, 'directores'))
