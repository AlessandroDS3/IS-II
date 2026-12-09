from flask import abort

from compartido.web.api_rest import lista, numero, opcional, texto
from organizacion_academica.dominio.reglas_organizacion import MAX_CODIGO_AREA, MAX_NOMBRE, TIPOS

MODULO = 'Organización académica'
ESTUDIANTE = {k: texto(k.capitalize()) for k in ('codigo', 'nombres', 'apellidos')}
ESTUDIANTE.update({k: opcional(texto(k.capitalize())) for k in ('dni', 'email', 'telefono')})
FICHA_ESTUDIANTE = {'type': 'object', 'properties': {
    'id_estudiante': numero('ID de estudiante'),
    'id_usuario': {**numero('ID de cuenta vinculada'), 'nullable': True},
    'codigo_estudiante': texto('Código'),
    'nombres': texto('Nombres'),
    'apellidos': texto('Apellidos'),
    'estado': {**texto('Estado', 'ACTIVO', 'INACTIVO', None), 'nullable': True},
}}
OPCION = {'type': 'object', 'properties': {'id': numero('ID'), 'nombre': texto('Nombre')}}
PERIODO = {'type': 'object', 'properties': {
    'nombre': texto('Nombre'), 'fecha_inicio': texto('Inicio', formato='date'),
    'fecha_fin': {**texto('Fin', formato='date'), 'nullable': True},
}}
CATALOGOS = {'type': 'object', 'properties': {
    'areas': lista('Áreas', {'type': 'object', 'properties': {
        **OPCION['properties'], 'codigo': texto('Código'),
        'estado': {**texto('Estado', 'ACTIVO', 'INACTIVO', None), 'nullable': True},
    }}),
}, 'description': 'Incluye áreas, ejes, materias, ciclos, grupos, docentes y asignaciones.'}
CATALOGO = {
    'tipo': texto('Catálogo', *TIPOS),
    'nombre': {**texto('Nombre'), 'maxLength': MAX_NOMBRE},
    'codigo': opcional({**texto('Código'), 'maxLength': MAX_CODIGO_AREA,
                        'description': 'Obligatorio para áreas.'}),
    'horario': opcional(texto('Horario del grupo')),
    'aula': opcional(texto('Aula del grupo')),
    'fecha_inicio': opcional(texto('Inicio del ciclo', formato='date')),
    'fecha_fin': opcional({**texto('Fin del ciclo', formato='date'),
                          'description': 'Igual o posterior a fecha_inicio.'}),
    'id_eje': opcional({**numero('Eje temático'), 'description': 'Obligatorio para materias.'}),
    'id_ciclo': opcional({**numero('Ciclo'), 'description': 'Obligatorio para grupos.'}),
}


