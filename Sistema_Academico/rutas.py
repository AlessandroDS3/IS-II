"""Composición de la capa web: registra el menú del examen y las rutas de cada módulo.

Es parte de la raíz de composición (junto con app.py), por eso puede conocer a todos los módulos.
"""
from banco_preguntas.presentacion import rutas_banco_preguntas
from diseno_evaluaciones.presentacion import rutas_diseno
from diseno_evaluaciones.presentacion.contexto_examen import registrar_contexto_examen
from evaluacion.presentacion import rutas_evaluacion
from identidad_acceso.presentacion import rutas_identidad
from identidad_acceso.presentacion.proteccion import crear_proteger
from organizacion_academica.presentacion import rutas_organizacion
from publicacion_ranking.presentacion import rutas_publicacion

MODULOS_DE_RUTAS = (rutas_identidad, rutas_organizacion, rutas_banco_preguntas, rutas_diseno, rutas_evaluacion, rutas_publicacion)


def registrar_rutas(app, servicios):
    """Registra el menú contextual del examen y las rutas de todos los módulos."""
    registrar_contexto_examen(app, servicios)
    proteger = crear_proteger(app, servicios.acceso)
    for modulo in MODULOS_DE_RUTAS:
        modulo.registrar(app, proteger, servicios)
