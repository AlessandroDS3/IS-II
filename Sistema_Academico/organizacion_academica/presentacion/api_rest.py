from flask import abort

from compartido.web.api_rest import numero, opcional, texto
from organizacion_academica.dominio.reglas_organizacion import TIPOS

MODULO = 'Organización académica'
ESTUDIANTE = {k: texto(k.capitalize()) for k in ('codigo', 'nombres', 'apellidos')}
ESTUDIANTE.update({k: opcional(texto(k.capitalize())) for k in ('dni', 'email', 'telefono')})
CATALOGO = {'tipo': texto('Catálogo', *TIPOS), 'nombre': texto('Nombre')}
CATALOGO.update({k: opcional(texto(k.replace('_', ' ').capitalize())) for k in
                 ('codigo', 'horario', 'aula', 'fecha_inicio', 'fecha_fin')})
CATALOGO.update(id_eje=opcional(numero('Eje')), id_ciclo=opcional(numero('Ciclo')))


def registrar(api):
    def ruta(metodo, url, titulo, servicio='estudiantes', **opciones):
        return api.operacion(MODULO, metodo, url, titulo, servicio, **opciones)

    @ruta('GET', '/estudiantes', 'Consultar estudiantes', campos={'q': opcional(texto('Buscar por código o nombre'))},
          devuelve=('estudiantes',))
    def estudiantes(servicio, datos):
        return {'estudiantes': servicio.listar(datos.get('q', ''))}

    @ruta('POST', '/estudiantes', 'Registrar estudiante', campos=ESTUDIANTE, estado=201, devuelve=('id',))
    def registrar_estudiante(servicio, datos):
        return {'id': servicio.registrar_estudiante(datos)}

    @ruta('GET', '/estudiantes/<int:id>', 'Consultar ficha del estudiante', devuelve=('estudiante',))
    def ficha_estudiante(servicio, datos, id):
        return {'estudiante': servicio.buscar_por_id(id) or abort(404)}

    @ruta('PUT', '/estudiantes/<int:id>', 'Editar estudiante', campos=ESTUDIANTE, estado=204)
    def editar_estudiante(servicio, datos, id):
        if not servicio.buscar_por_id(id):
            abort(404)
        servicio.actualizar(id, datos)

    @ruta('PUT', '/estudiantes/<int:id>/estado', 'Cambiar estado del estudiante', estado=204,
          campos={'estado': texto('Estado', 'ACTIVO', 'INACTIVO')})
    def estado_estudiante(servicio, datos, id):
        if not servicio.cambiar_estado(id, datos['estado']):
            abort(404)

    @ruta('PUT', '/estudiantes/<int:id>/cuenta', 'Vincular cuenta de estudiante', campos={'usuario': texto('Usuario')}, estado=204)
    def vincular_estudiante(servicio, datos, id):
        servicio.vincular_cuenta(id, datos['usuario'])

    @ruta('GET', '/estudiantes/<int:id>/asignaciones', 'Consultar asignaciones', devuelve=('areas','grupos','opciones_areas','opciones_grupos'))
    def asignaciones(servicio, datos, id):
        if not servicio.buscar_por_id(id):
            abort(404)
        return dict(zip(('areas','grupos','opciones_areas','opciones_grupos'), servicio.consultar_asignaciones(id), strict=True))

    @ruta('POST', '/estudiantes/<int:id>/asignaciones', 'Asignar grupo y área', estado=204,
          campos={'grupo': numero('Grupo'), 'area': numero('Área'), 'fecha': texto('Fecha', formato='date')})
    def asignar_estudiante(servicio, datos, id):
        servicio.cambiar_asignacion(id, datos['grupo'], datos['area'], datos['fecha'])

    @ruta('GET', '/catalogos', 'Consultar organización académica', 'organizacion', devuelve=('catalogos',))
    def catalogos(servicio, datos):
        return {'catalogos': servicio.listar()}

    @ruta('POST', '/catalogos', 'Crear elemento de catálogo', 'organizacion', campos=CATALOGO, estado=204)
    def crear_catalogo(servicio, datos):
        servicio.crear(datos['tipo'], datos)

    @ruta('PUT', '/catalogos/<int:id>', 'Editar elemento de catálogo', 'organizacion', campos=CATALOGO, estado=204)
    def editar_catalogo(servicio, datos, id):
        servicio.editar(datos['tipo'], dict(datos, id=id))

    @ruta('PUT', '/catalogos/<int:id>/estado', 'Cambiar estado en catálogo', 'organizacion', estado=204,
          campos={'tipo': CATALOGO['tipo'], 'estado': texto('Estado', 'ACTIVO', 'INACTIVO', 'FINALIZADO')})
    def estado_catalogo(servicio, datos, id):
        servicio.cambiar_estado(datos['tipo'], dict(datos, id=id))

    @ruta('PUT', '/asignaciones-docentes', 'Asignar o retirar materia de docente', 'organizacion', estado=204,
          campos={'docente': numero('Docente'), 'materia': numero('Materia'), 'accion': texto('Acción', 'asignar', 'desasignar')})
    def asignar_docente(servicio, datos):
        servicio.asignar(datos, activo=datos['accion'] == 'asignar')
