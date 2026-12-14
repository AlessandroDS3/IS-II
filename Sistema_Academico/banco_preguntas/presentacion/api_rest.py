from pathlib import Path

from flask import abort, g
from werkzeug.datastructures import MultiDict

from banco_preguntas.aplicacion.autoria_preguntas_app_service import MAX_TEMA
from banco_preguntas.aplicacion.pregunta_app_service import ESTADOS_FILTRO
from banco_preguntas.dominio.contenido_docente import MAX_ALTERNATIVA, MAX_ENUNCIADO, MIN_ALTERNATIVAS
from compartido.web.api_rest import lista, numero, opcional, texto
from compartido.web.soporte_web import enviar_imagen_privada

MODULO = 'Banco de preguntas'
LETRAS = 'ABCDE'
FILTROS = {k: opcional(numero(k.capitalize())) for k in ('examen', 'materia', 'area', 'eje')}
FILTROS['estado'] = opcional(texto('Estado', *ESTADOS_FILTRO[1:]))
FORMULARIO = {'enunciado': {**texto('Enunciado'), 'maxLength': MAX_ENUNCIADO},
              'respuesta': {**texto('Alternativa correcta', *LETRAS),
                            'description': 'Letra de una alternativa que tenga texto.'},
              'accion': texto('Guardar o enviar', 'guardar', 'enviar'), 'areas': opcional(lista('Áreas', numero('Área'))),
              'tema_nuevo': opcional({**texto('Nuevo tema'), 'maxLength': MAX_TEMA})}
FORMULARIO.update({k: opcional(numero(k.capitalize())) for k in ('materia', 'tema', 'version', 'examen')})
FORMULARIO.update({'alternativa_' + l: opcional({**texto('Alternativa ' + l), 'maxLength': MAX_ALTERNATIVA})
                   for l in LETRAS})
FORMULARIO.update({'imagen_' + l: opcional(texto('Imagen ' + l, formato='binary')) for l in ('ENUNCIADO', *LETRAS)})
CONTENIDO = f'Incluye al menos {MIN_ALTERNATIVAS} alternativas con texto. Cada imagen JPG o PNG admite hasta 2 MB.'
IMAGENES = ('image/png', 'image/jpeg', 'application/octet-stream')
PREGUNTA = {'type': 'object', 'properties': {
    'id_pregunta': numero('ID de pregunta'), 'id_version': numero('ID de versión'),
    'estado': {**texto('Estado', *ESTADOS_FILTRO[1:], None), 'nullable': True},
    'enunciado': texto('Enunciado'),
    'respuesta_correcta': texto('Respuesta correcta', *LETRAS),
}}
PREGUNTA_DOCENTE = {'type': 'object', 'properties': {
    **PREGUNTA['properties'],
    'imagenes': lista('Imágenes asociadas', {'type': 'object', 'properties': {
        'id_imagen': numero('ID de imagen'), 'ubicacion': texto('Ubicación', 'ENUNCIADO', 'ALTERNATIVA'),
        'letra': {**texto('Alternativa', *LETRAS, None), 'nullable': True},
    }}),
    'areas': lista('IDs de área', numero('Área')),
    'alternativas': {'type': 'object', 'additionalProperties': {'type': 'string', 'nullable': True}},
}}


