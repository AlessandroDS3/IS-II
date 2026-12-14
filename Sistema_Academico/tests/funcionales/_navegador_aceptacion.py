"""Recorridos funcionales sobre el portal servido por Flask y su API real."""
import json
import os
from pathlib import Path
from uuid import uuid4

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait


def probar(url, entorno):
    opciones = webdriver.ChromeOptions()
    opciones.add_argument('--headless=new')
    opciones.add_argument('--window-size=1365,920')
    with webdriver.Chrome(options=opciones) as web:
        espera = WebDriverWait(web, 20)
        def campo(nombre):
            return web.find_element(By.NAME, nombre)
        def el(id):
            return web.find_element(By.ID, id)
        def escribir(nombre, valor):
            campo(nombre).clear()
            campo(nombre).send_keys(valor)
        def enviar():
            web.find_element(By.CSS_SELECTOR, '#formulario button[type=submit]').click()
        def login(usuario, clave):
            escribir('usuario', usuario)
            escribir('contrasena', clave)
            web.find_element(By.CSS_SELECTOR, '#login button').click()
        def terminado():
            espera.until(lambda _: el('resultado').text or el('mensaje').text)
            assert 'error' not in el('mensaje').get_attribute('class'), el('mensaje').text
        def modulo(nombre):
            web.find_element(By.XPATH, f'//nav/button[text()="{nombre}"]').click()
            espera.until(lambda _: el('titulo').text == nombre)
            terminado()

        web.get(url)
        login('bdd-inexistente', 'incorrecta')
        espera.until(lambda _: 'Usuario o contraseña incorrectos' in el('mensaje').text)
        print('Selenium: rechazo de credenciales incorrectas', flush=True)
        login('coordinador', entorno['clave_coordinador'])
        espera.until(lambda _: el('portal').is_displayed())
        modulos = ['Identidad y acceso', 'Organización académica', 'Banco de preguntas', 'Diseño de evaluaciones',
                   'Evaluación', 'Publicación y ranking']
        assert [b.text for b in el('modulos').find_elements(By.TAG_NAME, 'button')] == modulos
        for nombre in modulos:
            modulo(nombre)
        print('Selenium: navegación y consultas en seis módulos', flush=True)
        modulo('Organización académica')
        codigo = 'WEB' + uuid4().hex[:10]
        Select(el('operacion')).select_by_value('registrar_estudiante')
        for clave, valor in {'codigo': codigo, 'nombres': 'Selenium', 'apellidos': 'Prueba'}.items():
            escribir(clave, valor)
        enviar()
        espera.until(lambda _: 'Cambios guardados' in el('mensaje').text)
        Select(el('operacion')).select_by_value('estudiantes')
        terminado()
        escribir('q', codigo)
        enviar()
        espera.until(lambda _: codigo in el('resultado').text)
        assert len(el('resultado').find_elements(By.CSS_SELECTOR, 'tbody tr')) == 1
        print('Selenium: alta y búsqueda del estudiante recién registrado', flush=True)
        web.refresh()
        espera.until(lambda _: el('portal').is_displayed())
        assert not web.get_cookies()
        el('salir').click()
        web.refresh()
        espera.until(lambda _: el('login').is_displayed())
        print('Selenium: persistencia de acceso en la pestaña y cierre de sesión', flush=True)
        for rol, nombre in [('docente','Banco de preguntas'), ('estudiante','Publicación y ranking'), ('director','Publicación y ranking')]:
            login(rol, entorno['clave_' + rol])
            espera.until(lambda _: el('portal').is_displayed())
            modulo(nombre)
            if rol in ('docente', 'estudiante'):
                assert len(el('modulos').find_elements(By.TAG_NAME, 'button')) == 1
            el('salir').click()
        print('Selenium: acceso por rol de docente, estudiante y director', flush=True)


def test_recorrido_del_portal():
    archivo = Path(os.environ['SISTEMA_ENTORNO_ACEPTACION'])
    configuracion = json.loads(archivo.read_text(encoding='utf-8'))
    entorno = {variable['key']: variable['value'] for variable in configuracion['values']}
    probar(entorno['baseUrl'], entorno)
