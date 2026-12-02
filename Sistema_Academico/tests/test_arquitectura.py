"""Pruebas de arquitectura del monolito modular (fitness functions).

Fallan si alguien reintroduce un smell arquitectónico eliminado en el rediseño:
- dependencia directa entre módulos (solo se permite importar el contrato.py de otro módulo);
- el núcleo compartido dependiendo de detalles internos de un módulo;
- violación de la regla de dependencias de Clean Architecture dentro de un módulo;
- dominio acoplado a frameworks (Flask, SQLAlchemy, OpenCV).
"""
import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MODULOS = sorted(p.name for p in (RAIZ / 'modulos').iterdir() if (p / 'modulo.py').exists())
CAPAS_PROHIBIDAS = {
    'dominio': ('aplicacion', 'infraestructura', 'presentacion'),
    'aplicacion': ('infraestructura', 'presentacion'),
    'infraestructura': ('presentacion',),
}
FRAMEWORKS = ('flask', 'sqlalchemy', 'cv2', 'werkzeug', 'jwt')


def _importaciones(archivo):
    arbol = ast.parse(archivo.read_text(encoding='utf-8'))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            yield nodo.module
        elif isinstance(nodo, ast.Import):
            yield from (alias.name for alias in nodo.names)


def _archivos(carpeta):
    return [a for a in carpeta.rglob('*.py') if '__pycache__' not in a.parts]


def test_existen_los_seis_modulos_del_dominio():
    assert MODULOS == ['banco_preguntas', 'diseno_evaluaciones', 'evaluacion', 'identidad_acceso',
                       'organizacion_academica', 'publicacion_ranking']


@pytest.mark.parametrize('modulo', MODULOS)
def test_cada_modulo_publica_contrato_y_punto_de_entrada(modulo):
    carpeta = RAIZ / 'modulos' / modulo
    assert (carpeta / 'contrato.py').is_file()
    assert (carpeta / 'modulo.py').is_file()
    for capa in ('dominio', 'aplicacion', 'infraestructura', 'presentacion'):
        assert (carpeta / capa).is_dir(), f'{modulo} no tiene la capa {capa}'


@pytest.mark.parametrize('modulo', MODULOS)
def test_un_modulo_solo_usa_el_contrato_de_otros_modulos(modulo):
    violaciones = []
    for archivo in _archivos(RAIZ / 'modulos' / modulo):
        for importado in _importaciones(archivo):
            partes = importado.split('.')
            if partes[0] == 'modulos' and len(partes) > 1 and partes[1] != modulo:
                if partes[2:] != ['contrato']:
                    violaciones.append(f'{archivo.relative_to(RAIZ)} -> {importado}')
    assert not violaciones, 'Dependencias directas entre módulos:\n' + '\n'.join(violaciones)


def test_el_nucleo_compartido_solo_usa_contratos():
    violaciones = [f'{archivo.relative_to(RAIZ)} -> {importado}'
                   for archivo in _archivos(RAIZ / 'compartido') for importado in _importaciones(archivo)
                   if importado.startswith('modulos.') and not importado.endswith('.contrato')]
    assert not violaciones, '\n'.join(violaciones)


@pytest.mark.parametrize('modulo', MODULOS)
def test_regla_de_dependencias_entre_capas(modulo):
    violaciones = []
    for capa, prohibidas in CAPAS_PROHIBIDAS.items():
        for archivo in _archivos(RAIZ / 'modulos' / modulo / capa):
            for importado in _importaciones(archivo):
                partes = importado.split('.')
                if partes[:2] == ['modulos', modulo] and len(partes) > 2 and partes[2] in prohibidas:
                    violaciones.append(f'{archivo.relative_to(RAIZ)} ({capa}) -> {importado}')
    assert not violaciones, '\n'.join(violaciones)


@pytest.mark.parametrize('modulo', MODULOS)
def test_el_dominio_no_depende_de_frameworks(modulo):
    violaciones = [f'{archivo.relative_to(RAIZ)} -> {importado}'
                   for archivo in _archivos(RAIZ / 'modulos' / modulo / 'dominio')
                   for importado in _importaciones(archivo) if importado.split('.')[0] in FRAMEWORKS]
    assert not violaciones, '\n'.join(violaciones)
