"""Mide el acoplamiento de datos entre módulos: tablas/vistas de OTRO módulo usadas en el SQL de cada módulo.

Uso (desde la raíz del repositorio):
    python herramientas/acoplamiento_datos.py            # resumen por módulo
    python herramientas/acoplamiento_datos.py --detalle  # cada archivo y tabla ajena
    python herramientas/acoplamiento_datos.py <ruta a otro Sistema_Academico>
    python herramientas/acoplamiento_datos.py --permisos  # SQL con un usuario MySQL por módulo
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
REFERENCIA = re.compile(r'\b(FROM|JOIN|INTO|UPDATE)\s+`?([a-z_]+)`?', re.IGNORECASE)
ESCRITURA = ('INTO', 'UPDATE')
# SQL con nombre de tabla dinámico (f'INSERT INTO {tabla}...') que la expresión regular no puede ver.
# Revisados a mano: (archivo, tabla, escritura). Las tablas de organizacion_repositorio y del historial de
# estudiantes son propias de Organización. El perfil 'docentes' ya no lo escribe Identidad: lo crea
# Organización al recibir el evento RolesAsignados.
DINAMICAS = {
    'modulos/identidad_acceso/infraestructura/persistencia/gestion_usuarios_repositorio.py': [
        ('coordinadores', True), ('directores', True)],
}
PROCEDIMIENTOS = {'sp_publicar_examen': 'publicacion_ranking', 'sp_registrar_cartilla': 'evaluacion',
                  'sp_finalizar_recalificacion': 'evaluacion'}


def referencias(texto):
    """[(tabla, es_escritura)] por cada aparición de una tabla conocida en FROM/JOIN/INTO/UPDATE."""
    return [(tabla.lower(), clave.upper() in ESCRITURA) for clave, tabla in REFERENCIA.findall(texto) if tabla.lower() in DUENO]


def tablas_usadas(texto):
    return [tabla for tabla, _ in referencias(texto)]


def _carpetas(raiz):
    yield 'compartido', raiz / 'compartido'
    for modulo in PROPIEDAD:
        yield modulo, raiz / 'modulos' / modulo


def medir(raiz=RAIZ):
    """{origen: [(archivo, tabla_ajena, dueño), ...]}: cada referencia SQL a una tabla de otro módulo.
    Para el núcleo compartido toda tabla de negocio es ajena (no debe tener consultas de negocio)."""
    ajenas = defaultdict(list)
    for origen, carpeta in _carpetas(raiz):
        if not carpeta.is_dir():
            continue
        for archivo in sorted(carpeta.rglob('*.py')):
            relativo = archivo.relative_to(raiz).as_posix()
            for tabla, escritura in referencias(archivo.read_text(encoding='utf-8')) + DINAMICAS.get(relativo, []):
                if DUENO[tabla] != origen:
                    ajenas[origen].append((archivo.relative_to(raiz).as_posix(), tabla, DUENO[tabla], escritura))
    return ajenas


def resumen(ajenas):
    """{(origen, dueño): cantidad} — base para la prueba que impide nuevas dependencias de datos."""
    conteo = defaultdict(int)
    for origen, refs in ajenas.items():
        for _, _, dueno, _ in refs:
            conteo[(origen, dueno)] += 1
    return dict(conteo)


def main(raiz=RAIZ):
    ajenas = medir(raiz)
    total = 0
    for origen, _ in _carpetas(raiz):
        refs = ajenas.get(origen, [])
        total += len(refs)
        print(f'{origen:24} {len(refs):3} referencias SQL a tablas de otros módulos')
        if '--detalle' in sys.argv:
            for archivo, tabla, dueno, escritura in refs:
                print(f'    {archivo}: {"ESCRIBE" if escritura else "lee"} {tabla} ({dueno})')
    print(f'{"TOTAL":24} {total:3}')


def script_permisos(raiz=RAIZ, base='sistema_evaluacion', host='localhost'):
    """SQL que crea un usuario MySQL por módulo con permisos completos SOLO sobre sus tablas.

    Lo que aún cruza límites (deuda técnica medida por este script) se otorga explícitamente y queda
    marcado con "-- DEUDA": al eliminar esa dependencia del código, el permiso desaparece del script.
    """
    ajenas = medir(raiz)
    lineas = ['-- Generado con: python herramientas/acoplamiento_datos.py --permisos  (no editar a mano)',
              '-- Un usuario MySQL por módulo: cada uno solo administra las tablas que le pertenecen.',
              '-- Reemplace CAMBIAR_<MODULO> por contraseñas propias antes de ejecutarlo.', '']
    for modulo, tablas in PROPIEDAD.items():
        usuario = f"'sa_{modulo}'@'{host}'"
        lineas += [f'-- ===== {modulo}', f"CREATE USER IF NOT EXISTS {usuario} IDENTIFIED BY 'CAMBIAR_{modulo.upper()}';"]
        for tabla in tablas.split():
            permisos = 'SELECT' if tabla.startswith('vw_') else 'SELECT, INSERT, UPDATE, DELETE'
            lineas.append(f'GRANT {permisos} ON {base}.{tabla} TO {usuario};')
        for procedimiento, dueno in PROCEDIMIENTOS.items():
            if dueno == modulo:
                lineas.append(f'GRANT EXECUTE ON PROCEDURE {base}.{procedimiento} TO {usuario};')
        deuda = {}
        for _, tabla, dueno, escritura in ajenas.get(modulo, []):
            deuda[(tabla, dueno)] = deuda.get((tabla, dueno), False) or escritura
        for (tabla, dueno), escritura in sorted(deuda.items()):
            permiso = 'SELECT, INSERT, UPDATE' if escritura else 'SELECT'
            lineas.append(f'GRANT {permiso} ON {base}.{tabla} TO {usuario};  -- DEUDA: tabla de {dueno}')
        lineas.append('')
    lineas.append('FLUSH PRIVILEGES;')
    return '\n'.join(lineas) + '\n'


if __name__ == '__main__':
    if '--permisos' in sys.argv:
        print(script_permisos(), end='')
        sys.exit(0)
    argumentos = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(Path(argumentos[0]).resolve() if argumentos else RAIZ)
