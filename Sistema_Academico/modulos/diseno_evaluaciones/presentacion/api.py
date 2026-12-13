"""API REST del módulo Diseño de Evaluaciones: simulacros, exámenes y su configuración."""
from flask import g

from compartido.presentacion.api_json import caso_de_uso, crear_blueprint, cuerpo_json, no_encontrado, ok, requiere_servicio
from modulos.identidad_acceso.contrato import Rol, requiere_autenticacion

COORDINADOR = Rol.COORDINADOR


def crear_api(servicios):
    api = crear_blueprint('diseno_evaluaciones')
    simulacros = servicios.simulacros
    diseno = servicios.diseno

    @api.get('/simulacros')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(simulacros)
    @caso_de_uso
    def listar_simulacros():
        sims, examenes, ciclos, areas = simulacros.listar()
        return ok({'simulacros': sims, 'examenes': examenes, 'ciclos': ciclos, 'areas': areas})

    @api.post('/simulacros')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(simulacros)
    @caso_de_uso
    def crear_simulacro():
        datos = cuerpo_json()
        simulacros.crear_simulacro(datos, g.usuario['uid'])
        return ok({'mensaje': 'Simulacro registrado.', 'nombre': datos.get('nombre')}, 201)

    @api.post('/examenes')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(simulacros)
    @caso_de_uso
    def crear_examen():
        datos = cuerpo_json()
        simulacros.crear_examen(datos, g.usuario['uid'])
        return ok({'mensaje': 'Examen registrado.', 'nombre': datos.get('nombre')}, 201)

    @api.get('/examenes/<int:id_examen>/resumen')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(simulacros)
    @caso_de_uso
    def resumen_examen(id_examen):
        contexto = simulacros.contexto_examen(id_examen)
        if not contexto:
            return no_encontrado('Examen')
        resumen = simulacros.resumen_examen(id_examen)
        etapa, accion = simulacros.siguiente_etapa(contexto, resumen)
        return ok({'examen': contexto, 'resumen': resumen, 'siguiente_etapa': {'etapa': etapa, 'accion': accion}})

    @api.patch('/examenes/<int:id_examen>/preguntas')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(simulacros)
    @caso_de_uso
    def habilitar_preguntas(id_examen):
        accion = cuerpo_json().get('accion')
        simulacros.habilitar_preguntas(id_examen, accion)
        return ok({'id': id_examen, 'accion': accion})

    @api.get('/examenes/<int:id_examen>/configuracion')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(diseno)
    @caso_de_uso
    def configuracion(id_examen):
        consulta = diseno.consultar(id_examen)
        if not consulta.actual:
            return no_encontrado('Examen')
        return ok({'examen': consulta.actual, 'preguntas': consulta.preguntas, 'versiones': consulta.versiones,
                   'claves': consulta.claves, 'distribucion': diseno.distribucion(id_examen)})

    @api.post('/versiones/<int:id_version>/clave')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(diseno)
    @caso_de_uso
    def crear_clave(id_version):
        datos = cuerpo_json()
        respuestas = datos.get('respuestas')
        if not isinstance(respuestas, dict):
            raise ValueError('respuestas debe ser un objeto {"numero": "letra"}.')
        diseno.crear_clave(id_version, respuestas, datos.get('motivo'), g.usuario['uid'])
        return ok({'mensaje': 'Nueva revisión de clave confirmada.', 'version': id_version}, 201)

    return api
