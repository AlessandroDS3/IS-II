"""Modularización física: cada módulo es dueño de sus tablas (semana 2).

- Ningún módulo ESCRIBE en tablas de otro (lo garantizan además los usuarios MySQL por módulo).
- El núcleo compartido no tiene consultas de negocio.
- Prueba de trinquete: las lecturas cruzadas que quedan (deuda técnica medida) no pueden aumentar
  ni aparecer entre módulos que hoy no dependen entre sí. Al reducirlas, se actualiza la línea base con
  `python herramientas/acoplamiento_datos.py` y docs/semana2/linea_base_acoplamiento.json.
"""
import importlib.util
import json
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('acoplamiento_datos', RAIZ_REPO / 'herramientas' / 'acoplamiento_datos.py')
acoplamiento = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(acoplamiento)
LINEA_BASE = {tuple(clave.split('->')): valor for clave, valor in
              json.loads((RAIZ_REPO / 'docs' / 'semana2' / 'linea_base_acoplamiento.json').read_text(encoding='utf-8')).items()}


def test_cada_tabla_tiene_un_unico_modulo_dueno():
    tablas = [t for lista in acoplamiento.PROPIEDAD.values() for t in lista.split()]
    assert len(tablas) == len(set(tablas))


def test_ningun_modulo_escribe_en_tablas_de_otro():
    escrituras = [ref for refs in acoplamiento.medir().values() for ref in refs if ref[3]]
    assert not escrituras, escrituras


def test_el_nucleo_compartido_no_consulta_tablas_de_negocio():
    assert not acoplamiento.medir().get('compartido')


def test_identidad_no_lee_tablas_de_otros_modulos():
    assert not acoplamiento.medir().get('identidad_acceso')


def test_las_lecturas_cruzadas_no_aumentan():
    actual = acoplamiento.resumen(acoplamiento.medir())
    nuevas = {par: n for par, n in actual.items() if par not in LINEA_BASE}
    aumentos = {par: (LINEA_BASE[par], n) for par, n in actual.items() if par in LINEA_BASE and n > LINEA_BASE[par]}
    assert not nuevas, f'Nueva dependencia de datos entre módulos (use el contrato del dueño): {nuevas}'
    assert not aumentos, f'Aumentaron las lecturas de tablas ajenas (antes, ahora): {aumentos}'


def test_el_script_de_permisos_versionado_esta_al_dia():
    versionado = (RAIZ_REPO / 'Sistema_Academico' / 'migraciones' / 'permisos_por_modulo.sql').read_text(encoding='utf-8')
    assert versionado == acoplamiento.script_permisos()
