"""Mide el acoplamiento de datos entre módulos: tablas/vistas de OTRO módulo usadas en el SQL de cada módulo.

Uso (desde la raíz del repositorio):
    python herramientas/acoplamiento_datos.py            # resumen por módulo
    python herramientas/acoplamiento_datos.py --detalle  # cada archivo y tabla ajena
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / 'Sistema_Academico'

# Propiedad de las tablas: cada tabla pertenece a un único contexto delimitado (bounded context).
PROPIEDAD = {
    'identidad_acceso': 'usuarios roles usuario_roles permisos rol_permisos paneles rol_paneles coordinadores directores',
    'organizacion_academica': 'estudiantes docentes areas ejes_tematicos materias docente_materias estudiante_area_historial '
                              'ciclos_preparacion grupos_academicos estudiante_grupo_historial',
    'banco_preguntas': 'preguntas pregunta_versiones alternativas_pregunta temas pregunta_tema revisiones_pregunta '
                       'pregunta_areas pregunta_imagenes vw_banco_preguntas_activo vw_analisis_preguntas',
    'diseno_evaluaciones': 'simulacros examenes versiones_examen examen_ejes distribucion_examen examen_preguntas '
                           'revisiones_clave plantilla_respuestas configuracion_puntaje historial_configuracion_examen '
                           'vw_simulacros_resumen',
    'evaluacion': 'participaciones cartillas procesamiento_cartilla respuestas_detectadas correcciones_manual '
                  'resultados_examen detalle_resultado resultado_materia cargas_omr historial_cargas_omr',
    'publicacion_ranking': 'publicaciones_examen publicacion_resultados tipos_reporte reportes vw_resultados_publicados '
                           'vw_resultados_estudiante vw_ranking_examen vw_ranking_area vw_ranking_materia '
                           'vw_evolucion_estudiante vw_progreso_estudiante vw_progreso_materia_estudiante '
                           'vw_progreso_area_estudiante vw_estadisticas_examen vw_estadisticas_generales '
                           'vw_estadisticas_materia vw_estadisticas_grupo vw_historial_ranking',
}
DUENO = {tabla: modulo for modulo, tablas in PROPIEDAD.items() for tabla in tablas.split()}
REFERENCIA = re.compile(r'\b(?:FROM|JOIN|INTO|UPDATE|EXISTS\s*\(\s*SELECT\s+1\s+FROM)\s+`?([a-z_]+)`?', re.IGNORECASE)


def tablas_usadas(texto):
    return {t.lower() for t in REFERENCIA.findall(texto) if t.lower() in DUENO}


def medir(raiz=RAIZ):
    """{modulo: {(archivo, tabla_ajena, dueño)}} para los repositorios de cada módulo."""
    ajenas = defaultdict(set)
    for modulo in PROPIEDAD:
        for archivo in (raiz / 'modulos' / modulo).rglob('*.py'):
            for tabla in tablas_usadas(archivo.read_text(encoding='utf-8')):
                if DUENO[tabla] != modulo:
                    ajenas[modulo].add((archivo.relative_to(raiz).as_posix(), tabla, DUENO[tabla]))
    return ajenas


def main():
    ajenas = medir()
    total = 0
    for modulo in PROPIEDAD:
        refs = sorted(ajenas.get(modulo, ()))
        total += len(refs)
        print(f'{modulo:24} {len(refs):3} referencias a tablas de otros módulos')
        if '--detalle' in sys.argv:
            for archivo, tabla, dueno in refs:
                print(f'    {archivo}: {tabla} ({dueno})')
    print(f'{"TOTAL":24} {total:3}')


if __name__ == '__main__':
    main()
