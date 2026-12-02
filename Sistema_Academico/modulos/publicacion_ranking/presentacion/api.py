"""API REST del módulo Publicación y Ranking: publicación, ranking, estadísticas y resultados del estudiante."""
from flask import g, request

from compartido.presentacion.api_json import caso_de_uso, crear_blueprint, no_encontrado, ok, requiere_servicio
from modulos.identidad_acceso.contrato import Rol, requiere_autenticacion


def crear_api(servicios):
    api = crear_blueprint('publicacion_ranking')
    publicacion = servicios.publicacion
    resultados = servicios.resultados_estudiante

    @api.get('/examenes')
    @requiere_autenticacion(Rol.COORDINADOR)
    @requiere_servicio(publicacion)
    @caso_de_uso
    def examenes():
        return ok(publicacion.examenes())

    @api.post('/examenes/<int:id_examen>/publicacion')
    @requiere_autenticacion(Rol.COORDINADOR)
    @requiere_servicio(publicacion)
    @caso_de_uso
    def publicar(id_examen):
        publicacion.publicar(id_examen, g.usuario['uid'])
        return ok({'mensaje': 'Resultados publicados.', 'examen': id_examen}, 201)

    @api.get('/examenes/<int:id_examen>/ranking')
    @requiere_autenticacion(Rol.COORDINADOR)
    @requiere_servicio(publicacion)
    @caso_de_uso
    def ranking(id_examen):
        return ok(publicacion.ranking(id_examen))

    @api.get('/director/estadisticas')
    @requiere_autenticacion(Rol.DIRECTOR)
    @requiere_servicio(publicacion)
    @caso_de_uso
    def estadisticas():
        return ok(publicacion.estadisticas_director(request.args.get('ciclo', default=0, type=int)))

    @api.get('/estudiante/resultados')
    @requiere_autenticacion(Rol.ESTUDIANTE)
    @requiere_servicio(resultados)
    @caso_de_uso
    def mis_resultados():
        return ok(resultados.mis_resultados(g.usuario['uid']))

    @api.get('/estudiante/resultados/<int:id_resultado>')
    @requiere_autenticacion(Rol.ESTUDIANTE)
    @requiere_servicio(resultados)
    @caso_de_uso
    def mi_resultado(id_resultado):
        usuario = g.usuario['uid']
        resultado = resultados.mi_resultado(usuario, id_resultado)
        if not resultado:
            return no_encontrado('Resultado')
        return ok({'resultado': resultado, 'materias': resultados.materias(usuario, id_resultado),
                   'detalle': resultados.detalle(usuario, id_resultado)})

    return api
