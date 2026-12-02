"""Registro de las interfaces web de los módulos y del menú contextual del examen (núcleo compartido).

No conoce los módulos concretos: recibe la lista desde la raíz de composición (app.py).
"""
from flask import abort, request, session

from compartido.presentacion.soporte_web import ETAPAS_EXAMEN, crear_proteger
from modulos.identidad_acceso.contrato import Rol, puede_acceder

# Páginas de detalle que se muestran dentro de la etapa indicada del espacio del examen.
ETAPA_DE_DETALLE = {'detalle_resultado_coordinador': 'resultados_coordinador', 'detalle_carga': 'cartillas'}


def _registrar_contexto_examen(app, servicios):
    simulacros = servicios.simulacros
    cartillas = servicios.cartillas

    def examen_de_la_peticion():
        if request.endpoint == 'detalle_carga' and cartillas:
            entrada = cartillas.obtener(request.view_args['id'])
            return entrada['examen_id'] if entrada else 0
        return request.values.get('examen', type=int)

    @app.context_processor
    def contexto_navegacion():
        etapa = ETAPA_DE_DETALLE.get(request.endpoint, request.endpoint)
        if (etapa not in ETAPAS_EXAMEN or request.endpoint == 'espacio_examen'
                or not simulacros or not session.get('usuario')
                or not puede_acceder(session.get('roles', []), Rol.COORDINADOR)):
            return {}
        examen = examen_de_la_peticion()
        if not examen:
            return {}
        contexto = simulacros.contexto_examen(examen)
        if not contexto:
            abort(404)
        return {'contexto_examen': contexto, 'etapas_examen': ETAPAS_EXAMEN, 'etapa_examen': etapa}


def registrar_rutas(app, servicios, modulos):
    """Registra el menú contextual del examen y la interfaz de cada módulo."""
    _registrar_contexto_examen(app, servicios)
    proteger = crear_proteger(app, servicios.acceso)
    for modulo in modulos:
        modulo.registrar(app, proteger, servicios)
