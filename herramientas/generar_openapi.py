"""Genera la documentación OpenAPI 3.0 de la API REST con el enfoque "código primero" (code first).

Recorre las rutas REALES registradas en Flask (/api/v1/...), agrupa por módulo (tag = Blueprint) y completa
resumen, rol, cuerpo y respuestas con el catálogo DOC de este archivo. La prueba
tests/test_openapi.py falla si una ruta queda sin documentar o si el archivo versionado está desactualizado.

Uso (desde la raíz del repositorio):  .venv\\Scripts\\python.exe herramientas\\generar_openapi.py
"""
import os
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / 'Sistema_Academico' / 'presentacion' / 'openapi' / 'openapi.yaml'
sys.path.insert(0, str(RAIZ / 'Sistema_Academico'))

ETIQUETAS = {
    'api_identidad': ('Identidad y Acceso', 'Autenticación (JWT y sesión) y administración de cuentas.'),
    'api_organizacion': ('Organización Académica', 'Estudiantes, catálogos académicos y panel del coordinador.'),
    'api_banco_preguntas': ('Banco de Preguntas', 'Revisión de preguntas (coordinador) y autoría (docente).'),
    'api_diseno_evaluaciones': ('Diseño de Evaluaciones', 'Simulacros, exámenes, configuración y claves.'),
    'api_evaluacion': ('Evaluación', 'Cargas OMR, lecturas, validación de cartillas y cálculo de resultados.'),
    'api_publicacion_ranking': ('Publicación y Ranking', 'Publicación, ranking, estadísticas y resultados del estudiante.'),
    'general': ('General', 'Información de la API.'),
}

