"""Composición de la capa web: registra el menú del examen y las rutas de cada módulo.

Es parte de la raíz de composición (junto con app.py), por eso puede conocer a todos los módulos.
"""
from banco_preguntas.presentacion import rutas_banco_preguntas
from banco_preguntas.presentacion import api_rest as api_banco
from compartido.web.api_rest import ApiRest
from diseno_evaluaciones.presentacion import api_rest as api_diseno
from evaluacion.presentacion import api_rest as api_evaluacion
from identidad_acceso.presentacion import api_rest as api_identidad
from organizacion_academica.presentacion import api_rest as api_organizacion
from publicacion_ranking.presentacion import api_rest as api_publicacion
from diseno_evaluaciones.presentacion import rutas_diseno
from diseno_evaluaciones.presentacion.contexto_examen import registrar_contexto_examen
from evaluacion.presentacion import rutas_evaluacion
from identidad_acceso.presentacion import rutas_identidad
from identidad_acceso.presentacion.proteccion import crear_proteger
from organizacion_academica.presentacion import rutas_organizacion
from publicacion_ranking.presentacion import rutas_publicacion

MODULOS_DE_RUTAS = (rutas_identidad, rutas_organizacion, rutas_banco_preguntas, rutas_diseno, rutas_evaluacion, rutas_publicacion)


def registrar_api(app, servicios):
    api = ApiRest(app, servicios, lambda rol: api_identidad.autenticar(servicios.acceso, rol))
    for modulo in (api_identidad, api_organizacion, api_banco, api_diseno, api_evaluacion, api_publicacion):
        modulo.registrar(api)
    app.register_blueprint(api.bp)
    return api.bp


def registrar_rutas(app, servicios):
    """Registra el menú contextual del examen y las rutas de todos los módulos."""
    registrar_contexto_examen(app, servicios)
    proteger = crear_proteger(app, servicios.acceso)
    for modulo in MODULOS_DE_RUTAS:
        modulo.registrar(app, proteger, servicios)
