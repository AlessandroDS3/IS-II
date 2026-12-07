from flask import abort, g

from compartido.web.api_rest import numero, opcional
from publicacion_ranking.presentacion.exportacion import MIME_XLSX, respuesta_csv, respuesta_xlsx
from publicacion_ranking.presentacion.rutas_publicacion import (CLAVES_DIRECTOR, CLAVES_RANKING, ENCABEZADOS_DIRECTOR,
                                                               ENCABEZADOS_RANKING)

MODULO = 'Publicación y ranking'
CICLO = {'ciclo': opcional(numero('Ciclo'))}


def registrar(api):
    def ruta(metodo, url, titulo, servicio='publicacion', **opciones):
        return api.operacion(MODULO, metodo, url, titulo, servicio, **opciones)

    @ruta('GET', '/ranking', 'Consultar ranking publicado', campos={'examen': opcional(numero('Examen'))}, devuelve=('ranking','examenes'))
    def ranking(servicio, datos):
        return {'ranking': servicio.ranking(datos.get('examen', 0)), 'examenes': servicio.examenes()}

    @ruta('POST', '/examenes/<int:id>/publicacion', 'Publicar resultados', estado=204)
    def publicar(servicio, datos, id):
        servicio.publicar(id, g.cuenta['id'])

    @ruta('GET', '/examenes/<int:id>/ranking.csv', 'Descargar ranking en CSV', descarga='text/csv')
    def ranking_csv(servicio, datos, id):
        return respuesta_csv(ENCABEZADOS_RANKING, servicio.ranking(id), CLAVES_RANKING, f'ranking_{id}.csv')

    @ruta('GET', '/examenes/<int:id>/ranking.xlsx', 'Descargar ranking en Excel', descarga=MIME_XLSX)
    def ranking_excel(servicio, datos, id):
        return respuesta_xlsx('Ranking', ENCABEZADOS_RANKING, servicio.ranking(id), CLAVES_RANKING, f'ranking_{id}.xlsx')

    @ruta('GET', '/direccion/estadisticas', 'Consultar estadísticas institucionales', rol='DIRECTOR', campos=CICLO, devuelve=('ciclos','filas','resumen'))
    def estadisticas_direccion(servicio, datos):
        return servicio.estadisticas_director(datos.get('ciclo', 0))

    @ruta('GET', '/direccion/reporte.csv', 'Descargar informe institucional', rol='DIRECTOR', campos=CICLO, descarga='text/csv')
    def direccion_csv(servicio, datos):
        return respuesta_csv(ENCABEZADOS_DIRECTOR, servicio.estadisticas_director(datos.get('ciclo',0)).filas, CLAVES_DIRECTOR, 'direccion.csv')

    @ruta('GET', '/mis-resultados', 'Consultar mis resultados publicados', 'resultados_estudiante', rol='ESTUDIANTE', devuelve=('resultados',))
    def mis_resultados(servicio, datos):
        return {'resultados': servicio.mis_resultados(g.cuenta['id'])}

    @ruta('GET', '/mis-resultados/<int:id>', 'Consultar mi resultado', 'resultados_estudiante', rol='ESTUDIANTE',
          devuelve=('resultado','materias','detalle'))
    def mi_resultado(servicio, datos, id):
        usuario = g.cuenta['id']
        resultado = servicio.mi_resultado(usuario, id) or abort(404)
        return {'resultado': resultado, 'materias': servicio.materias(usuario, id), 'detalle': servicio.detalle(usuario, id)}