ESQUEMAS = {
    'Error': {'type': 'object', 'required': ['error', 'codigo'],
              'properties': {'error': {'type': 'string', 'example': 'Selecciona un examen.'}, 'codigo': {'type': 'integer', 'example': 400}}},
    'Credenciales': {'type': 'object', 'required': ['usuario', 'contrasena'],
                     'properties': {'usuario': {'type': 'string', 'example': 'coordinador'},
                                    'contrasena': {'type': 'string', 'format': 'password', 'example': 'Demo-2026'}}},
    'Cuenta': {'type': 'object', 'properties': {'id': {'type': 'integer', 'example': 1}, 'usuario': {'type': 'string', 'example': 'coordinador'},
                                                'nombre': {'type': 'string', 'example': 'Coordinador'},
                                                'roles': {'type': 'array', 'items': {'$ref': '#/components/schemas/Rol'}}}},
    'Rol': {'type': 'string', 'enum': ['ESTUDIANTE', 'DOCENTE', 'COORDINADOR', 'DIRECTOR']},
    'Token': {'type': 'object', 'properties': {'token': {'type': 'string', 'example': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'},
                                               'tipo': {'type': 'string', 'example': 'Bearer'},
                                               'expira_en': {'type': 'integer', 'description': 'Segundos de vigencia', 'example': 3600},
                                               'usuario': {'$ref': '#/components/schemas/Cuenta'}}},
    'NuevoUsuario': {'type': 'object', 'required': ['username', 'nombres', 'apellidos', 'contrasena', 'roles'],
                     'properties': {'username': {'type': 'string', 'example': 'rosa.ccama'}, 'nombres': {'type': 'string', 'example': 'Rosa'},
                                    'apellidos': {'type': 'string', 'example': 'Ccama'},
                                    'contrasena': {'type': 'string', 'format': 'password', 'minLength': 8, 'example': 'clave-2026',
                                                   'description': 'Al menos 8 caracteres, con letras y números'},
                                    'roles': {'type': 'array', 'items': {'$ref': '#/components/schemas/Rol'}, 'example': ['DOCENTE']}}},
    'CambioEstado': {'type': 'object', 'required': ['estado'], 'properties': {'estado': {'type': 'string', 'enum': ['ACTIVO', 'INACTIVO']}}},
    'Roles': {'type': 'object', 'required': ['roles'], 'properties': {'roles': {'type': 'array', 'items': {'$ref': '#/components/schemas/Rol'}}}},
    'Estudiante': {'type': 'object', 'required': ['codigo', 'nombres', 'apellidos'],
                   'properties': {'codigo': {'type': 'string', 'example': 'E003'}, 'nombres': {'type': 'string', 'example': 'Carla'},
                                  'apellidos': {'type': 'string', 'example': 'Huanca'}, 'dni': {'type': 'string', 'example': '70000003'},
                                  'email': {'type': 'string', 'format': 'email'}, 'telefono': {'type': 'string'}}},
    'RevisionPregunta': {'type': 'object', 'required': ['version', 'accion'],
                         'properties': {'version': {'type': 'integer', 'description': 'Versión que se revisó (control de concurrencia)', 'example': 11},
                                        'accion': {'type': 'string', 'enum': ['aprobar', 'devolver']},
                                        'observacion': {'type': 'string', 'description': 'Obligatoria al devolver'}}},
    'NuevoSimulacro': {'type': 'object', 'required': ['nombre', 'fecha', 'ciclo', 'areas'],
                       'properties': {'nombre': {'type': 'string', 'example': 'Simulacro de enero'},
                                      'fecha': {'type': 'string', 'format': 'date', 'example': '2027-01-15'},
                                      'ciclo': {'type': 'integer', 'example': 1},
                                      'areas': {'type': 'array', 'items': {'type': 'integer'}, 'example': [1, 2], 'description': 'Áreas distintas'}}},
    'NuevoExamen': {'type': 'object', 'required': ['nombre', 'fecha', 'simulacro', 'area'],
                    'properties': {'nombre': {'type': 'string'}, 'fecha': {'type': 'string', 'format': 'date'},
                                   'simulacro': {'type': 'integer'}, 'area': {'type': 'integer'}}},
    'AccionPreguntas': {'type': 'object', 'required': ['accion'], 'properties': {'accion': {'type': 'string', 'enum': ['habilitar', 'cerrar']}}},
    'Clave': {'type': 'object', 'required': ['respuestas', 'motivo'],
              'properties': {'respuestas': {'type': 'object', 'additionalProperties': {'type': 'string', 'enum': ['A', 'B', 'C', 'D', 'E']},
                                            'example': {'1': 'A', '2': 'B'}},
                             'motivo': {'type': 'string', 'example': 'Clave oficial'}}},
    'Correccion': {'type': 'object', 'required': ['resolucion', 'motivo'],
                   'properties': {'resolucion': {'type': 'string', 'enum': ['MARCA_UNICA', 'BLANCO', 'MULTIPLE_CONFIRMADA']},
                                  'marca': {'type': 'string', 'enum': ['A', 'B', 'C', 'D', 'E'], 'description': 'Obligatoria con MARCA_UNICA'},
                                  'motivo': {'type': 'string', 'example': 'Doble marca, se confirma B'}}},
    'Vacio': {'type': 'object', 'description': 'Sin datos (envíe {})'},
    'Mensaje': {'type': 'object', 'properties': {'mensaje': {'type': 'string'}}, 'additionalProperties': True},
    'Pendientes': {'type': 'object', 'properties': {k: {'type': 'integer'} for k in ('preguntas', 'lecturas', 'calculos', 'publicaciones')}},
    'Calculo': {'type': 'object', 'properties': {'examen': {'type': 'integer'}, 'resultados_calculados': {'type': 'integer'}}},
    'FilaRanking': {'type': 'object', 'properties': {'posicion': {'type': 'integer'}, 'codigo_estudiante': {'type': 'string'},
                                                     'estudiante': {'type': 'string'}, 'puntaje': {'type': 'number'},
                                                     'porcentaje': {'type': 'number'}, 'aciertos': {'type': 'integer'},
                                                     'errores': {'type': 'integer'}, 'en_blanco': {'type': 'integer'}}},
    'Objeto': {'type': 'object', 'additionalProperties': True},
    'Lista': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': True}},
}

C, D, DOC_, E = 'COORDINADOR', 'DIRECTOR', 'DOCENTE', 'ESTUDIANTE'
# endpoint: (resumen, rol exigido o None, esquema del cuerpo o None, (código de éxito, esquema), códigos de error)
DOC = {
    'indice_api': ('Información de la API y módulos disponibles', None, None, (200, 'Objeto'), ()),
    'api_identidad.emitir_token': ('Obtener un token JWT (autenticación sin estado)', None, 'Credenciales', (200, 'Token'), (400, 401, 403, 429)),
    'api_identidad.iniciar_sesion': ('Iniciar sesión con cookie (compatibilidad con la web HTML)', None, 'Credenciales', (200, 'Objeto'), (400, 401, 403, 429)),
    'api_identidad.cerrar_sesion': ('Cerrar la sesión con cookie', None, None, (204, None), ()),
    'api_identidad.yo': ('Cuenta autenticada y sus roles vigentes', '', None, (200, 'Cuenta'), (401,)),
    'api_identidad.listar_usuarios': ('Listar cuentas', C, None, (200, 'Lista'), (401, 403)),
    'api_identidad.crear_usuario': ('Crear cuenta (publica el evento RolesAsignados)', C, 'NuevoUsuario', (201, 'Mensaje'), (400, 401, 403, 409)),
    'api_identidad.cambiar_estado': ('Activar o desactivar una cuenta', C, 'CambioEstado', (200, 'Objeto'), (400, 401, 403)),
    'api_identidad.cambiar_roles': ('Reemplazar los roles de una cuenta', C, 'Roles', (200, 'Objeto'), (400, 401, 403)),
    'api_organizacion.listar_estudiantes': ('Listar estudiantes (q: código, nombre o apellido)', C, None, (200, 'Lista'), (401, 403)),
    'api_organizacion.registrar_estudiante': ('Registrar estudiante', C, 'Estudiante', (201, 'Mensaje'), (400, 401, 403, 409)),
    'api_organizacion.obtener_estudiante': ('Obtener estudiante', C, None, (200, 'Objeto'), (401, 403, 404)),
    'api_organizacion.actualizar_estudiante': ('Actualizar estudiante', C, 'Estudiante', (200, 'Mensaje'), (400, 401, 403, 404, 409)),
    'api_organizacion.cambiar_estado_estudiante': ('Activar o desactivar estudiante', C, 'CambioEstado', (200, 'Objeto'), (400, 401, 403, 404)),
    'api_organizacion.catalogos': ('Catálogos académicos (áreas, ejes, materias, ciclos, grupos, docentes)', C, None, (200, 'Objeto'), (401, 403)),
    'api_organizacion.pendientes': ('Pendientes del coordinador (compuestos por Banco y Evaluación)', C, None, (200, 'Pendientes'), (401, 403)),
    'api_banco_preguntas.consultar_banco': ('Banco de preguntas filtrado (estado, materia, area, eje, examen)', C, None, (200, 'Objeto'), (400, 401, 403)),
    'api_banco_preguntas.revisar_pregunta': ('Aprobar o devolver una pregunta en revisión', C, 'RevisionPregunta', (200, 'Objeto'), (400, 401, 403)),
    'api_banco_preguntas.mis_preguntas': ('Preguntas del docente autenticado', DOC_, None, (200, 'Lista'), (400, 401, 403)),
    'api_banco_preguntas.mi_pregunta': ('Detalle de una pregunta propia (version opcional)', DOC_, None, (200, 'Objeto'), (401, 403, 404)),
    'api_banco_preguntas.estadisticas': ('Estadísticas de las preguntas del docente', DOC_, None, (200, 'Lista'), (401, 403)),
    'api_diseno_evaluaciones.listar_simulacros': ('Simulacros, exámenes, ciclos y áreas activas', C, None, (200, 'Objeto'), (401, 403)),
    'api_diseno_evaluaciones.crear_simulacro': ('Crear simulacro con un examen por área', C, 'NuevoSimulacro', (201, 'Mensaje'), (400, 401, 403)),
    'api_diseno_evaluaciones.crear_examen': ('Crear examen de un área en un simulacro', C, 'NuevoExamen', (201, 'Mensaje'), (400, 401, 403)),
    'api_diseno_evaluaciones.resumen_examen': ('Resumen del examen y siguiente etapa sugerida', C, None, (200, 'Objeto'), (401, 403, 404)),
    'api_diseno_evaluaciones.habilitar_preguntas': ('Habilitar o cerrar la recepción de preguntas', C, 'AccionPreguntas', (200, 'Objeto'), (400, 401, 403)),
    'api_diseno_evaluaciones.configuracion': ('Configuración, versiones, claves y distribución del examen', C, None, (200, 'Objeto'), (401, 403, 404)),
    'api_diseno_evaluaciones.crear_clave': ('Confirmar una nueva revisión de clave de una versión', C, 'Clave', (201, 'Mensaje'), (400, 401, 403)),
    'api_evaluacion.listar_cargas': ('Cargas OMR del examen con su lectura (pagina, estado)', C, None, (200, 'Objeto'), (400, 401, 403)),
    'api_evaluacion.obtener_carga': ('Detalle e historial de una carga OMR', C, None, (200, 'Objeto'), (401, 403, 404)),
    'api_evaluacion.lecturas': ('Lecturas por revisar e historial de correcciones', C, None, (200, 'Objeto'), (401, 403)),
    'api_evaluacion.corregir': ('Corregir una respuesta leída (conserva la lectura original)', C, 'Correccion', (201, 'Mensaje'), (400, 401, 403)),
    'api_evaluacion.validar': ('Validar una cartilla sin lecturas pendientes', C, 'Vacio', (200, 'Mensaje'), (400, 401, 403)),
    'api_evaluacion.calcular': ('Calcular resultados de las cartillas validadas', C, 'Vacio', (200, 'Calculo'), (400, 401, 403)),
    'api_evaluacion.resultados': ('Resultados calculados del examen', C, None, (200, 'Lista'), (401, 403)),
    'api_evaluacion.resultado': ('Resultado y detalle por pregunta', C, None, (200, 'Objeto'), (401, 403, 404)),
    'api_evaluacion.revisar': ('Marcar un resultado calculado como revisado', C, 'Vacio', (200, 'Mensaje'), (400, 401, 403)),
    'api_publicacion_ranking.examenes': ('Catálogo de exámenes con área y simulacro', C, None, (200, 'Lista'), (401, 403)),
    'api_publicacion_ranking.publicar': ('Publicar los resultados revisados del examen', C, 'Vacio', (201, 'Mensaje'), (400, 401, 403)),
    'api_publicacion_ranking.ranking': ('Ranking publicado (empates por puntaje exacto)', C,
                                         None, (200, {'type': 'array', 'items': {'$ref': '#/components/schemas/FilaRanking'}}), (401, 403)),
    'api_publicacion_ranking.estadisticas': ('Estadísticas institucionales por ciclo', D, None, (200, 'Objeto'), (401, 403)),
    'api_publicacion_ranking.mis_resultados': ('Resultados publicados del estudiante autenticado', E, None, (200, 'Lista'), (401, 403)),
    'api_publicacion_ranking.mi_resultado': ('Resultado publicado, materias y detalle', E, None, (200, 'Objeto'), (401, 403, 404)),
}
PARAMETROS_CONSULTA = {
    'api_organizacion.listar_estudiantes': [('q', 'string', 'Texto a buscar')],
    'api_banco_preguntas.consultar_banco': [('estado', 'string', 'BORRADOR, REVISION, APROBADA o INACTIVA'), ('materia', 'integer', ''),
                                            ('area', 'integer', ''), ('eje', 'integer', ''), ('examen', 'integer', '')],
    'api_banco_preguntas.mis_preguntas': [('estado', 'string', ''), ('materia', 'integer', ''), ('examen', 'integer', '')],
    'api_banco_preguntas.mi_pregunta': [('version', 'integer', 'Versión histórica')],
    'api_evaluacion.listar_cargas': [('pagina', 'integer', 'Desde 1'), ('estado', 'string', 'Estado de la carga')],
    'api_publicacion_ranking.estadisticas': [('ciclo', 'integer', '0 = todos')],
}
DESCRIPCION_ERRORES = {400: 'Datos no válidos o regla de negocio incumplida', 401: 'Sin token válido', 403: 'Rol sin permiso',
                       404: 'No encontrado', 409: 'Conflicto de integridad (duplicado)', 429: 'Demasiados intentos fallidos',
                       503: 'Base de datos no disponible'}


def _esquema(valor):
    return {'$ref': f'#/components/schemas/{valor}'} if isinstance(valor, str) else valor


def _ruta_openapi(regla):
    return re.sub(r'<(?:\w+:)?(\w+)>', r'{\1}', regla)


def generar(aplicacion):
    rutas = {}
    for regla in sorted(aplicacion.url_map.iter_rules(), key=lambda r: r.rule):
        if not regla.rule.startswith('/api/v1') or regla.endpoint == 'especificacion_openapi':
            continue
        if regla.endpoint not in DOC:
            raise KeyError(f'Ruta sin documentar en herramientas/generar_openapi.py: {regla.endpoint}')
        resumen, rol, cuerpo, (codigo, respuesta), errores = DOC[regla.endpoint]
        blueprint = regla.endpoint.split('.')[0] if '.' in regla.endpoint else 'general'
        for metodo in sorted(regla.methods - {'HEAD', 'OPTIONS'}):
            operacion = {'tags': [ETIQUETAS[blueprint][0]], 'summary': resumen, 'operationId': regla.endpoint.split('.')[-1] + '_' + blueprint.removeprefix('api_')}
            parametros = [{'name': nombre, 'in': 'path', 'required': True, 'schema': {'type': 'integer'}}
                          for nombre in re.findall(r'<(?:\w+:)?(\w+)>', regla.rule)]
            parametros += [{'name': n, 'in': 'query', 'required': False, 'schema': {'type': t}, **({'description': d} if d else {})}
                           for n, t, d in PARAMETROS_CONSULTA.get(regla.endpoint, [])]
            if parametros:
                operacion['parameters'] = parametros
            if rol is not None:
                operacion['security'] = [{'bearerAuth': []}, {'cookieSesion': []}]
                if rol:
                    operacion['description'] = f'Requiere el rol **{rol}**' + (' (o DIRECTOR).' if rol == C else '.')
            if cuerpo:
                operacion['requestBody'] = {'required': True, 'content': {'application/json': {'schema': _esquema(cuerpo)}}}
            respuestas = {str(codigo): {'description': 'Operación exitosa' if codigo != 204 else 'Sin contenido'}}
            if respuesta:
                respuestas[str(codigo)]['content'] = {'application/json': {'schema': _esquema(respuesta)}}
            for error in (*errores, 503) if rol is not None or regla.endpoint.startswith('api_identidad.') else errores:
                respuestas[str(error)] = {'description': DESCRIPCION_ERRORES[error],
                                          'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Error'}}}}
            operacion['responses'] = respuestas
            rutas.setdefault(_ruta_openapi(regla.rule).removeprefix('/api/v1') or '/', {})[metodo.lower()] = operacion
    return {
        'openapi': '3.0.3',
        'info': {'title': 'Sistema Académico - API REST del monolito modular', 'version': '1.0.0',
                 'description': 'API REST de los seis módulos (contextos delimitados de DDD). Generada desde el código '
                                '(code first) con herramientas/generar_openapi.py.\n\n'
                                '1. Obtenga un token con `POST /auth/token`.\n2. Pulse **Authorize** y pegue el token.\n'
                                'Errores: `{"error": "...", "codigo": 4xx}`.'},
        'servers': [{'url': '/api/v1', 'description': 'Mismo servidor que sirve esta documentación'},
                    {'url': 'http://127.0.0.1:5050/api/v1', 'description': 'Servidor de demostración (datos en memoria)'},
                    {'url': 'http://127.0.0.1:5000/api/v1', 'description': 'Local con MySQL'}],
        'tags': [{'name': nombre, 'description': descripcion} for nombre, descripcion in ETIQUETAS.values()],
        'paths': rutas,
        'components': {'securitySchemes': {'bearerAuth': {'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT'},
                                           'cookieSesion': {'type': 'apiKey', 'in': 'cookie', 'name': 'session',
                                                            'description': 'Compatibilidad con la web HTML'}},
                       'schemas': ESQUEMAS},
    }


def texto_openapi():
    os.environ.setdefault('SISTEMA_SECRET_KEY', 'generador-openapi-' + 'x' * 32)
    from demo.memoria import crear_app_demo
    return yaml.safe_dump(generar(crear_app_demo()), allow_unicode=True, sort_keys=False, width=120)


if __name__ == '__main__':
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(texto_openapi(), encoding='utf-8')
    print(f'OpenAPI escrito en {SALIDA}')
