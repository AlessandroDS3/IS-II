"""Pruebas transversales de la capa web y de exportación (Stefano)."""
import re
from pathlib import Path

import pytest

from app import crear_app
from publicacion_ranking.presentacion.exportacion import celda_segura


class AccesoValido:
    def consultar_cuenta_activa(self, usuario):
        return {'id': 1, 'roles': ['COORDINADOR', 'DIRECTOR']}


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.delenv('SISTEMA_DATABASE_URL', raising=False)
    app = crear_app(servicio_prueba=AccesoValido(), interfaz_clasica=True)
    app.config.update(WTF_CSRF_ENABLED=False)
    cliente = app.test_client()
    with cliente.session_transaction() as sesion:
        sesion.update(usuario='coord', usuario_id=1, nombre='Coord', roles=['COORDINADOR', 'DIRECTOR'])
    return cliente


@pytest.mark.parametrize('metodo, url', [
    ('get', '/coordinador/usuarios'), ('post', '/coordinador/usuarios/2/roles'), ('get', '/coordinador/lecturas'),
    ('post', '/coordinador/lecturas/1/corregir'), ('post', '/coordinador/cartillas/1/validar'),
    ('get', '/coordinador/resultados/1/detalle'), ('post', '/coordinador/resultados/1/revisar'),
    ('post', '/coordinador/resultados/calcular'), ('post', '/coordinador/resultados/publicar'),
    ('get', '/coordinador/reportes'), ('get', '/coordinador/reportes/descargar?examen=1'),
    ('get', '/coordinador/reportes/excel?examen=1'), ('get', '/coordinador/cartillas/1/imagen'),
    ('post', '/coordinador/versiones/1/clave'), ('get', '/director'),
])
def test_sin_base_de_datos_todas_las_rutas_responden_503(cliente, metodo, url):
    assert getattr(cliente, metodo)(url).status_code == 503


def test_sin_sesion_redirige_al_login(monkeypatch):
    monkeypatch.delenv('SISTEMA_DATABASE_URL', raising=False)
    respuesta = crear_app(servicio_prueba=AccesoValido(), interfaz_clasica=True).test_client().get('/coordinador')
    assert respuesta.status_code == 302
    assert respuesta.headers['Location'].endswith('/')


def test_celda_segura_neutraliza_formulas():
    assert celda_segura('=SUMA(A1)') == "'=SUMA(A1)"
    assert celda_segura(' -1') == "' -1"
    assert celda_segura('Ana') == 'Ana'
    assert celda_segura(5) == 5


@pytest.mark.parametrize('url', ['/', '/api/v1/docs', '/api/v1/usuarios', '/recursos/estilos_sistema.css'])
def test_todas_las_respuestas_llevan_cabeceras_de_seguridad(cliente, url):
    cabeceras = cliente.get(url).headers
    assert "script-src 'self';" in cabeceras['Content-Security-Policy']
    assert cabeceras['X-Frame-Options'] == 'DENY'
    assert cabeceras['X-Content-Type-Options'] == 'nosniff'


def test_ninguna_plantilla_usa_scripts_en_linea():
    # La política de contenido los bloquearía en el navegador.
    vistas = Path(__file__).resolve().parents[1] / 'compartido/web/vistas'
    for plantilla in vistas.rglob('*.html'):
        contenido = plantilla.read_text(encoding='utf-8')
        assert not re.search(r'<script(?![^>]*\bsrc=)|\son\w+="', contenido), plantilla.name


def test_salud_informa_si_la_base_de_datos_responde(cliente):
    assert cliente.get('/salud').status_code == 503
    disponible = crear_app(database_url='sqlite+pysqlite:///:memory:').test_client().get('/salud')
    assert (disponible.status_code, disponible.json) == (200, {'estado': 'disponible'})
