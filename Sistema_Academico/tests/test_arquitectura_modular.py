"""Reglas de la arquitectura de monolito modular, verificadas sobre los imports del código.

- Un módulo solo usa otro módulo a través de su interfaz pública (`<modulo>.api`).
- `compartido` no depende de ningún módulo de negocio.
- La capa de dominio de cada módulo no depende de su aplicación, infraestructura ni presentación.
"""
import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MODULOS = ('identidad_acceso', 'organizacion_academica', 'banco_preguntas', 'diseno_evaluaciones', 'evaluacion',
           'publicacion_ranking')
CAPAS_EXTERNAS = ('aplicacion', 'infraestructura', 'presentacion')


def _imports(archivo):
    arbol = ast.parse(archivo.read_text(encoding='utf-8'))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            yield nodo.module
        elif isinstance(nodo, ast.Import):
            yield from (alias.name for alias in nodo.names)


def _archivos(paquete):
    return [a for a in (RAIZ / paquete).rglob('*.py') if '__pycache__' not in a.parts]


@pytest.mark.parametrize('modulo', MODULOS)
def test_modulo_usa_otros_modulos_solo_por_su_api(modulo):
    violaciones = []
    for archivo in _archivos(modulo):
        for importado in _imports(archivo):
            raiz = importado.split('.')[0]
            if raiz in MODULOS and raiz != modulo and importado != f'{raiz}.api':
                violaciones.append(f'{archivo.relative_to(RAIZ)} -> {importado}')
    assert not violaciones, '\n'.join(violaciones)


def test_compartido_no_depende_de_modulos():
    violaciones = [f'{a.relative_to(RAIZ)} -> {i}' for a in _archivos('compartido') for i in _imports(a)
                   if i.split('.')[0] in MODULOS]
    assert not violaciones, '\n'.join(violaciones)


@pytest.mark.parametrize('modulo', MODULOS)
def test_dominio_no_depende_de_capas_externas(modulo):
    prohibidos = tuple(f'{modulo}.{capa}' for capa in CAPAS_EXTERNAS)
    violaciones = [f'{a.relative_to(RAIZ)} -> {i}' for a in _archivos(f'{modulo}/dominio') for i in _imports(a)
                   if i.startswith(prohibidos) or i.split('.')[0] in ('flask', 'sqlalchemy')]
    assert not violaciones, '\n'.join(violaciones)
