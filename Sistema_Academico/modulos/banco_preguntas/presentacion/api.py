"""API REST del módulo Banco de Preguntas: revisión del coordinador y autoría del docente."""
from flask import g, request

from compartido.presentacion.api_json import caso_de_uso, crear_blueprint, cuerpo_json, entero, no_encontrado, ok, requiere_servicio
from modulos.identidad_acceso.contrato import Rol, requiere_autenticacion


def crear_api(servicios):
    api = crear_blueprint('banco_preguntas')
    preguntas = servicios.preguntas
    autoria = servicios.autoria

    @api.get('/preguntas')
    @requiere_autenticacion(Rol.COORDINADOR)
    @requiere_servicio(preguntas)
    @caso_de_uso
    def consultar_banco():
        filas, materias, areas, ejes = preguntas.consultar_banco(request.args.to_dict())
        return ok({'preguntas': filas, 'materias': materias, 'areas': areas, 'ejes': ejes})

    @api.post('/preguntas/<int:id_pregunta>/revision')
    @requiere_autenticacion(Rol.COORDINADOR)
    @requiere_servicio(preguntas)
    @caso_de_uso
    def revisar_pregunta(id_pregunta):
        datos = cuerpo_json()
        preguntas.revisar_pregunta(id_pregunta, entero(datos.get('version'), 'version'), datos.get('accion'),
                                   datos.get('observacion', ''), g.usuario['uid'])
        return ok({'id': id_pregunta, 'accion': datos.get('accion')})

    @api.get('/docente/preguntas')
    @requiere_autenticacion(Rol.DOCENTE)
    @requiere_servicio(autoria)
    @caso_de_uso
    def mis_preguntas():
        return ok(autoria.preguntas(g.usuario['uid'], request.args))

    @api.get('/docente/preguntas/<int:id_pregunta>')
    @requiere_autenticacion(Rol.DOCENTE)
    @requiere_servicio(autoria)
    @caso_de_uso
    def mi_pregunta(id_pregunta):
        pregunta = autoria.obtener(g.usuario['uid'], id_pregunta, request.args.get('version', type=int))
        return ok(pregunta) if pregunta else no_encontrado('Pregunta')

    @api.get('/docente/estadisticas')
    @requiere_autenticacion(Rol.DOCENTE)
    @requiere_servicio(autoria)
    @caso_de_uso
    def estadisticas():
        return ok(autoria.estadisticas(g.usuario['uid']))

    return api
