from flask import abort, g

from compartido.web.api_rest import esquema_respuesta, lista, mapa, numero, opcional, texto
from diseno_evaluaciones.aplicacion.diseno_examen_app_service import (
    MAX_BYTES_CSV_CLAVE, MAX_DECIMALES, respuestas_desde_csv,
)
from diseno_evaluaciones.dominio.examen import CODIGOS_VERSION

MODULO = 'Diseño de evaluaciones'
AREAS = {**lista('Áreas', numero('Área')), 'uniqueItems': True}
NOMBRE_FECHA = {'nombre': texto('Nombre'), 'fecha': texto('Fecha programada', formato='date')}
CONTEXTO_EXAMEN = {
    'type': 'object',
    'required': ['id_simulacro', 'id_examen', 'id_area'],
    'properties': {'id_simulacro': numero('Simulacro'), 'id_examen': numero('Examen'), 'id_area': numero('Área')},
}
CONFIGURACION = {
    'type': 'object',
    'required': ['actual', 'versiones'],
    'properties': {
        'actual': {
            'type': 'object',
            'required': ['id_examen', 'estado'],
            'properties': {'id_examen': numero('Examen'), 'estado': texto('Estado del examen')},
        },
        'versiones': lista('Versiones del examen', {
            'type': 'object',
            'required': ['id_version', 'codigo_version'],
            'properties': {'id_version': numero('Versión'), 'codigo_version': texto('Código', *CODIGOS_VERSION)},
        }),
    },
}


def registrar(api):
    def ruta(metodo, url, titulo, servicio='simulacros', **opciones):
        return api.operacion(MODULO, metodo, url, titulo, servicio, **opciones)

    @ruta('GET', '/simulacros', 'Consultar simulacros', devuelve=('simulacros','examenes','ciclos','areas'))
    def simulacros(servicio, datos):
        return dict(zip(('simulacros','examenes','ciclos','areas'), servicio.listar(), strict=True))

    @ruta('POST', '/simulacros', 'Programar simulacro', estado=201, devuelve=('id',),
          descripcion='Crea el simulacro y un examen por cada área activa indicada. Devuelve el identificador del simulacro.',
          campos={**NOMBRE_FECHA, 'ciclo': numero('Ciclo'), 'areas': AREAS})
    def crear_simulacro(servicio, datos):
        return {'id': servicio.crear_simulacro(datos, g.cuenta['id'])}

    @ruta('POST', '/simulacros/<int:id>/areas', 'Agregar áreas al simulacro', estado=204, campos={'areas': AREAS},
          descripcion='Agrega un examen por cada área activa que todavía no pertenece al simulacro abierto.')
    def agregar_areas(servicio, datos, id):
        servicio.agregar_areas(id, datos['areas'], g.cuenta['id'])

    @ruta('GET', '/simulacros/<int:id>', 'Consultar avance del simulacro', campos={'examen': opcional(numero('Examen'))},
          devuelve={'contexto': CONTEXTO_EXAMEN, 'resumen': esquema_respuesta('resumen'), 'siguiente': texto('Siguiente etapa')},
          descripcion='Sin el parámetro examen se consulta el primer examen del simulacro por identificador. '
                      'Devuelve 404 si el simulacro no tiene exámenes o si el examen indicado no le pertenece.', errores=(404,))
    def avance_simulacro(servicio, datos, id):
        contexto = servicio.abrir_aplicacion(id, datos.get('examen', 0)) or abort(404)
        resumen = servicio.resumen_examen(contexto['id_examen'])
        return {'contexto': contexto, 'resumen': resumen, 'siguiente': servicio.siguiente_etapa(contexto, resumen)[1]}

    @ruta('POST', '/examenes', 'Crear examen por área', estado=204, campos={**NOMBRE_FECHA, 'area': numero('Área'), 'simulacro': numero('Simulacro')})
    def crear_examen(servicio, datos):
        servicio.crear_examen(datos, g.cuenta['id'])

    @ruta('PUT', '/examenes/<int:id>/recepcion', 'Abrir o cerrar recepción de preguntas', estado=204,
          campos={'accion': texto('Recepción', 'habilitar', 'cerrar')})
    def recepcion(servicio, datos, id):
        servicio.habilitar_preguntas(id, datos['accion'])

    @ruta('GET', '/examenes/<int:id>/configuracion', 'Consultar configuración del examen', 'diseno', errores=(404,),
          devuelve={'configuracion': CONFIGURACION, 'distribucion': esquema_respuesta('distribucion')})
    def configuracion(servicio, datos, id):
        configuracion = servicio.consultar(id)
        if not configuracion.actual:
            abort(404)
        return {'configuracion': configuracion, 'distribucion': servicio.distribucion(id)}

    @ruta('PUT', '/examenes/<int:id>/configuracion', 'Configurar examen', 'diseno', estado=204,
          descripcion='Configura preguntas y versiones para aprobar el examen. Envía los puntajes por ID de materia '
                      'como cadenas decimales positivas y la penalización como cadena decimal igual o menor que cero. '
                      f'Usa hasta {MAX_DECIMALES} decimales. La penalización predeterminada es cero.',
          campos={'preguntas': lista('Versiones de preguntas', numero('Versión de pregunta')), 'puntajes': mapa('Puntaje por ID de materia'),
                  'versiones': lista('Versiones', texto('Versión', *CODIGOS_VERSION)), 'penalizacion': opcional(texto('Penalización'))})
    def configurar(servicio, datos, id):
        servicio.configurar(id, datos['preguntas'], datos.get('puntajes', {}), datos['versiones'], datos.get('penalizacion'), g.cuenta['id'])

    @ruta('POST', '/versiones/<int:id>/claves', 'Registrar clave', 'diseno', estado=204,
          descripcion='Registra una revisión con su motivo. Incluye la respuesta A–E de cada número de pregunta de la versión.',
          campos={'respuestas': mapa('Letra por número de pregunta'), 'motivo': texto('Motivo')})
    def clave(servicio, datos, id):
        servicio.crear_clave(id, datos['respuestas'], datos['motivo'], g.cuenta['id'])

    @ruta('POST', '/versiones/<int:id>/claves/csv', 'Importar clave desde CSV', 'diseno', estado=204, multipart=True,
          descripcion=f'Adjunta un CSV UTF-8 de hasta {MAX_BYTES_CSV_CLAVE} bytes. '
                      'Cada fila de respuestas contiene dos columnas con el número de pregunta y una letra A–E. '
                      'Los números deben ser únicos y cubrir la versión completa. '
                      'El encabezado es opcional y su primera columna puede decir `pregunta` o `numero`.',
          campos={'archivo': texto('Archivo CSV', formato='binary'), 'motivo': texto('Motivo')})
    def clave_csv(servicio, datos, id):
        servicio.crear_clave(id, respuestas_desde_csv(datos['archivo'].read(MAX_BYTES_CSV_CLAVE + 1)), datos['motivo'], g.cuenta['id'])