def registrar(api):
    def ruta(metodo, url, titulo, **opciones):
        return api.operacion(MODULO, metodo, url, titulo, 'autoria', rol='DOCENTE', **opciones)

    @api.operacion(MODULO, 'GET', '/preguntas', 'Consultar banco de preguntas', 'preguntas', campos=FILTROS,
                   devuelve={'preguntas': lista('Preguntas del banco', PREGUNTA),
                             'materias': lista('Materias', {'type': 'object'}),
                             'areas': lista('Áreas', {'type': 'object'}),
                             'ejes': lista('Ejes temáticos', {'type': 'object'})})
    def banco_preguntas(servicio, datos):
        return dict(zip(('preguntas', 'materias', 'areas', 'ejes'), servicio.consultar_banco(datos), strict=True))

    @api.operacion(MODULO, 'POST', '/preguntas/<int:id>/revisiones', 'Revisar pregunta', 'preguntas', estado=204,
                   descripcion='Revisa una pregunta pendiente en la versión indicada. Para devolverla, incluye una observación.',
                   campos={'version': numero('Versión'), 'accion': texto('Decisión', 'aprobar', 'devolver'),
                           'observacion': opcional(texto('Observación'))})
    def revisar_pregunta(servicio, datos, id):
        servicio.revisar_pregunta(id, datos['version'], datos['accion'], datos.get('observacion'), g.cuenta['id'])

    @ruta('GET', '/docente/preguntas', 'Consultar mis preguntas', campos={k:FILTROS[k] for k in ('estado','materia','examen')},
          devuelve=('preguntas','materias','temas','areas','examenes'))
    def mis_preguntas(servicio, datos):
        usuario = g.cuenta['id']
        materias, temas, areas = servicio.catalogos(usuario)
        return {'preguntas': servicio.preguntas(usuario, datos), 'materias': materias, 'temas': temas, 'areas': areas, 'examenes': servicio.examenes()}

    @ruta('GET', '/docente/preguntas/<int:id>', 'Consultar versión de mi pregunta', campos={'version': opcional(numero('Versión'))},
          devuelve={'pregunta': PREGUNTA_DOCENTE}, errores=(404,))
    def mi_pregunta(servicio, datos, id):
        return {'pregunta': servicio.obtener(g.cuenta['id'], id, datos.get('version')) or abort(404)}

    @ruta('POST', '/docente/temas', 'Registrar tema', estado=204,
          campos={'materia': numero('Materia'), 'nombre': {**texto('Nombre'), 'maxLength': MAX_TEMA}})
    def crear_tema(servicio, datos):
        servicio.crear_tema(g.cuenta['id'], datos['materia'], datos['nombre'])

    def guardar(servicio, datos, id=None):
        guardadas = {}
        try:
            for clave in ('ENUNCIADO', *LETRAS):
                archivo = datos.pop('imagen_' + clave, None)
                if archivo:
                    guardadas[clave] = api.servicios.imagenes_preguntas.guardar(archivo)
            return {'id': servicio.guardar(g.cuenta['id'], MultiDict(datos), guardadas, id)}
        except Exception:
            for ruta_archivo, _ in guardadas.values():
                Path(ruta_archivo).unlink(missing_ok=True)
            raise

    @ruta('POST', '/docente/preguntas', 'Redactar pregunta', campos={k: v for k, v in FORMULARIO.items() if k != 'version'},
          multipart=True, estado=201, devuelve=('id',),
          descripcion='Requiere una materia asignada, un examen abierto a preguntas y tema o tema_nuevo. '
                      f'Las áreas elegidas deben incluir la del examen. {CONTENIDO}')
    def redactar(servicio, datos):
        return guardar(servicio, datos)

    @ruta('PUT', '/docente/preguntas/<int:id>', 'Editar borrador', campos=FORMULARIO, multipart=True, devuelve=('id',),
          errores=(404, 409), descripcion=f'Incluye la versión vigente del borrador en version. {CONTENIDO}')
    def editar_borrador(servicio, datos, id):
        anterior = servicio.obtener(g.cuenta['id'], id) or abort(404)
        if anterior['estado'] != 'BORRADOR':
            abort(409, 'Solo se puede editar un borrador.')
        return guardar(servicio, datos, id)

    @ruta('GET', '/docente/estadisticas', 'Consultar mis estadísticas', devuelve=('estadisticas',))
    def estadisticas_docente(servicio, datos):
        return {'estadisticas': servicio.estadisticas(g.cuenta['id'])}

    @ruta('GET', '/docente/imagenes/<int:id>', 'Ver imagen de mi pregunta', descarga=IMAGENES, errores=(404,))
    def imagen_docente(servicio, datos, id):
        return enviar_imagen_privada(servicio.imagen(g.cuenta['id'], id), api.servicios.imagenes_preguntas.directorio)

    @api.operacion(MODULO, 'GET', '/preguntas/imagenes/<int:id>', 'Ver imagen de pregunta', 'autoria',
                   descarga=IMAGENES, errores=(404,))
    def imagen_pregunta(servicio, datos, id):
        return enviar_imagen_privada(servicio.imagen(g.cuenta['id'], id, True), api.servicios.imagenes_preguntas.directorio)
