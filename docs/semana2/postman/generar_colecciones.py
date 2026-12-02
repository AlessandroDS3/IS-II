"""Genera las colecciones Postman (formato v2.1) de pruebas de aceptación BDD, una por módulo.

Organización pedida en la práctica:
- Colección = módulo del sistema;  Carpeta = Feature BDD (controlador);  Petición = Escenario.
- GIVEN -> pestaña Pre-request (variables y contexto);  WHEN -> la petición;  THEN -> Post-response (pm.test).

Uso:  python docs/semana2/postman/generar_colecciones.py
"""
import json
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
ESQUEMA = 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'
TIEMPO_MAXIMO_MS = 5000


def _expectativa(expr):
    """Expectativa -> línea JavaScript. Tipos: ('status', 200), ('igual', 'ruta', valor), ('largo', 'ruta', n),
    ('error', 'texto'), ('existe', 'ruta'), ('guardar', 'ruta', 'variable')."""
    tipo = expr[0]
    if tipo == 'status':
        return f'pm.test("THEN el código de respuesta es {expr[1]}", () => pm.response.to.have.status({expr[1]}));'
    if tipo == 'igual':
        nombre = json.dumps(expr[2], ensure_ascii=False).replace('"', "'")
        return (f'pm.test("AND {expr[1]} es {nombre}", () => '
                f'pm.expect(lodash.get(pm.response.json(), "{expr[1]}")).to.eql({json.dumps(expr[2], ensure_ascii=False)}));')
    if tipo == 'largo':
        ruta = f'lodash.get(pm.response.json(), "{expr[1]}")' if expr[1] else 'pm.response.json()'
        return f'pm.test("AND {expr[1] or "la respuesta"} tiene {expr[2]} elementos", () => pm.expect({ruta}).to.have.lengthOf({expr[2]}));'
    if tipo == 'minimo':
        ruta = f'lodash.get(pm.response.json(), "{expr[1]}")' if expr[1] else 'pm.response.json()'
        return f'pm.test("AND {expr[1] or "la respuesta"} tiene al menos {expr[2]} elementos", () => pm.expect({ruta}.length).to.be.at.least({expr[2]}));'
    if tipo == 'error':
        return (f'pm.test("AND el mensaje de error contiene \\"{expr[1]}\\"", () => '
                f'pm.expect(pm.response.json().error).to.include({json.dumps(expr[1], ensure_ascii=False)}));')
    if tipo == 'existe':
        return f'pm.test("AND la respuesta incluye {expr[1]}", () => pm.expect(lodash.get(pm.response.json(), "{expr[1]}")).to.not.be.undefined);'
    if tipo == 'guardar':
        return f'pm.collectionVariables.set("{expr[2]}", lodash.get(pm.response.json(), "{expr[1]}"));'
    raise ValueError(tipo)


def peticion(nombre, metodo, ruta, *, dado, cuando, entonces, cuerpo=None, espera=(), previo='', token=False):
    pruebas = [f'// GIVEN {dado}', f'// WHEN {cuando}', f'// THEN {entonces}', 'const lodash = require("lodash");']
    pruebas += [_expectativa(e) for e in espera]
    pruebas.append(f'pm.test("AND responde en menos de {TIEMPO_MAXIMO_MS // 1000} s", () => '
                   f'pm.expect(pm.response.responseTime).to.be.below({TIEMPO_MAXIMO_MS}));')
    item = {
        'name': nombre,
        'event': [{'listen': 'prerequest', 'script': {'type': 'text/javascript', 'exec': [f'// GIVEN {dado}'] + ([previo] if previo else [])}},
                  {'listen': 'test', 'script': {'type': 'text/javascript', 'exec': pruebas}}],
        'request': {'method': metodo, 'header': [{'key': 'Accept', 'value': 'application/json'}]
                    + ([{'key': 'Authorization', 'value': 'Bearer {{token}}'}] if token else []),
                    'url': {'raw': '{{baseUrl}}' + ruta, 'host': ['{{baseUrl}}'],
                            'path': [p for p in ruta.split('?')[0].split('/') if p],
                            **({'query': [{'key': k, 'value': v} for k, v in (q.split('=') for q in ruta.split('?')[1].split('&'))]}
                               if '?' in ruta else {})},
                    'description': f'**Dado** {dado}\n\n**Cuando** {cuando}\n\n**Entonces** {entonces}'},
    }
    if cuerpo is not None:
        item['request']['header'].append({'key': 'Content-Type', 'value': 'application/json'})
        item['request']['body'] = {'mode': 'raw', 'raw': json.dumps(cuerpo, ensure_ascii=False, indent=2),
                                   'options': {'raw': {'language': 'json'}}}
    return item


