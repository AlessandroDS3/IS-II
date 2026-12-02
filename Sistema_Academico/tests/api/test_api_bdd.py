"""Pruebas de aceptación de la API REST con BDD (pytest-bdd + Gherkin en español).

Cada archivo .feature es una Feature (un controlador o funcionalidad de un módulo) y cada Escenario un caso
de prueba Dado/Cuando/Entonces. Se ejecutan contra la aplicación completa (servicios y dominio reales) con
adaptadores de persistencia en memoria (demo/memoria.py), sin MySQL.
"""
import json

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from demo.memoria import CONTRASENA_DEMO, crear_app_demo

scenarios('features')


class Contexto:
    def __init__(self):
        aplicacion = crear_app_demo()
        aplicacion.config.update(TESTING=True)
        self.almacen = aplicacion.extensions['almacen_demo']
        self.cliente = aplicacion.test_client()
        self.respuesta = None
        self.token = None

    def enviar(self, metodo, url, cuerpo=None):
        opciones = {} if cuerpo is None else {'json': cuerpo}
        if self.token:
            opciones['headers'] = {'Authorization': f'Bearer {self.token}'}
        self.respuesta = self.cliente.open(url, method=metodo, **opciones)
        return self.respuesta


def _valor(datos, ruta):
    for parte in ruta.split('.'):
        datos = datos[int(parte)] if isinstance(datos, list) else datos[parte]
    return datos


def _texto(valor):
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return str(valor)


@pytest.fixture
def contexto():
    return Contexto()


@given('que la API está en ejecución con datos de demostración')
def api_en_ejecucion(contexto):
    assert contexto.cliente.get('/api/v1').status_code == 200


@given(parsers.parse('que inicié sesión como "{usuario}"'))
def sesion_iniciada(contexto, usuario):
    assert contexto.enviar('POST', '/api/v1/auth/sesion', {'usuario': usuario, 'contrasena': CONTRASENA_DEMO}).status_code == 200


@given(parsers.parse('que obtuve un token como "{usuario}"'))
def token_obtenido(contexto, usuario):
    respuesta = contexto.cliente.post('/api/v1/auth/token', json={'usuario': usuario, 'contrasena': CONTRASENA_DEMO})
    assert respuesta.status_code == 200
    contexto.token = respuesta.json['token']
    assert not contexto.cliente.get_cookie('session'), 'el token no debe crear sesión de servidor'


@given('que el token fue alterado')
def token_alterado(contexto):
    cabecera, carga, firma = contexto.token.split('.')
    contexto.token = '.'.join([cabecera, carga, firma[:-4] + ('AAAA' if not firma.endswith('AAAA') else 'BBBB')])


@given(parsers.parse('que la cuenta "{usuario}" fue desactivada'))
def cuenta_desactivada(contexto, usuario):
    next(u for u in contexto.almacen['usuarios'].values() if u['username'] == usuario)['estado'] = 'INACTIVO'


@when(parsers.parse('inicio sesión como "{usuario}" con la contraseña de demostración'))
def iniciar_sesion_demo(contexto, usuario):
    contexto.enviar('POST', '/api/v1/auth/sesion', {'usuario': usuario, 'contrasena': CONTRASENA_DEMO})


@when(parsers.parse('inicio sesión como "{usuario}" con la contraseña "{clave}"'))
def iniciar_sesion(contexto, usuario, clave):
    contexto.enviar('POST', '/api/v1/auth/sesion', {'usuario': usuario, 'contrasena': clave})


@when(parsers.parse('envío una petición {metodo} a "{url}" con el cuerpo:'))
def peticion_con_cuerpo(contexto, metodo, url, docstring):
    contexto.enviar(metodo, url, json.loads(docstring))


@when(parsers.parse('envío una petición {metodo} a "{url}"'))
def peticion(contexto, metodo, url):
    contexto.enviar(metodo, url)


@when(parsers.parse('reviso todos los resultados del examen {examen:d}'))
def revisar_todos(contexto, examen):
    for resultado in contexto.cliente.get(f'/api/v1/examenes/{examen}/resultados').json:
        assert contexto.enviar('POST', f"/api/v1/resultados/{resultado['id_resultado']}/revision", {}).status_code == 200


@then(parsers.parse('el código de respuesta es {codigo:d}'))
def codigo_respuesta(contexto, codigo):
    assert contexto.respuesta.status_code == codigo, contexto.respuesta.get_data(as_text=True)


@then(parsers.parse('el campo "{ruta}" de la respuesta es "{valor}"'))
def campo_igual(contexto, ruta, valor):
    assert _texto(_valor(contexto.respuesta.json, ruta)) == valor


@then(parsers.parse('el campo "{ruta}" de la respuesta tiene {cantidad:d} elementos'))
def campo_con_elementos(contexto, ruta, cantidad):
    assert len(_valor(contexto.respuesta.json, ruta)) == cantidad


@then(parsers.parse('la respuesta es una lista con {cantidad:d} elementos'))
def lista_con_elementos(contexto, cantidad):
    assert isinstance(contexto.respuesta.json, list)
    assert len(contexto.respuesta.json) == cantidad


@then(parsers.parse('el mensaje de error contiene "{texto}"'))
def mensaje_error(contexto, texto):
    assert texto in contexto.respuesta.json['error']


@then(parsers.parse('al consultar "{url}" la respuesta es una lista con {cantidad:d} elementos'))
def consultar_lista(contexto, url, cantidad):
    assert len(contexto.cliente.get(url).json) == cantidad


@then(parsers.parse('al consultar "{url}" el campo "{ruta}" es "{valor}"'))
def consultar_campo(contexto, url, ruta, valor):
    assert _texto(_valor(contexto.cliente.get(url).json, ruta)) == valor


@then(parsers.parse('el módulo Organización Académica registró el perfil docente de "{usuario}"'))
def perfil_docente(contexto, usuario):
    cuenta = next(u for u in contexto.almacen['usuarios'].values() if u['username'] == usuario)
    assert cuenta['id_usuario'] in contexto.almacen['docentes']
