"""Precondiciones independientes para configurar, calificar y publicar exámenes de prueba."""
from uuid import uuid4

from sqlalchemy import create_engine, text
from werkzeug.datastructures import MultiDict

from app import construir_servicios
from identidad_acceso.infraestructura.protector_credenciales_werkzeug import ProtectorCredencialesWerkzeug


def preparar(url, raiz):
    motor = create_engine(url)
    try:
        s = construir_servicios(motor, ProtectorCredencialesWerkzeug())
        return crear_casos(s, motor, raiz)
    finally:
        motor.dispose()


def crear_casos(s, motor, raiz):
    coord = s.acceso.consultar_cuenta_activa('coordinador')['id']
    docente = s.acceso.consultar_cuenta_activa('docente')['id']
    with motor.connect() as c:
        estudiante = c.execute(text("SELECT e.id_estudiante FROM estudiantes e JOIN usuarios u ON u.id_usuario=e.id_usuario "
                                    "WHERE u.username='estudiante'")).scalar_one_or_none()
    if not estudiante:
        estudiante = s.estudiantes.registrar_estudiante({'codigo':'BDD-DEMO', 'nombres':'Ana', 'apellidos':'Aceptación'})
        s.estudiantes.vincular_cuenta(estudiante, 'estudiante')
    materias, _, areas = s.autoria.catalogos(docente)
    materia = materias[0]['id_materia']
    area = areas[0]['id_area']
    ciclo = s.simulacros.listar()[2][0]['id_ciclo']

    def examen_nuevo(nombre):
        simulacro = s.simulacros.crear_simulacro({'nombre':nombre, 'fecha':'2026-11-10', 'ciclo':ciclo, 'areas':[area]}, coord)
        return s.simulacros.abrir_aplicacion(simulacro)['id_examen']

    banco = examen_nuevo('BDD Autoría')
    s.simulacros.habilitar_preguntas(banco, 'habilitar')
    pregunta = s.autoria.guardar(docente, MultiDict({'materia':materia, 'tema_nuevo':'Tema BDD', 'areas':[area],
        'examen':banco, 'enunciado':'¿Cuál es la suma de dos y dos?', 'respuesta':'A', 'alternativa_A':'4',
        'alternativa_B':'5', 'accion':'enviar'}), {})
    version_pregunta = s.autoria.obtener(docente, pregunta)['id_version']
    s.preguntas.revisar_pregunta(pregunta, version_pregunta, 'aprobar', None, coord)
    # Una lectura predeterminada hace reproducible el caso de calificación. La colección también importa una imagen con OpenCV.
    plantilla = raiz / 'Sistema_Academico/evaluacion/infraestructura/vision/addison_omr/02_3_plantilla_maestra_sin_marcas.png'
    datos_imagen = plantilla.read_bytes()
    ruta, huella = s.cartillas.preparador.guardar_pagina(datos_imagen)

    def con_lectura(nombre):
        examen = examen_nuevo(nombre)
        total = s.diseno.consultar(examen).actual['puntaje_total']
        s.diseno.configurar(examen, [version_pregunta], {materia:str(total)}, ['A'], '0', coord)
        version = s.diseno.consultar(examen).versiones[0]['id_version']
        s.diseno.crear_clave(version, {'1':'A'}, 'Clave de prueba', coord)
        carga = s.cartillas.repositorio.crear({'examen':examen, 'usuario':coord, 'operacion':str(uuid4()),
            'nombre':'lectura-controlada.png', 'pagina':1, 'huella':huella, 'ruta':str(ruta), 'original':str(ruta)})
        s.cartillas.repositorio.actualizar_lectura(carga, 'REVISAR', {'exito':True,
            'respuestas':[{'pregunta':1,'estado':'VALIDA','respuesta':'A'}]})
        return examen, version, carga

    evaluar, version, carga = con_lectura('BDD Calificación')
    publicar, ver_pub, carga_pub = con_lectura('BDD Publicación')
    s.cartillas.resolver_identificacion(carga_pub, estudiante, ver_pub)
    cartilla = s.cartillas.registrar_cartilla(carga_pub, coord, '')
    respuesta = s.revision_lecturas.lecturas(publicar)[0]['id_respuesta_detectada']
    s.revision_lecturas.corregir(respuesta, 'MARCA_UNICA', 'A', 'Confirmación de la lectura de prueba', coord)
    s.revision_lecturas.validar_cartilla(cartilla)
    s.calculo.calcular_resultados(publicar, coord)
    resultado = s.revision_lecturas.resultados(publicar)[0]['id_resultado']
    s.revision_lecturas.revisar_resultado(resultado, coord)

    return dict(bancoId=banco, materiaId=materia, areaId=area, cicloId=ciclo, preguntaVersion=version_pregunta,
                estudianteId=estudiante, examenEvaluar=evaluar, versionEvaluar=version, cargaEvaluar=carga,
                examenPublicar=publicar, resultadoPublicar=resultado)