def sesion(usuario):
    return peticion(f'Dado: sesión iniciada como {usuario}', 'POST', '/auth/sesion',
                    dado=f'la cuenta "{usuario}" está activa', cuando='envío POST /auth/sesion con usuario y contraseña',
                    entonces='se crea la sesión (cookie HttpOnly)', cuerpo={'usuario': usuario, 'contrasena': '{{contrasena}}'},
                    espera=[('status', 200), ('igual', 'usuario.usuario', usuario)])


def carpeta(nombre, descripcion, items):
    return {'name': nombre, 'description': descripcion, 'item': items}


def coleccion(nombre, descripcion, carpetas):
    return {'info': {'name': nombre, 'description': descripcion, 'schema': ESQUEMA},
            'item': carpetas,
            'variable': [{'key': 'contrasena', 'value': 'Demo-2026', 'type': 'secret'}]}


COLECCIONES = {
    '01_identidad_acceso': coleccion('Sistema Académico - Identidad y Acceso', 'Módulo identidad_acceso: sesión y gestión de usuarios.', [
        carpeta('Feature: Inicio de sesión', 'POST/DELETE /auth/sesion', [
            peticion('Escenario: iniciar sesión con contraseña incorrecta', 'POST', '/auth/sesion',
                     dado='la cuenta "coordinador" existe', cuando='envío una contraseña incorrecta',
                     entonces='el sistema rechaza el acceso con 401', cuerpo={'usuario': 'coordinador', 'contrasena': 'incorrecta'},
                     espera=[('status', 401), ('error', 'incorrectos')]),
            peticion('Escenario: consultar un recurso protegido sin sesión', 'GET', '/usuarios',
                     dado='no hay sesión iniciada', cuando='envío GET /usuarios', entonces='el sistema responde 401',
                     espera=[('status', 401)]),
            sesion('coordinador'),
            peticion('Escenario: consultar mi cuenta', 'GET', '/auth/yo', dado='inicié sesión como coordinador',
                     cuando='envío GET /auth/yo', entonces='recibo mi usuario y mis roles',
                     espera=[('status', 200), ('igual', 'roles[0]', 'COORDINADOR')]),
        ]),
        carpeta('Feature: Autenticación sin estado (JWT, semana 3)', 'POST /auth/token y uso de Authorization: Bearer', [
            peticion('Escenario: obtener token con credenciales válidas', 'POST', '/auth/token',
                     dado='la cuenta "director" está activa', cuando='envío POST /auth/token',
                     entonces='recibo un JWT de tipo Bearer y lo guardo en {{token}}',
                     cuerpo={'usuario': 'director', 'contrasena': '{{contrasena}}'},
                     espera=[('status', 200), ('igual', 'tipo', 'Bearer'), ('guardar', 'token', 'token')]),
            peticion('Escenario: consumir la API con el token', 'GET', '/auth/yo', dado='tengo un token de director',
                     cuando='envío GET /auth/yo con Authorization: Bearer {{token}}', entonces='la API me identifica por el token',
                     espera=[('status', 200), ('igual', 'roles[0]', 'DIRECTOR')], token=True),
            peticion('Escenario: token alterado', 'GET', '/auth/yo', dado='el token fue modificado',
                     cuando='envío GET /auth/yo con un token inválido', entonces='responde 401',
                     previo='pm.request.headers.upsert({key: "Authorization", value: "Bearer " + pm.collectionVariables.get("token") + "x"});',
                     espera=[('status', 401), ('error', 'Token inválido')], token=True),
        ]),
        carpeta('Feature: Gestión de usuarios', 'GET/POST /usuarios, PATCH estado, PUT roles', [
            peticion('Escenario: crear usuario con éxito', 'POST', '/usuarios',
                     dado='soy un coordinador autenticado y los datos del usuario son válidos (JSON)',
                     cuando='envío la petición POST al endpoint /api/v1/usuarios con el cuerpo JSON',
                     entonces='el sistema registra al usuario y devuelve 201 con su username',
                     previo='pm.collectionVariables.set("nuevoUsuario", "docente." + Date.now());',
                     cuerpo={'username': '{{nuevoUsuario}}', 'nombres': 'Rosa', 'apellidos': 'Ccama', 'contrasena': 'clave-2026', 'roles': ['DOCENTE']},
                     espera=[('status', 201), ('existe', 'username')]),
            peticion('Escenario: crear usuario sin éxito (contraseña débil)', 'POST', '/usuarios',
                     dado='soy un coordinador autenticado', cuando='envío una contraseña de menos de 8 caracteres',
                     entonces='el sistema responde 400 con el motivo',
                     cuerpo={'username': 'debil', 'nombres': 'A', 'apellidos': 'B', 'contrasena': 'corta', 'roles': ['DOCENTE']},
                     espera=[('status', 400), ('error', '8 caracteres')]),
            peticion('Escenario: listar usuarios', 'GET', '/usuarios', dado='soy un coordinador autenticado',
                     cuando='envío GET /usuarios', entonces='recibo la lista de cuentas',
                     espera=[('status', 200), ('minimo', '', 4)]),
            peticion('Escenario: cambiar roles de una cuenta de estudiante', 'PUT', '/usuarios/4/roles',
                     dado='la cuenta 4 está vinculada a un estudiante', cuando='intento asignarle el rol DOCENTE',
                     entonces='el sistema lo impide (regla consultada por el contrato de Organización Académica)',
                     cuerpo={'roles': ['DOCENTE']}, espera=[('status', 400), ('error', 'vinculada a un estudiante')]),
        ]),
    ]),
    '02_organizacion_academica': coleccion('Sistema Académico - Organización Académica', 'Módulo organizacion_academica.', [
        carpeta('Feature: Gestión de estudiantes', 'GET/POST/PUT /estudiantes', [
            sesion('coordinador'),
            peticion('Escenario: listar estudiantes por apellido', 'GET', '/estudiantes?q=quispe', dado='existe la estudiante Ana Quispe',
                     cuando='busco "quispe"', entonces='recibo una lista con su código',
                     espera=[('status', 200), ('largo', '', 1), ('igual', '[0].codigo_estudiante', 'E001')]),
            peticion('Escenario: registrar estudiante con éxito', 'POST', '/estudiantes', dado='los datos obligatorios están completos',
                     cuando='envío POST /estudiantes', entonces='se registra y responde 201',
                     previo='pm.collectionVariables.set("codigoEstudiante", "E" + Date.now().toString().slice(-6));',
                     cuerpo={'codigo': '{{codigoEstudiante}}', 'nombres': 'Carla', 'apellidos': 'Huanca', 'dni': '70000003'},
                     espera=[('status', 201)]),
            peticion('Escenario: registrar estudiante sin código', 'POST', '/estudiantes', dado='falta el código',
                     cuando='envío POST /estudiantes', entonces='responde 400',
                     cuerpo={'codigo': '', 'nombres': 'Sin', 'apellidos': 'Codigo'}, espera=[('status', 400), ('error', 'obligatorios')]),
            peticion('Escenario: consultar estudiante inexistente', 'GET', '/estudiantes/999', dado='no existe el estudiante 999',
                     cuando='envío GET /estudiantes/999', entonces='responde 404', espera=[('status', 404)]),
        ]),
        carpeta('Feature: Panel del coordinador', 'GET /coordinador/pendientes', [
            peticion('Escenario: pendientes compuestos por los módulos dueños', 'GET', '/coordinador/pendientes',
                     dado='hay preguntas y lecturas pendientes', cuando='consulto el panel',
                     entonces='recibo los cuatro contadores', espera=[('status', 200), ('existe', 'preguntas'), ('existe', 'lecturas'),
                                                                     ('existe', 'calculos'), ('existe', 'publicaciones')]),
        ]),
    ]),
    '03_banco_preguntas': coleccion('Sistema Académico - Banco de Preguntas', 'Módulo banco_preguntas.', [
        carpeta('Feature: Revisión de preguntas (coordinador)', 'GET /preguntas, POST /preguntas/{id}/revision', [
            sesion('coordinador'),
            peticion('Escenario: filtrar preguntas en revisión', 'GET', '/preguntas?estado=REVISION', dado='hay preguntas enviadas por docentes',
                     cuando='filtro por estado REVISION', entonces='recibo solo esas preguntas',
                     espera=[('status', 200), ('existe', 'preguntas')]),
            peticion('Escenario: devolver pregunta sin observación', 'POST', '/preguntas/2/revision', dado='la pregunta 2 está en revisión',
                     cuando='la devuelvo sin observación', entonces='responde 400',
                     cuerpo={'version': 21, 'accion': 'devolver'}, espera=[('status', 400), ('error', 'observación')]),
            peticion('Escenario: aprobar pregunta', 'POST', '/preguntas/1/revision', dado='la pregunta 1 (versión 11) está en revisión',
                     cuando='la apruebo', entonces='queda aprobada',
                     cuerpo={'version': 11, 'accion': 'aprobar'}, espera=[('status', 200), ('igual', 'accion', 'aprobar')]),
        ]),
        carpeta('Feature: Autoría (docente)', 'GET /docente/preguntas', [
            sesion('docente'),
            peticion('Escenario: el docente consulta sus preguntas', 'GET', '/docente/preguntas', dado='soy el autor de preguntas',
                     cuando='envío GET /docente/preguntas', entonces='recibo solo mis preguntas', espera=[('status', 200), ('minimo', '', 1)]),
            peticion('Escenario: el docente no puede revisar preguntas', 'GET', '/preguntas', dado='soy docente',
                     cuando='consulto el banco del coordinador', entonces='responde 403', espera=[('status', 403)]),
        ]),
    ]),
    '04_diseno_evaluaciones': coleccion('Sistema Académico - Diseño de Evaluaciones', 'Módulo diseno_evaluaciones.', [
        carpeta('Feature: Simulacros', 'GET/POST /simulacros, POST /examenes', [
            sesion('coordinador'),
            peticion('Escenario: listar simulacros con ciclo y áreas', 'GET', '/simulacros', dado='existe un simulacro',
                     cuando='envío GET /simulacros', entonces='recibo simulacros, exámenes, ciclos y áreas',
                     espera=[('status', 200), ('existe', 'simulacros[0].ciclo'), ('existe', 'examenes[0].area')]),
            peticion('Escenario: crear simulacro con áreas repetidas', 'POST', '/simulacros', dado='elijo la misma área dos veces',
                     cuando='envío POST /simulacros', entonces='responde 400',
                     cuerpo={'nombre': 'Simulacro repetido', 'fecha': '2027-01-15', 'ciclo': 1, 'areas': [1, 1]},
                     espera=[('status', 400), ('error', 'áreas')]),
            peticion('Escenario: crear simulacro con éxito', 'POST', '/simulacros', dado='datos válidos',
                     cuando='envío POST /simulacros', entonces='responde 201',
                     cuerpo={'nombre': 'Simulacro de enero', 'fecha': '2027-01-15', 'ciclo': 1, 'areas': [1, 2]}, espera=[('status', 201)]),
        ]),
        carpeta('Feature: Espacio del examen', 'GET /examenes/{id}/resumen, POST /versiones/{id}/clave', [
            peticion('Escenario: siguiente etapa del examen', 'GET', '/examenes/10/resumen', dado='el examen 10 existe',
                     cuando='consulto su resumen', entonces='recibo la siguiente etapa sugerida',
                     espera=[('status', 200), ('existe', 'siguiente_etapa.etapa')]),
            peticion('Escenario: clave con letra inválida', 'POST', '/versiones/100/clave', dado='la versión 100 existe',
                     cuando='envío una clave con la letra Z', entonces='responde 400',
                     cuerpo={'respuestas': {'1': 'A', '2': 'Z'}, 'motivo': 'Corrección'}, espera=[('status', 400), ('error', 'entre A y E')]),
        ]),
    ]),
    '05_evaluacion': coleccion('Sistema Académico - Evaluación', 'Módulo evaluacion: lecturas, validación y cálculo.', [
        carpeta('Feature: Lecturas y validación de cartillas', 'GET lecturas, POST correccion, POST validacion', [
            sesion('coordinador'),
            peticion('Escenario: consultar cargas del examen', 'GET', '/examenes/10/cargas', dado='hay cartillas cargadas',
                     cuando='consulto las cargas', entonces='recibo cargas con su lectura decodificada',
                     espera=[('status', 200), ('existe', 'cargas[0].lectura')]),
            peticion('Escenario: validar cartilla con lecturas pendientes', 'POST', '/cartillas/501/validacion',
                     dado='la cartilla 501 tiene una doble marca sin resolver', cuando='intento validarla', entonces='responde 400',
                     cuerpo={}, espera=[('status', 400), ('error', 'requieren revisión')]),
            peticion('Escenario: corregir lectura sin motivo', 'POST', '/respuestas/5012/correccion', dado='la respuesta 5012 requiere revisión',
                     cuando='la corrijo sin motivo', entonces='responde 400',
                     cuerpo={'resolucion': 'MARCA_UNICA', 'marca': 'B'}, espera=[('status', 400), ('error', 'motivo')]),
            peticion('Escenario: corregir lectura con motivo', 'POST', '/respuestas/5012/correccion', dado='la respuesta 5012 requiere revisión',
                     cuando='la corrijo como marca única B', entonces='responde 201',
                     cuerpo={'resolucion': 'MARCA_UNICA', 'marca': 'B', 'motivo': 'Doble marca, se confirma B'}, espera=[('status', 201)]),
            peticion('Escenario: validar cartilla corregida', 'POST', '/cartillas/501/validacion', dado='la cartilla 501 ya no tiene pendientes',
                     cuando='la valido', entonces='responde 200', cuerpo={}, espera=[('status', 200)]),
        ]),
        carpeta('Feature: Cálculo y revisión de resultados', 'POST calculo, GET resultados, POST revision', [
            peticion('Escenario: calcular resultados', 'POST', '/examenes/10/calculo', dado='hay cartillas validadas sin resultado',
                     cuando='envío POST /examenes/10/calculo', entonces='se califican con la regla de dominio',
                     cuerpo={}, espera=[('status', 200), ('existe', 'resultados_calculados')]),
            peticion('Escenario: consultar resultados calculados', 'GET', '/examenes/10/resultados', dado='los resultados fueron calculados',
                     cuando='los consulto', entonces='recibo el puntaje de cada estudiante',
                     espera=[('status', 200), ('minimo', '', 1), ('guardar', '[0].id_resultado', 'resultado1'),
                             ('guardar', '[1].id_resultado', 'resultado2')]),
            peticion('Escenario: revisar el primer resultado', 'POST', '/resultados/{{resultado1}}/revision', dado='el resultado está calculado',
                     cuando='lo marco como revisado', entonces='responde 200', cuerpo={}, espera=[('status', 200)]),
            peticion('Escenario: revisar el segundo resultado', 'POST', '/resultados/{{resultado2}}/revision', dado='el resultado está calculado',
                     cuando='lo marco como revisado', entonces='responde 200', cuerpo={}, espera=[('status', 200)]),
        ]),
    ]),
    '06_publicacion_ranking': coleccion('Sistema Académico - Publicación y Ranking', 'Módulo publicacion_ranking (ejecutar después de 05).', [
        carpeta('Feature: Publicación de resultados', 'POST /examenes/{id}/publicacion, GET ranking', [
            sesion('coordinador'),
            peticion('Escenario: publicar resultados revisados', 'POST', '/examenes/10/publicacion', dado='todos los resultados están revisados',
                     cuando='publico el examen 10', entonces='responde 201', cuerpo={}, espera=[('status', 201)]),
            peticion('Escenario: ranking publicado con empates', 'GET', '/examenes/10/ranking', dado='el examen está publicado',
                     cuando='consulto el ranking', entonces='recibo posiciones ordenadas por puntaje',
                     espera=[('status', 200), ('igual', '[0].posicion', 1)]),
        ]),
        carpeta('Feature: Resultados del estudiante', 'GET /estudiante/resultados', [
            sesion('estudiante'),
            peticion('Escenario: el estudiante ve su resultado publicado', 'GET', '/estudiante/resultados', dado='mi examen fue publicado',
                     cuando='consulto mis resultados', entonces='recibo solo los míos', espera=[('status', 200), ('largo', '', 1)]),
            peticion('Escenario: el estudiante no ve el ranking del coordinador', 'GET', '/examenes/10/ranking', dado='soy estudiante',
                     cuando='consulto el ranking', entonces='responde 403', espera=[('status', 403)]),
        ]),
    ]),
}

ENTORNOS = {
    'entorno_demo': ('Demo en memoria (local)', 'http://127.0.0.1:5050/api/v1'),
    'entorno_local_mysql': ('Local con MySQL', 'http://127.0.0.1:5000/api/v1'),
}


def main():
    for nombre, datos in COLECCIONES.items():
        (CARPETA / f'{nombre}.postman_collection.json').write_text(json.dumps(datos, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for nombre, (titulo, url) in ENTORNOS.items():
        entorno = {'name': titulo, 'values': [{'key': 'baseUrl', 'value': url, 'type': 'default', 'enabled': True},
                                              {'key': 'contrasena', 'value': 'Demo-2026', 'type': 'secret', 'enabled': True}]}
        (CARPETA / f'{nombre}.postman_environment.json').write_text(json.dumps(entorno, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(COLECCIONES)} colecciones y {len(ENTORNOS)} entornos en {CARPETA}')


if __name__ == '__main__':
    main()
