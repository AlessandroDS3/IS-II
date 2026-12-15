"""Pruebas del arranque del Sistema Académico y de su estado de salud."""
import runpy
import sys

from flask import Flask
import pytest
from sqlalchemy.engine import URL

from app import crear_app
import run


@pytest.mark.parametrize('portal_rest', [False, True])
def test_wsgi_abre_la_interfaz_configurada(monkeypatch, portal_rest):
    monkeypatch.setenv('SISTEMA_MYSQL_PASSWORD', 'clave-de-prueba')
    monkeypatch.setenv('SISTEMA_MYSQL_PORT', '3306')
    monkeypatch.setenv('SISTEMA_PORTAL_REST', '1' if portal_rest else '0')

    aplicacion = runpy.run_module('wsgi')['app']
    respuesta = aplicacion.test_client().get('/')

    assert respuesta.status_code == 200
    assert (b'/recursos/portal/portal.js' in respuesta.data) is portal_rest


def test_wsgi_requiere_configuracion_mysql(monkeypatch, tmp_path):
    monkeypatch.delenv('SISTEMA_MYSQL_PASSWORD', raising=False)
    monkeypatch.setattr(run, 'ARCHIVO_CLAVE', tmp_path / 'mysql_clave.local')

    with pytest.raises(RuntimeError, match='SISTEMA_MYSQL_PASSWORD'):
        runpy.run_module('wsgi')


def test_salud_devuelve_503_cuando_la_base_configurada_no_responde(tmp_path):
    url = URL.create('sqlite+pysqlite', database=str(tmp_path / 'inexistente' / 'sistema.db'))
    cliente = crear_app(database_url=url).test_client()

    respuesta = cliente.get('/salud')

    assert (respuesta.status_code, respuesta.json) == (503, {'estado': 'sin base de datos'})


@pytest.mark.parametrize('opciones, portal_rest', [([], False), (['--portal-rest'], True)])
def test_arranque_local_respeta_la_opcion_del_portal(monkeypatch, opciones, portal_rest):
    monkeypatch.setenv('SISTEMA_MYSQL_PASSWORD', 'clave-de-prueba')
    monkeypatch.setenv('SISTEMA_MYSQL_PORT', '3306')
    monkeypatch.setenv('SISTEMA_HOST', '127.0.0.1')
    monkeypatch.setenv('SISTEMA_PORT', '5050')
    monkeypatch.setattr(sys, 'argv', ['run.py', *opciones])
    monkeypatch.setattr(run, 'comprobar_conexion', lambda url: True)
    capturas = []

    def capturar_arranque(aplicacion, **opciones_servidor):
        capturas.append((aplicacion.test_client().get('/'), opciones_servidor))

    monkeypatch.setattr(Flask, 'run', capturar_arranque)

    assert run.main() == 0
    [(respuesta, opciones_servidor)] = capturas
    assert opciones_servidor == {'host': '127.0.0.1', 'port': 5050, 'debug': False}
    assert (b'/recursos/portal/portal.js' in respuesta.data) is portal_rest
