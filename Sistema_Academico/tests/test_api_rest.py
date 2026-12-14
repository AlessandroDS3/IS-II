import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest

from app import crear_app


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.delenv('SISTEMA_DATABASE_URL', raising=False)
    return crear_app().test_client()


@pytest.mark.parametrize('ruta', ['usuarios', 'estudiantes', 'preguntas', 'simulacros', 'lecturas', 'ranking'])
def test_un_cliente_sin_token_recibe_error_json(cliente, ruta):
    respuesta = cliente.get('/api/v1/' + ruta)
    assert respuesta.status_code == 401
    assert respuesta.is_json
    assert respuesta.json['error']
    assert 'Set-Cookie' not in respuesta.headers


def test_token_vencido(cliente):
    ahora = datetime.now(timezone.utc)
    token = jwt.encode({'sub': '1', 'usuario': 'docente', 'iat': ahora - timedelta(hours=1),
                        'exp': ahora - timedelta(minutes=1), 'iss': 'sistema-academico', 'aud': 'api-v1'},
                       cliente.application.secret_key, algorithm='HS256')
    respuesta = cliente.get('/api/v1/usuarios', headers={'Authorization': 'Bearer ' + token})
    assert respuesta.status_code == 401
    assert respuesta.headers['WWW-Authenticate'] == 'Bearer'
    assert 'vencido' in respuesta.json['error']


def test_todas_las_operaciones_tienen_escenarios_postman(cliente):
    contrato = cliente.get('/api/v1/openapi.json').json
    operaciones = {(metodo.upper(), ruta.replace('{id}', '{n}')) for ruta, metodos in contrato['paths'].items()
                   for metodo in metodos}
    carpeta = Path(__file__).resolve().parents[1] / 'postman' / 'colecciones'
    colecciones = sorted(carpeta.glob('*.postman_collection.json'))
    assert len(colecciones) == 6
    cubiertas = set()
    for archivo in colecciones:
        for feature in json.loads(archivo.read_text(encoding='utf-8'))['item']:
            for caso in feature['item']:
                peticion = caso['request']
                ruta = peticion['url'].split('?', 1)[0].removeprefix('{{baseUrl}}/api/v1')
                ruta = re.sub(r'(?<=/)(?:\{\{\w+\}\}|\d+)(?=/|\.|$)', '{n}', ruta)
                cubiertas.add((peticion['method'], ruta))
    assert cubiertas == operaciones
