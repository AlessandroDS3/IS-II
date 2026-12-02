"""La documentación OpenAPI (code first) es válida y está sincronizada con las rutas reales de la API."""
import importlib.util
from pathlib import Path

import yaml
from openapi_spec_validator import validate

RAIZ_REPO = Path(__file__).resolve().parents[2]
ARCHIVO = RAIZ_REPO / 'Sistema_Academico' / 'presentacion' / 'openapi' / 'openapi.yaml'
_spec = importlib.util.spec_from_file_location('generar_openapi', RAIZ_REPO / 'herramientas' / 'generar_openapi.py')
generador = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(generador)


def test_la_especificacion_es_openapi_3_valida():
    validate(yaml.safe_load(ARCHIVO.read_text(encoding='utf-8')))


def test_el_archivo_versionado_coincide_con_el_codigo():
    assert ARCHIVO.read_text(encoding='utf-8') == generador.texto_openapi(), \
        'Regenere con: python herramientas/generar_openapi.py'


def test_todas_las_rutas_protegidas_declaran_seguridad_bearer():
    documento = yaml.safe_load(ARCHIVO.read_text(encoding='utf-8'))
    publicas = {('/', 'get'), ('/auth/token', 'post'), ('/auth/sesion', 'post'), ('/auth/sesion', 'delete')}
    sin_seguridad = [(ruta, metodo) for ruta, operaciones in documento['paths'].items() for metodo, operacion in operaciones.items()
                     if (ruta, metodo) not in publicas and {'bearerAuth': []} not in operacion.get('security', [])]
    assert not sin_seguridad


def test_swagger_ui_y_especificacion_se_sirven():
    import os
    os.environ.setdefault('SISTEMA_SECRET_KEY', 'prueba-openapi-' + 'x' * 32)
    from demo.memoria import crear_app_demo
    cliente = crear_app_demo().test_client()
    assert cliente.get('/api/v1/openapi.yaml').status_code == 200
    assert b'swagger-ui' in cliente.get('/api/docs').data
