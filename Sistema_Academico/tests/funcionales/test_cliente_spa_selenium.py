"""Pruebas funcionales del cliente SPA con Selenium (navegador real, Chrome sin interfaz).

Levantan la aplicación completa con datos en memoria en un hilo y recorren el cliente como lo haría un usuario.
Se omiten si Selenium no está instalado o no hay navegador disponible. Para ejecutarlas:
    ..\\.venv\\Scripts\\python.exe -m pytest tests/funcionales -v
"""
import os
import threading

import pytest

selenium = pytest.importorskip('selenium')
from selenium import webdriver  # noqa: E402
from selenium.common.exceptions import WebDriverException  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support import expected_conditions as condicion  # noqa: E402
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from demo.memoria import CONTRASENA_DEMO, crear_app_demo  # noqa: E402

ESPERA = 10


@pytest.fixture(scope='module')
def servidor():
    os.environ.setdefault('SISTEMA_SECRET_KEY', 'pruebas-funcionales-' + 'x' * 32)
    servidor_http = make_server('127.0.0.1', 0, crear_app_demo())
    hilo = threading.Thread(target=servidor_http.serve_forever, daemon=True)
    hilo.start()
    yield f'http://127.0.0.1:{servidor_http.server_port}'
    servidor_http.shutdown()


@pytest.fixture
def navegador():
    opciones = webdriver.ChromeOptions()
    for argumento in ('--headless=new', '--window-size=1280,900', '--disable-gpu'):
        opciones.add_argument(argumento)
    try:
        driver = webdriver.Chrome(options=opciones)
    except WebDriverException as error:
        pytest.skip(f'No hay un navegador Chrome disponible para Selenium: {error.msg}')
    yield driver
    driver.quit()


def _esperar(navegador, selector):
    return WebDriverWait(navegador, ESPERA).until(condicion.visibility_of_element_located((By.CSS_SELECTOR, selector)))


def _iniciar_sesion(navegador, url, usuario, contrasena=CONTRASENA_DEMO):
    navegador.get(url + '/app/')
    _esperar(navegador, '#usuario').send_keys(usuario)
    navegador.find_element(By.ID, 'contrasena').send_keys(contrasena)
    navegador.find_element(By.ID, 'entrar').click()


def _texto_aviso(navegador):
    return WebDriverWait(navegador, ESPERA).until(lambda d: d.find_element(By.ID, 'aviso').text)


def test_credenciales_incorrectas_muestran_un_error(servidor, navegador):
    _iniciar_sesion(navegador, servidor, 'coordinador', 'incorrecta')
    assert 'incorrectos' in _texto_aviso(navegador)
    assert navegador.find_element(By.ID, 'vista-login').is_displayed()


def test_el_coordinador_ve_su_panel_con_los_pendientes(servidor, navegador):
    _iniciar_sesion(navegador, servidor, 'coordinador')
    panel = _esperar(navegador, '#pendientes')
    assert 'Preguntas por revisar' in panel.text
    menu = [b.text for b in navegador.find_elements(By.CSS_SELECTOR, '#menu button')]
    assert menu == ['Panel', 'Estudiantes', 'Simulacros', 'Resultados']
    assert navegador.get_cookie('session') is None, 'la SPA se autentica con JWT, no con cookie'


def test_el_coordinador_registra_un_estudiante(servidor, navegador):
    _iniciar_sesion(navegador, servidor, 'coordinador')
    _esperar(navegador, '#pendientes')
    navegador.find_element(By.CSS_SELECTOR, '#menu button[data-vista="estudiantes"]').click()
    formulario = _esperar(navegador, '#form-estudiante')
    for campo, valor in {'codigo': 'E777', 'nombres': 'Elena', 'apellidos': 'Condori', 'dni': '70000777'}.items():
        formulario.find_element(By.NAME, campo).send_keys(valor)
    formulario.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
    assert _texto_aviso(navegador) == 'Estudiante registrado correctamente.'
    assert 'E777' in navegador.find_element(By.ID, 'tabla-estudiantes').text


def test_el_coordinador_calcula_resultados_de_un_examen(servidor, navegador):
    _iniciar_sesion(navegador, servidor, 'coordinador')
    _esperar(navegador, '#pendientes')
    navegador.find_element(By.CSS_SELECTOR, '#menu button[data-vista="resultados"]').click()
    selector = _esperar(navegador, '#examen')
    Select(selector).select_by_value('10')
    WebDriverWait(navegador, ESPERA).until(condicion.staleness_of(selector))  # la vista se vuelve a renderizar
    _esperar(navegador, '#calcular').click()
    assert 'resultado' in _texto_aviso(navegador)
    assert 'Ana Quispe' in navegador.find_element(By.ID, 'vista-contenido').text


def test_el_estudiante_solo_ve_sus_resultados(servidor, navegador):
    _iniciar_sesion(navegador, servidor, 'estudiante')
    titulo = _esperar(navegador, '#vista-contenido h1')
    assert titulo.text == 'Mis resultados publicados'
    assert [b.text for b in navegador.find_elements(By.CSS_SELECTOR, '#menu button')] == ['Mis resultados']


def test_cerrar_sesion_elimina_el_token(servidor, navegador):
    _iniciar_sesion(navegador, servidor, 'docente')
    _esperar(navegador, '#vista-contenido h1')
    navegador.find_element(By.ID, 'salir').click()
    _esperar(navegador, '#vista-login')
    assert navegador.execute_script("return sessionStorage.getItem('sistema_academico_token')") is None
