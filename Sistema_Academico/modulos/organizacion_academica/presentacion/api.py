"""API REST del módulo Organización Académica: estudiantes, catálogos y pendientes del coordinador."""
from flask import request

from compartido.presentacion.api_json import caso_de_uso, crear_blueprint, cuerpo_json, no_encontrado, ok, requiere_servicio
from modulos.identidad_acceso.contrato import Rol, requiere_autenticacion

COORDINADOR = Rol.COORDINADOR


def crear_api(servicios):
    api = crear_blueprint('organizacion')
    estudiantes = servicios.estudiantes
    organizacion = servicios.organizacion
    panel = servicios.panel

    @api.get('/estudiantes')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(estudiantes)
    @caso_de_uso
    def listar_estudiantes():
        return ok(estudiantes.listar(request.args.get('q', '')))

    @api.post('/estudiantes')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(estudiantes)
    @caso_de_uso
    def registrar_estudiante():
        datos = cuerpo_json()
        estudiantes.registrar_estudiante(datos)
        return ok({'mensaje': 'Estudiante registrado correctamente.', 'codigo': datos.get('codigo')}, 201)

    @api.get('/estudiantes/<int:id_estudiante>')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(estudiantes)
    @caso_de_uso
    def obtener_estudiante(id_estudiante):
        registro = estudiantes.buscar_por_id(id_estudiante)
        return ok(registro) if registro else no_encontrado('Estudiante')

    @api.put('/estudiantes/<int:id_estudiante>')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(estudiantes)
    @caso_de_uso
    def actualizar_estudiante(id_estudiante):
        if not estudiantes.buscar_por_id(id_estudiante):
            return no_encontrado('Estudiante')
        estudiantes.actualizar(id_estudiante, cuerpo_json())
        return ok({'id': id_estudiante, 'mensaje': 'Estudiante actualizado correctamente.'})

    @api.patch('/estudiantes/<int:id_estudiante>/estado')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(estudiantes)
    @caso_de_uso
    def cambiar_estado_estudiante(id_estudiante):
        estado = cuerpo_json().get('estado', '')
        if not estudiantes.cambiar_estado(id_estudiante, estado):
            return no_encontrado('Estudiante')
        return ok({'id': id_estudiante, 'estado': estado})

    @api.get('/organizacion/catalogos')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(organizacion)
    @caso_de_uso
    def catalogos():
        return ok(organizacion.listar())

    @api.get('/coordinador/pendientes')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(panel)
    @caso_de_uso
    def pendientes():
        return ok(panel.consultar_pendientes())

    return api
