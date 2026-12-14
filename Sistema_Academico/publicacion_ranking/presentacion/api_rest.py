from flask import abort, g

from compartido.web.api_rest import esquema_respuesta, lista, numero, opcional, texto
from publicacion_ranking.presentacion.exportacion import MIME_XLSX, respuesta_csv, respuesta_xlsx
from publicacion_ranking.presentacion.rutas_publicacion import (CLAVES_DIRECTOR, CLAVES_RANKING, ENCABEZADOS_DIRECTOR,
                                                               ENCABEZADOS_RANKING)

MODULO = 'Publicación y ranking'
CICLO = {'ciclo': opcional(numero('Ciclo'))}
RANKING = lista('Posiciones del ranking', {
    'type': 'object',
    'required': ['posicion', 'codigo_estudiante', 'estudiante', 'puntaje'],
    'properties': {
        'posicion': numero('Posición'), 'codigo_estudiante': texto('Código del estudiante'),
        'estudiante': texto('Estudiante'), 'puntaje': texto('Puntaje decimal'),
    },
})
RESULTADO_PUBLICADO = {
    'type': 'object',
    'required': ['id_resultado', 'examen', 'puntaje_obtenido'],
    'properties': {'id_resultado': numero('Resultado'), 'examen': texto('Examen'), 'puntaje_obtenido': texto('Puntaje decimal')},
}


def registrar(api):
    def ruta(metodo, url, titulo, servicio='publicacion', **opciones):
        return api.operacion(MODULO, metodo, url, titulo, servicio, **opciones)

    @ruta('GET', '/ranking', 'Consultar ranking publicado', campos={'examen': opcional(numero('Examen'))},
          descripcion='Ordena los resultados publicados por posición. Sin examen devuelve el catálogo de exámenes y el ranking vacío.',
          devuelve={'ranking': RANKING, 'examenes': esquema_respuesta('examenes')})
    def ranking(servicio, datos):
        return {'ranking': servicio.ranking(datos.get('examen', 0)), 'examenes': servicio.examenes()}

    @ruta('POST', '/examenes/<int:id>/publicacion', 'Publicar resultados', estado=204, errores=(409,),
          descripcion='Publica el ranking del examen. Requiere al menos una cartilla vigente, y todas las cartillas '
                      'vigentes deben estar validadas y tener un resultado revisado o publicado. '
                      'Devuelve 409 si alguna de estas condiciones queda pendiente.')
    def publicar(servicio, datos, id):
        servicio.publicar(id, g.cuenta['id'])

    @ruta('GET', '/examenes/<int:id>/ranking.csv', 'Descargar ranking en CSV', descarga='text/csv',
          descripcion='Devuelve el ranking en UTF-8 como archivo adjunto `ranking_{id}.csv`.')
    def ranking_csv(servicio, datos, id):
        return respuesta_csv(ENCABEZADOS_RANKING, servicio.ranking(id), CLAVES_RANKING, f'ranking_{id}.csv')

    @ruta('GET', '/examenes/<int:id>/ranking.xlsx', 'Descargar ranking en Excel', descarga=MIME_XLSX,
          descripcion='Devuelve el ranking como archivo adjunto `ranking_{id}.xlsx`.')
    def ranking_excel(servicio, datos, id):
        return respuesta_xlsx('Ranking', ENCABEZADOS_RANKING, servicio.ranking(id), CLAVES_RANKING, f'ranking_{id}.xlsx')

    @ruta('GET', '/direccion/estadisticas', 'Consultar estadísticas institucionales', rol='DIRECTOR', campos=CICLO,
          descripcion='Incluye resultados publicados de todos los ciclos si se omite el filtro por ciclo.',
          devuelve={
              'ciclos': esquema_respuesta('ciclos'), 'filas': esquema_respuesta('filas'),
              'resumen': {
                  'type': 'object',
                  'required': ['estudiantes', 'promedio', 'maximo', 'minimo'],
                  'properties': {'estudiantes': {'type': 'integer', 'minimum': 0},
                                 **{clave: {'type': 'string', 'nullable': True} for clave in ('promedio', 'maximo', 'minimo')}},
              },
          })
    def estadisticas_direccion(servicio, datos):
        return servicio.estadisticas_director(datos.get('ciclo', 0))

    @ruta('GET', '/direccion/reporte.csv', 'Descargar informe institucional', rol='DIRECTOR', campos=CICLO, descarga='text/csv',
          descripcion='Devuelve el informe de resultados publicados en UTF-8 como archivo adjunto `direccion.csv`.')
    def direccion_csv(servicio, datos):
        return respuesta_csv(ENCABEZADOS_DIRECTOR, servicio.estadisticas_director(datos.get('ciclo',0)).filas, CLAVES_DIRECTOR, 'direccion.csv')

    @ruta('GET', '/mis-resultados', 'Consultar mis resultados publicados', 'resultados_estudiante', rol='ESTUDIANTE',
          descripcion='Devuelve únicamente los resultados publicados del estudiante autenticado.',
          devuelve={'resultados': lista('Resultados publicados', RESULTADO_PUBLICADO)})
    def mis_resultados(servicio, datos):
        return {'resultados': servicio.mis_resultados(g.cuenta['id'])}

    @ruta('GET', '/mis-resultados/<int:id>', 'Consultar mi resultado', 'resultados_estudiante', rol='ESTUDIANTE',
          descripcion='Devuelve 404 si el resultado no está publicado para el estudiante autenticado.', errores=(404,),
          devuelve={'resultado': RESULTADO_PUBLICADO, 'materias': esquema_respuesta('materias'), 'detalle': esquema_respuesta('detalle')})
    def mi_resultado(servicio, datos, id):
        usuario = g.cuenta['id']
        resultado = servicio.mi_resultado(usuario, id) or abort(404)
        return {'resultado': resultado, 'materias': servicio.materias(usuario, id), 'detalle': servicio.detalle(usuario, id)}