def registrar(api):
    def ruta(metodo, url, titulo, servicio='estudiantes', **opciones):
        return api.operacion(MODULO, metodo, url, titulo, servicio, **opciones)

    @ruta('GET', '/estudiantes', 'Consultar estudiantes',
          campos={'q': opcional(texto('Buscar por código, nombres o apellidos'))},
          devuelve={'estudiantes': lista('Estudiantes', FICHA_ESTUDIANTE)})
    def estudiantes(servicio, datos):
        return {'estudiantes': servicio.listar(datos.get('q', ''))}

    @ruta('POST', '/estudiantes', 'Registrar estudiante', campos=ESTUDIANTE, estado=201, devuelve=('id',), errores=(409,))
    def registrar_estudiante(servicio, datos):
        return {'id': servicio.registrar_estudiante(datos)}

    @ruta('GET', '/estudiantes/<int:id>', 'Consultar ficha del estudiante', errores=(404,),
          devuelve={'estudiante': FICHA_ESTUDIANTE})
    def ficha_estudiante(servicio, datos, id):
        return {'estudiante': servicio.buscar_por_id(id) or abort(404)}

    @ruta('PUT', '/estudiantes/<int:id>', 'Editar estudiante', campos=ESTUDIANTE, estado=204, errores=(404, 409))
    def editar_estudiante(servicio, datos, id):
        if not servicio.buscar_por_id(id):
            abort(404)
        servicio.actualizar(id, datos)

    @ruta('PUT', '/estudiantes/<int:id>/estado', 'Cambiar estado del estudiante', estado=204, errores=(404,),
          campos={'estado': texto('Estado', 'ACTIVO', 'INACTIVO')})
    def estado_estudiante(servicio, datos, id):
        if not servicio.cambiar_estado(id, datos['estado']):
            abort(404)

    @ruta('PUT', '/estudiantes/<int:id>/cuenta', 'Vincular cuenta de estudiante', estado=204, errores=(409,),
          campos={'usuario': texto('Usuario')},
          descripcion='Vincula una cuenta activa con rol ESTUDIANTE a una ficha que aún no tiene cuenta.')
    def vincular_estudiante(servicio, datos, id):
        servicio.vincular_cuenta(id, datos['usuario'])

    @ruta('GET', '/estudiantes/<int:id>/asignaciones', 'Consultar asignaciones', errores=(404,),
          devuelve={'areas': lista('Historial de áreas', PERIODO), 'grupos': lista('Historial de grupos', PERIODO),
                    'opciones_areas': lista('Áreas activas', OPCION), 'opciones_grupos': lista('Grupos activos', OPCION)})
    def asignaciones(servicio, datos, id):
        if not servicio.buscar_por_id(id):
            abort(404)
        return dict(zip(('areas','grupos','opciones_areas','opciones_grupos'), servicio.consultar_asignaciones(id), strict=True))

    @ruta('POST', '/estudiantes/<int:id>/asignaciones', 'Asignar grupo y área', estado=204,
          descripcion='El estudiante, área, grupo y ciclo deben estar activos. La fecha máxima es hoy. '
                      'Si cambia una asignación vigente, la fecha debe ser posterior al inicio del período vigente.',
          campos={'grupo': numero('Grupo'), 'area': numero('Área'), 'fecha': texto('Fecha', formato='date')})
    def asignar_estudiante(servicio, datos, id):
        servicio.cambiar_asignacion(id, datos['grupo'], datos['area'], datos['fecha'])

    @ruta('GET', '/catalogos', 'Consultar organización académica', 'organizacion', devuelve={'catalogos': CATALOGOS})
    def catalogos(servicio, datos):
        return {'catalogos': servicio.listar()}

    @ruta('POST', '/catalogos', 'Crear elemento de catálogo', 'organizacion', campos=CATALOGO, estado=204, errores=(409,),
          descripcion='Para una materia o un grupo, el eje o el ciclo de referencia debe estar activo.')
    def crear_catalogo(servicio, datos):
        servicio.crear(datos['tipo'], datos)

    @ruta('PUT', '/catalogos/<int:id>', 'Editar elemento de catálogo', 'organizacion', campos=CATALOGO, estado=204,
          errores=(409,), descripcion='Una materia conserva su eje y un grupo conserva su ciclo. '
                                      'Se pueden editar los ciclos activos e inactivos.')
    def editar_catalogo(servicio, datos, id):
        servicio.editar(datos['tipo'], dict(datos, id=id))

    @ruta('PUT', '/catalogos/<int:id>/estado', 'Cambiar estado en catálogo', 'organizacion', estado=204,
          descripcion='FINALIZADO se aplica únicamente a ciclos. Un ciclo finalizado no se puede reactivar.',
          campos={'tipo': CATALOGO['tipo'], 'estado': texto('Estado', 'ACTIVO', 'INACTIVO', 'FINALIZADO')})
    def estado_catalogo(servicio, datos, id):
        servicio.cambiar_estado(datos['tipo'], dict(datos, id=id))

    @ruta('PUT', '/asignaciones-docentes', 'Asignar o retirar materia de docente', 'organizacion', estado=204,
          campos={'docente': numero('Docente'), 'materia': numero('Materia'), 'accion': texto('Acción', 'asignar', 'desasignar')})
    def asignar_docente(servicio, datos):
        servicio.asignar(datos, activo=datos['accion'] == 'asignar')
