"""Casos de uso de administración de cuentas de usuario."""
from modulos.identidad_acceso.aplicacion.puertos.i_protector_credenciales import IProtectorCredenciales
from modulos.identidad_acceso.dominio.autorizacion import Autorizacion
from modulos.identidad_acceso.dominio.i_gestion_usuarios_repositorio import IGestionUsuariosRepositorio
from modulos.identidad_acceso.dominio.politica_contrasena import cumple_longitud, validar_contrasena
from modulos.identidad_acceso.dominio.rol import Rol
from compartido.aplicacion.eventos import BusEventos
from modulos.identidad_acceso.contrato import RolesAsignados
from modulos.organizacion_academica.contrato import IConsultaOrganizacion

ESTADOS_CUENTA = ('ACTIVO', 'INACTIVO')
CAMPOS_OBLIGATORIOS = ('username', 'nombres', 'apellidos')


class GestionUsuariosAppService:
    def __init__(self, repositorio: IGestionUsuariosRepositorio, protector: IProtectorCredenciales,
                 organizacion: IConsultaOrganizacion, eventos: BusEventos):
        self.repositorio = repositorio
        self.protector = protector
        self.organizacion = organizacion
        self.eventos = eventos

    def crear(self, formulario, director):
        datos = {campo: formulario.get(campo, '').strip() for campo in CAMPOS_OBLIGATORIOS}
        roles = formulario.get('roles', [])
        clave = formulario.get('contrasena', '')
        if not all(datos.values()) or not cumple_longitud(clave) or not roles:
            raise ValueError('Complete usuario, nombres y apellidos, seleccione roles y use una contraseña de al menos 8 caracteres.')
        validar_contrasena(clave)
        Autorizacion.validar_roles(roles, director)
        id_usuario = self.repositorio.crear(datos, self.protector.generar_hash(clave), roles)
        self.eventos.publicar(RolesAsignados(id_usuario, tuple(roles)))

    def cambiar_estado(self, id_usuario, estado, director):
        if estado not in ESTADOS_CUENTA:
            raise ValueError('Estado no válido.')
        self.repositorio.estado(id_usuario, estado, director)

    def listar(self):
        return self.repositorio.listar()

    def cambiar_roles(self, id_usuario, roles, director, actor):
        Autorizacion.validar_roles(roles, director)
        if id_usuario == actor:
            raise ValueError('No puedes cambiar los roles de tu propia cuenta.')
        if list(roles) != [Rol.ESTUDIANTE] and self.organizacion.cuenta_vinculada_a_estudiante(id_usuario):
            raise ValueError('Esta cuenta está vinculada a un estudiante y debe conservar su rol.')
        self.repositorio.cambiar_roles(id_usuario, roles, director)
        self.eventos.publicar(RolesAsignados(id_usuario, tuple(roles)))

