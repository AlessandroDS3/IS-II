"""API REST del módulo Evaluación: cargas de cartillas, lecturas OMR, validación y cálculo de resultados."""
from flask import g, request

from compartido.presentacion.api_json import caso_de_uso, crear_blueprint, cuerpo_json, no_encontrado, ok, requiere_servicio
from modulos.identidad_acceso.contrato import Rol, requiere_autenticacion

COORDINADOR = Rol.COORDINADOR
TAMANO_PAGINA = 200


def crear_api(servicios):
    api = crear_blueprint('evaluacion')
    cartillas = servicios.cartillas
    revision = servicios.revision_lecturas
    calculo = servicios.calculo

    @api.get('/examenes/<int:id_examen>/cargas')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(cartillas)
    @caso_de_uso
    def listar_cargas(id_examen):
        pagina = max(1, request.args.get('pagina', default=1, type=int) or 1)
        filas = cartillas.listar(id_examen, pagina, request.args.get('estado', ''))
        cargas = []
        for fila in filas[:TAMANO_PAGINA]:
            entrada = dict(fila)
            entrada['lectura'] = cartillas.lectura(entrada)
            entrada.pop('lectura_json', None)
            cargas.append(entrada)
        return ok({'examen': id_examen, 'pagina': pagina, 'hay_siguiente': len(filas) > TAMANO_PAGINA,
                   'resumen': cartillas.resumen(id_examen), 'cargas': cargas})

    @api.get('/cargas/<int:id_carga>')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(cartillas)
    @caso_de_uso
    def obtener_carga(id_carga):
        entrada = cartillas.obtener(id_carga)
        if not entrada:
            return no_encontrado('Carga')
        detalle = dict(entrada)
        detalle['lectura'] = cartillas.lectura(detalle)
        detalle.pop('lectura_json', None)
        detalle.pop('ruta_imagen', None)  # la imagen es un dato privado: no se expone su ruta
        detalle['historial'] = cartillas.historial(id_carga)
        return ok(detalle)

    @api.get('/examenes/<int:id_examen>/lecturas')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(revision)
    @caso_de_uso
    def lecturas(id_examen):
        return ok({'lecturas': revision.lecturas(id_examen), 'historial': revision.historial_lecturas(id_examen)})

    @api.post('/respuestas/<int:id_respuesta>/correccion')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(revision)
    @caso_de_uso
    def corregir(id_respuesta):
        datos = cuerpo_json()
        revision.corregir(id_respuesta, datos.get('resolucion'), datos.get('marca'), datos.get('motivo'), g.usuario['uid'])
        return ok({'mensaje': 'Corrección guardada conservando la lectura original.', 'respuesta': id_respuesta}, 201)

    @api.post('/cartillas/<int:id_cartilla>/validacion')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(revision)
    @caso_de_uso
    def validar(id_cartilla):
        revision.validar_cartilla(id_cartilla)
        return ok({'mensaje': 'Cartilla validada.', 'cartilla': id_cartilla})

    @api.post('/examenes/<int:id_examen>/calculo')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(calculo)
    @caso_de_uso
    def calcular(id_examen):
        cantidad = calculo.calcular_resultados(id_examen, g.usuario['uid'])
        return ok({'examen': id_examen, 'resultados_calculados': cantidad})

    @api.get('/examenes/<int:id_examen>/resultados')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(revision)
    @caso_de_uso
    def resultados(id_examen):
        return ok(revision.resultados(id_examen))

    @api.get('/examenes/<int:id_examen>/resultados/<int:id_resultado>')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(revision)
    @caso_de_uso
    def resultado(id_examen, id_resultado):
        encontrado = revision.resultado(id_examen, id_resultado)
        if not encontrado:
            return no_encontrado('Resultado')
        return ok({'resultado': encontrado, 'detalle': revision.detalle_coordinador(id_resultado)})

    @api.post('/resultados/<int:id_resultado>/revision')
    @requiere_autenticacion(COORDINADOR)
    @requiere_servicio(revision)
    @caso_de_uso
    def revisar(id_resultado):
        revision.revisar_resultado(id_resultado, g.usuario['uid'])
        return ok({'mensaje': 'Resultado marcado como revisado.', 'resultado': id_resultado})

    return api
