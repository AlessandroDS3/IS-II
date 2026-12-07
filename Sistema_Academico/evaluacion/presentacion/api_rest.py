from pathlib import Path

from flask import abort, current_app, g

from compartido.web.api_rest import lista, numero, opcional, texto
from compartido.web.soporte_web import enviar_imagen_privada
from evaluacion.aplicacion.revision_lecturas_app_service import RESOLUCIONES
from evaluacion.dominio.identificacion_cartilla import decodificar_lectura

MODULO = 'Evaluación'
EXAMEN = {'examen': opcional(numero('Examen'))}
MOTIVO = {'motivo': texto('Motivo')}
IMAGEN = texto('Imagen de reemplazo', formato='binary')
TAMANO_PAGINA = 200


def registrar(api):
    def ruta(metodo, url, titulo, servicio='cartillas', **opciones):
        return api.operacion(MODULO, metodo, url, titulo, servicio, **opciones)

    @ruta('GET', '/pendientes', 'Consultar pendientes de evaluación', 'panel', devuelve=('pendientes',))
    def pendientes(servicio, datos):
        return {'pendientes': servicio.consultar_pendientes()}

    @ruta('GET', '/cargas', 'Consultar cargas de cartillas',
          campos={**EXAMEN, 'pagina': opcional(numero('Página')), 'estado': opcional(texto('Estado de carga'))},
          devuelve=('examenes','entradas','resumen','estudiantes','versiones','hay_siguiente'))
    def cargas(servicio, datos):
        examen = datos.get('examen')
        examenes = servicio.examenes()
        filas = servicio.listar(examen, datos.get('pagina', 1), datos.get('estado','')) if examen else []
        estudiantes, versiones = servicio.opciones_identificacion(examen) if examen else ([], [])
        area = next((e['area'] for e in examenes if e['id_examen'] == examen), '')
        entradas = []
        for fila in filas[:TAMANO_PAGINA]:
            entrada = dict(fila)
            entrada['lectura'] = decodificar_lectura(entrada['lectura_json'])
            entrada['identificacion'] = servicio.identificar_para_vista(entrada, estudiantes, versiones, area)
            entrada.pop('lectura_json')
            entradas.append(entrada)
        return {'examenes': examenes, 'entradas': entradas, 'resumen': servicio.resumen(examen) if examen else {},
                'estudiantes': estudiantes, 'versiones': versiones, 'hay_siguiente': len(filas) > TAMANO_PAGINA}

    @ruta('POST', '/cargas', 'Importar cartillas', multipart=True, estado=201, devuelve=('creadas',),
          campos={'examen': numero('Examen'), 'archivos': lista('Cartillas en imagen o PDF', texto('Cartilla', formato='binary'))})
    def importar_cartillas(servicio, datos):
        archivos = [(Path(a.filename.replace('\\', '/')).name, a.read(servicio.preparador.MAX_BYTES + 1)) for a in datos['archivos']]
        return {'creadas': servicio.importar_lote(datos['examen'], archivos, g.cuenta['id'])}

    @ruta('GET', '/cargas/<int:id>', 'Consultar detalle de carga', devuelve=('entrada','historial'))
    def detalle_carga(servicio, datos, id):
        entrada = servicio.obtener(id) or abort(404)
        campos = ('id','examen_id','nombre_archivo','pagina','estado','creada_en','estudiante_id','version_id',
                  'cartilla_id','error_texto','motivo_descarte')
        return {'entrada': {k: entrada.get(k) for k in campos}, 'historial': servicio.historial(id)}

    @ruta('GET', '/cargas/<int:id>/imagen', 'Descargar imagen de carga', campos={'historial': opcional(numero('Revisión histórica'))},
          descarga='application/octet-stream')
    def imagen_carga(servicio, datos, id):
        entrada = (servicio.archivo_anterior(id, datos['historial']) if 'historial' in datos else servicio.obtener(id)) or abort(404)
        return enviar_imagen_privada(entrada['ruta_imagen'], current_app.config['DIRECTORIO_CARTILLAS'], entrada['nombre_archivo'])

    @ruta('PUT', '/cargas/<int:id>/identificacion', 'Identificar cartilla', estado=204,
          campos={'estudiante': numero('Estudiante'), 'version': numero('Versión')})
    def identificar(servicio, datos, id):
        servicio.resolver_identificacion(id, datos['estudiante'], datos['version'])

    @ruta('POST', '/cargas/<int:id>/reintentos', 'Reintentar lectura', estado=204, campos=MOTIVO)
    def reintentar(servicio, datos, id):
        servicio.reintentar_lectura(id, g.cuenta['id'], datos['motivo'])

    @ruta('PUT', '/cargas/<int:id>/imagen', 'Reemplazar imagen', estado=204, multipart=True, campos={**MOTIVO, 'imagen': IMAGEN})
    def reemplazar(servicio, datos, id):
        archivo = datos['imagen']
        servicio.reemplazar_imagen(id, g.cuenta['id'], datos['motivo'], Path(archivo.filename.replace('\\','/')).name,
                           archivo.read(servicio.preparador.MAX_BYTES + 1))

    @ruta('POST', '/cargas/<int:id>/registro', 'Registrar cartilla identificada', estado=201, devuelve=('id',),
          campos={'motivo': opcional(texto('Motivo de rectificación'))})
    def registrar_cartilla(servicio, datos, id):
        return {'id': servicio.registrar_cartilla(id, g.cuenta['id'], datos.get('motivo'))}

    @ruta('POST', '/cargas/<int:id>/descarte', 'Descartar entrada', estado=204, campos=MOTIVO)
    def descartar(servicio, datos, id):
        servicio.descartar_entrada(id, datos['motivo'])

    @ruta('GET', '/lecturas', 'Consultar lecturas', 'revision_lecturas', campos=EXAMEN, devuelve=('lecturas','historial','examenes'))
    def lecturas(servicio, datos):
        examen = datos.get('examen')
        return {'lecturas': servicio.lecturas(examen) if examen else [], 'historial': servicio.historial_lecturas(examen) if examen else [],
                'examenes': servicio.examenes()}

    @ruta('GET', '/cartillas/<int:id>/imagen', 'Descargar cartilla registrada', 'revision_lecturas', descarga='image/*')
    def imagen_cartilla(servicio, datos, id):
        return enviar_imagen_privada(servicio.imagen_cartilla(id), current_app.config['DIRECTORIO_CARTILLAS'])

    @ruta('POST', '/lecturas/<int:id>/correcciones', 'Corregir lectura', 'revision_lecturas', estado=204,
          campos={**MOTIVO, 'resolucion': texto('Resolución', *RESOLUCIONES), 'marca': opcional(texto('Marca', *'ABCDE'))})
    def corregir_lectura(servicio, datos, id):
        servicio.corregir(id, datos['resolucion'], datos.get('marca'), datos['motivo'], g.cuenta['id'])

    @ruta('POST', '/cartillas/<int:id>/validacion', 'Validar cartilla', 'revision_lecturas', estado=204)
    def validar_cartilla(servicio, datos, id):
        servicio.validar_cartilla(id)

    @ruta('GET', '/resultados', 'Consultar resultados calculados', 'revision_lecturas', campos=EXAMEN, devuelve=('resultados','examenes'))
    def resultados(servicio, datos):
        return {'resultados': servicio.resultados(datos['examen']) if datos.get('examen') else [], 'examenes': servicio.examenes()}

    @ruta('GET', '/resultados/<int:id>', 'Consultar detalle de resultado', 'revision_lecturas',
          campos={'examen': numero('Examen')}, devuelve=('resultado','detalle'))
    def detalle_resultado(servicio, datos, id):
        resultado = servicio.resultado(datos['examen'], id) or abort(404)
        return {'resultado': resultado, 'detalle': servicio.detalle_coordinador(id)}

    @ruta('POST', '/resultados/<int:id>/revision', 'Revisar resultado', 'revision_lecturas', estado=204)
    def revisar_resultado(servicio, datos, id):
        servicio.revisar_resultado(id, g.cuenta['id'])

    @ruta('POST', '/examenes/<int:id>/calculos', 'Calcular resultados', 'calculo', devuelve=('calculados',))
    def calcular(servicio, datos, id):
        return {'calculados': servicio.calcular_resultados(id, g.cuenta['id'])}
