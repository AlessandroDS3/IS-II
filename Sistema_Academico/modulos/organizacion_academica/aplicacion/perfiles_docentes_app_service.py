"""Reacciona al evento RolesAsignados de Identidad y Acceso: toda cuenta con rol DOCENTE tiene perfil docente."""
from modulos.identidad_acceso.contrato import Rol, RolesAsignados


class PerfilesDocentesAppService:
    def __init__(self, perfiles):
        """perfiles: objeto con asegurar(id_usuario) (PerfilDocenteSQL)."""
        self.perfiles = perfiles

    def al_asignar_roles(self, evento: RolesAsignados):
        if evento.id_usuario and Rol.DOCENTE in evento.roles:
            self.perfiles.asegurar(evento.id_usuario)
