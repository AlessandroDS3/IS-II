"""Adaptadores en memoria de los puertos de cada módulo (dobles de prueba tipo *Fake*).

Permiten ejecutar la API completa SIN MySQL: los servicios de aplicación y las reglas de dominio son los
reales; solo se reemplaza la persistencia. Se usan en:
- las pruebas de aceptación BDD de la API (tests/api);
- el servidor de demostración para ejecutar las colecciones Postman (demo/servidor_demo.py).

Las cuentas de demostración y su contraseña están en CUENTAS_DEMO (solo para este entorno).
"""
import itertools
import json
from copy import deepcopy
from datetime import date, datetime
from decimal import Decimal

from compartido.aplicacion.eventos import BusEventos
from compartido.presentacion.servicios_web import ServiciosWeb
from modulos.banco_preguntas.aplicacion.autoria_preguntas_app_service import AutoriaPreguntasAppService
from modulos.banco_preguntas.aplicacion.pregunta_app_service import PreguntaAppService
from modulos.diseno_evaluaciones.aplicacion.diseno_examen_app_service import DisenoExamenAppService
from modulos.diseno_evaluaciones.aplicacion.simulacro_app_service import SimulacroAppService
from modulos.evaluacion.aplicacion.calculo_resultado_app_service import CalculoResultadoAppService
from modulos.evaluacion.aplicacion.importacion_cartillas_app_service import ImportacionCartillasAppService
from modulos.evaluacion.aplicacion.revision_lecturas_app_service import RevisionLecturasAppService
from modulos.identidad_acceso.aplicacion.cuenta_usuario_app_service import CuentaUsuarioAppService
from modulos.identidad_acceso.aplicacion.gestion_usuarios_app_service import GestionUsuariosAppService
from modulos.identidad_acceso.contrato import RolesAsignados
from modulos.identidad_acceso.infraestructura.protector_credenciales_werkzeug import ProtectorCredencialesWerkzeug
from modulos.organizacion_academica.aplicacion.estudiante_app_service import EstudianteAppService
from modulos.organizacion_academica.aplicacion.organizacion_app_service import OrganizacionAppService
from modulos.organizacion_academica.aplicacion.panel_pendientes_app_service import PanelPendientesAppService
from modulos.organizacion_academica.aplicacion.perfiles_docentes_app_service import PerfilesDocentesAppService
from modulos.publicacion_ranking.aplicacion.publicacion_examen_app_service import PublicacionExamenAppService
from modulos.publicacion_ranking.aplicacion.resultados_estudiante_app_service import ResultadosEstudianteAppService

CONTRASENA_DEMO = 'Demo-2026'
CUENTAS_DEMO = {'coordinador': ['COORDINADOR'], 'director': ['DIRECTOR'], 'docente': ['DOCENTE'], 'estudiante': ['ESTUDIANTE']}
PENALIZACION = Decimal('-0.25')


def _datos_iniciales():
    return {
        'usuarios': {}, 'docentes': set(),
        'areas': {1: {'id_area': 1, 'nombre': 'Ingenierías', 'estado': 'ACTIVO'},
                  2: {'id_area': 2, 'nombre': 'Biomédicas', 'estado': 'ACTIVO'},
                  3: {'id_area': 3, 'nombre': 'Sociales', 'estado': 'INACTIVO'}},
        'ciclos': {1: {'id_ciclo': 1, 'nombre': 'Ciclo 2026-II', 'estado': 'ACTIVO'}},
        'estudiantes': {
            1: {'id_estudiante': 1, 'codigo_estudiante': 'E001', 'nombres': 'Ana', 'apellidos': 'Quispe', 'dni': '70000001',
                'email': None, 'telefono': None, 'estado': 'ACTIVO', 'id_usuario': 4},
            2: {'id_estudiante': 2, 'codigo_estudiante': 'E002', 'nombres': 'Luis', 'apellidos': 'Mamani', 'dni': '70000002',
                'email': None, 'telefono': None, 'estado': 'ACTIVO', 'id_usuario': None}},
        'materias': [{'id_materia': 1, 'nombre': 'Álgebra', 'eje': 'Matemática'}, {'id_materia': 2, 'nombre': 'Física', 'eje': 'Ciencias'}],
        'preguntas': {
            1: {'id_pregunta': 1, 'estado': 'REVISION', 'id_materia': 1, 'materia': 'Álgebra', 'id_version': 11, 'enunciado': '¿Cuánto es 2x si x=3?',
                'respuesta_correcta': 'B', 'autor': 'Docente Demo', 'id_autor': 3},
            2: {'id_pregunta': 2, 'estado': 'REVISION', 'id_materia': 2, 'materia': 'Física', 'id_version': 21, 'enunciado': 'Unidad de fuerza en el SI',
                'respuesta_correcta': 'A', 'autor': 'Docente Demo', 'id_autor': 3},
            3: {'id_pregunta': 3, 'estado': 'APROBADA', 'id_materia': 1, 'materia': 'Álgebra', 'id_version': 31, 'enunciado': 'Raíz de x²=9 positiva',
                'respuesta_correcta': 'C', 'autor': 'Docente Demo', 'id_autor': 3}},
        'revisiones_pregunta': [],
        'simulacros': {1: {'id_simulacro': 1, 'nombre': 'Simulacro de diciembre', 'fecha': date(2026, 12, 10), 'estado': 'ABIERTO', 'id_ciclo': 1}},
        'examenes': {
            10: {'id_examen': 10, 'id_simulacro': 1, 'id_area': 1, 'nombre': 'Examen Ingenierías', 'fecha_programada': date(2026, 12, 10),
                 'estado': 'APROBADO', 'admite_preguntas': 0},
            11: {'id_examen': 11, 'id_simulacro': 1, 'id_area': 2, 'nombre': 'Examen Biomédicas', 'fecha_programada': date(2026, 12, 10),
                 'estado': 'BORRADOR', 'admite_preguntas': 1}},
        'versiones': {100: {'id_version': 100, 'id_examen': 10, 'codigo': 'A'}},
        'claves': {100: {1: 'A', 2: 'B', 3: 'C'}},
        'cartillas': {
            500: {'id_cartilla': 500, 'id_examen': 10, 'id_version': 100, 'id_estudiante': 1, 'estado': 'VALIDADA'},
            501: {'id_cartilla': 501, 'id_examen': 10, 'id_version': 100, 'id_estudiante': 2, 'estado': 'REVISAR'}},
        'respuestas': {
            5001: {'id_respuesta_detectada': 5001, 'id_cartilla': 500, 'numero_pregunta': 1, 'respuesta_detectada': 'A', 'requiere_revision': 0, 'id_materia': 1},
            5002: {'id_respuesta_detectada': 5002, 'id_cartilla': 500, 'numero_pregunta': 2, 'respuesta_detectada': 'B', 'requiere_revision': 0, 'id_materia': 1},
            5003: {'id_respuesta_detectada': 5003, 'id_cartilla': 500, 'numero_pregunta': 3, 'respuesta_detectada': 'D', 'requiere_revision': 0, 'id_materia': 2},
            5011: {'id_respuesta_detectada': 5011, 'id_cartilla': 501, 'numero_pregunta': 1, 'respuesta_detectada': 'A', 'requiere_revision': 0, 'id_materia': 1},
            5012: {'id_respuesta_detectada': 5012, 'id_cartilla': 501, 'numero_pregunta': 2, 'respuesta_detectada': 'AB', 'requiere_revision': 1, 'id_materia': 1},
            5013: {'id_respuesta_detectada': 5013, 'id_cartilla': 501, 'numero_pregunta': 3, 'respuesta_detectada': 'C', 'requiere_revision': 0, 'id_materia': 2}},
        'correcciones': {},
        'cargas': {
            900: {'id': 900, 'examen_id': 10, 'nombre_archivo': 'lote1_p1.jpg', 'pagina': 1, 'estado': 'REGISTRADA', 'creada_en': datetime(2026, 12, 10, 9, 0),
                  'lectura_json': json.dumps({'codigo': 'E001', 'version': 'A', 'respuestas': ['A', 'B', 'D']}), 'error_texto': None,
                  'estudiante_id': 1, 'version_id': 100, 'cartilla_id': 500, 'motivo_descarte': None, 'ruta_imagen': 'privado/lote1_p1.jpg'},
            901: {'id': 901, 'examen_id': 10, 'nombre_archivo': 'lote1_p2.jpg', 'pagina': 2, 'estado': 'REGISTRADA', 'creada_en': datetime(2026, 12, 10, 9, 0),
                  'lectura_json': json.dumps({'codigo': 'E002', 'version': 'A', 'respuestas': ['A', 'AB', 'C']}), 'error_texto': None,
                  'estudiante_id': 2, 'version_id': 100, 'cartilla_id': 501, 'motivo_descarte': None, 'ruta_imagen': 'privado/lote1_p2.jpg'}},
        'resultados': {}, 'publicaciones': {},
    }


class AlmacenDemo:
    """Estado compartido por los adaptadores (equivale a la base de datos)."""

    def __init__(self, protector):
        self.datos = deepcopy(_datos_iniciales())
        self.ids = itertools.count(1000)
        clave = protector.generar_hash(CONTRASENA_DEMO)
        for id_usuario, (usuario, roles) in enumerate(CUENTAS_DEMO.items(), start=1):
            self.datos['usuarios'][id_usuario] = {'id_usuario': id_usuario, 'username': usuario, 'password_hash': clave,
                                                  'nombres': usuario.capitalize(), 'apellidos': 'Demo', 'estado': 'ACTIVO', 'roles': list(roles)}
        self.datos['docentes'].add(3)

    def siguiente_id(self):
        return next(self.ids)

    def __getitem__(self, clave):
        return self.datos[clave]


# ---------------------------------------------------------------- Identidad y Acceso
class CuentasEnMemoria:
    def __init__(self, almacen):
        self.a = almacen

    def buscar_por_nombre(self, nombre):
        u = next((u for u in self.a['usuarios'].values() if u['username'] == nombre), None)
        if not u:
            return None
        return {'id': u['id_usuario'], 'usuario': u['username'], 'nombre': u['nombres'], 'password_hash': u['password_hash'],
                'activa': u['estado'] == 'ACTIVO', 'roles': list(u['roles'])}

    def listar(self):
        return [{k: v for k, v in u.items() if k != 'password_hash'} | {'roles': ', '.join(sorted(u['roles']))}
                for u in sorted(self.a['usuarios'].values(), key=lambda u: u['username'])]

    def crear(self, datos, hash_clave, roles):
        if any(u['username'] == datos['username'] for u in self.a['usuarios'].values()):
            raise ValueError('El nombre de usuario ya está registrado.')
        id_usuario = self.a.siguiente_id()
        self.a['usuarios'][id_usuario] = {'id_usuario': id_usuario, 'username': datos['username'], 'password_hash': hash_clave,
                                          'nombres': datos['nombres'], 'apellidos': datos['apellidos'], 'estado': 'ACTIVO', 'roles': list(roles)}
        return id_usuario

    def _cuenta(self, id_usuario):
        if id_usuario not in self.a['usuarios']:
            raise ValueError('La cuenta no existe.')
        return self.a['usuarios'][id_usuario]

    def estado(self, id_usuario, estado, director):
        self._cuenta(id_usuario)['estado'] = estado

    def cambiar_roles(self, id_usuario, roles, director):
        self._cuenta(id_usuario)['roles'] = list(roles)


# ---------------------------------------------------------------- Organización Académica
class OrganizacionEnMemoria:
    """Implementa IEstudianteRepositorio, IOrganizacionRepositorio, IConsultaOrganizacion y el perfil docente."""

    def __init__(self, almacen):
        self.a = almacen

    # estudiantes
    def guardar(self, e):
        if any(x['codigo_estudiante'] == e['codigo'] for x in self.a['estudiantes'].values()):
            raise ValueError('El código del estudiante ya está registrado.')
        id_estudiante = self.a.siguiente_id()
        self.a['estudiantes'][id_estudiante] = {'id_estudiante': id_estudiante, 'codigo_estudiante': e['codigo'], 'nombres': e['nombres'],
                                                'apellidos': e['apellidos'], 'dni': e['dni'], 'email': e['email'], 'telefono': e['telefono'],
                                                'estado': 'ACTIVO', 'id_usuario': None}
        return id_estudiante

    def buscar_por_id(self, id_estudiante):
        return self.a['estudiantes'].get(id_estudiante)

    def listar(self, filtros=None):
        if filtros is None:  # IOrganizacionRepositorio.listar()
            return {'areas': list(self.a['areas'].values()), 'ciclos': list(self.a['ciclos'].values()), 'materias': self.a['materias']}
        q = filtros.get('busqueda', '').lower()
        return [e for e in sorted(self.a['estudiantes'].values(), key=lambda e: (e['apellidos'], e['nombres']))
                if q in f"{e['codigo_estudiante']} {e['nombres']} {e['apellidos']}".lower()]

    def actualizar(self, id_estudiante, datos, *extra):
        e = self.a['estudiantes'][id_estudiante]
        e.update(codigo_estudiante=datos['codigo'], **{k: datos[k] for k in ('nombres', 'apellidos', 'dni', 'email', 'telefono')})
        return 1

    def cambiar_estado(self, id_estudiante, estado):
        if id_estudiante not in self.a['estudiantes']:
            return 0
        self.a['estudiantes'][id_estudiante]['estado'] = estado
        return 1

    def consultar_asignaciones(self, id_estudiante):
        return [], [], list(self.a['areas'].values()), []

    def cambiar_asignacion(self, *args):
        return None

    def vincular_cuenta(self, id_estudiante, nombre_usuario):
        return None

    # IConsultaOrganizacion
    def areas(self, solo_activas=False):
        return [dict(a) for a in sorted(self.a['areas'].values(), key=lambda a: a['nombre']) if not solo_activas or a['estado'] == 'ACTIVO']

    def ciclos(self, solo_activos=False):
        return [dict(c) for c in self.a['ciclos'].values() if not solo_activos or c['estado'] == 'ACTIVO']

    def nombres_areas(self, ids):
        return {i: self.a['areas'][i]['nombre'] for i in ids if i in self.a['areas']}

    def nombres_ciclos(self, ids):
        return {i: self.a['ciclos'][i]['nombre'] for i in ids if i in self.a['ciclos']}

    def cuenta_vinculada_a_estudiante(self, id_usuario):
        return any(e['id_usuario'] == id_usuario for e in self.a['estudiantes'].values())

    # perfil docente (suscrito al evento RolesAsignados)
    def asegurar(self, id_usuario):
        self.a['docentes'].add(id_usuario)


# ---------------------------------------------------------------- Banco de Preguntas
class BancoEnMemoria:
    def __init__(self, almacen):
        self.a = almacen

    def preguntas(self, *args):
        if len(args) == 4 and not isinstance(args[0], str):  # IAutoriaPreguntasRepositorio.preguntas(usuario, estado, materia, examen)
            usuario, estado, materia, _ = args
            return [p for p in self.a['preguntas'].values() if p['id_autor'] == usuario and (not estado or p['estado'] == estado)
                    and (not materia or p['id_materia'] == materia)]
        estado, materia = args[0], args[1]
        filas = [p for p in self.a['preguntas'].values() if (not estado or p['estado'] == estado) and (not materia or p['id_materia'] == materia)]
        return filas, self.a['materias'], list(self.a['areas'].values()), []

    def revisar(self, pregunta_id, version_id, aprobar, observacion, usuario_id):
        pregunta = self.a['preguntas'].get(pregunta_id)
        if not pregunta or pregunta['estado'] != 'REVISION':
            raise ValueError('La pregunta no está pendiente de revisión.')
        if pregunta['id_version'] != version_id:
            raise ValueError('La pregunta cambió mientras la revisabas; vuelve a abrirla.')
        pregunta['estado'] = 'APROBADA' if aprobar else 'BORRADOR'
        self.a['revisiones_pregunta'].append({'pregunta': pregunta_id, 'aprobada': aprobar, 'observacion': observacion, 'por': usuario_id})

    def catalogos(self, usuario):
        return self.a['materias'], []

    def obtener(self, usuario, pregunta, version=None):
        p = self.a['preguntas'].get(pregunta)
        return p if p and p['id_autor'] == usuario else None

    def estadisticas(self, usuario):
        return [{'estado': e, 'cantidad': sum(1 for p in self.a['preguntas'].values() if p['id_autor'] == usuario and p['estado'] == e)}
                for e in ('BORRADOR', 'REVISION', 'APROBADA')]

    def preguntas_en_revision(self):
        return sum(1 for p in self.a['preguntas'].values() if p['estado'] == 'REVISION')


# ---------------------------------------------------------------- Diseño de Evaluaciones
class DisenoEnMemoria:
    """Implementa ISimulacroRepositorio, IExamenRepositorio, IDisenoExamenRepositorio e ICatalogoExamenes."""

    def __init__(self, almacen, organizacion):
        self.a = almacen
        self.organizacion = organizacion

    def simulacros(self):
        return [dict(s) for s in self.a['simulacros'].values()], [dict(e) for e in self.a['examenes'].values()]

    def crear_simulacro(self, datos, usuario_id):
        if datos['ciclo'] not in self.a['ciclos']:
            raise ValueError('El ciclo seleccionado no está activo.')
        id_simulacro = self.a.siguiente_id()
        self.a['simulacros'][id_simulacro] = {'id_simulacro': id_simulacro, 'nombre': datos['nombre'], 'fecha': datos['fecha'],
                                              'estado': 'ABIERTO', 'id_ciclo': datos['ciclo']}
        for area in datos['areas']:
            self.crear_examen({'nombre': f"{datos['nombre']} - área {area}", 'fecha': datos['fecha'], 'simulacro': id_simulacro, 'area': area}, usuario_id)

    def agregar_areas(self, simulacro, areas, usuario_id):
        return None

    def crear_examen(self, datos, usuario_id):
        if datos['simulacro'] not in self.a['simulacros']:
            raise ValueError('El simulacro no existe.')
        if any(e['id_simulacro'] == datos['simulacro'] and e['id_area'] == datos['area'] for e in self.a['examenes'].values()):
            raise ValueError('Ya existe un examen para esa área en el simulacro.')
        id_examen = self.a.siguiente_id()
        self.a['examenes'][id_examen] = {'id_examen': id_examen, 'id_simulacro': datos['simulacro'], 'id_area': datos['area'],
                                         'nombre': datos['nombre'], 'fecha_programada': datos['fecha'], 'estado': 'BORRADOR', 'admite_preguntas': 0}

    def contexto_examen(self, examen):
        e = self.a['examenes'].get(examen)
        if not e:
            return None
        s = self.a['simulacros'][e['id_simulacro']]
        return dict(e, area=self.organizacion.nombres_areas([e['id_area']]).get(e['id_area'], ''), simulacro=s['nombre'],
                    estado_aplicacion=s['estado'])

    def abrir_aplicacion(self, simulacro, examen=0):
        return self.contexto_examen(examen)

    def resumen_examen(self, examen):
        cartillas = [c for c in self.a['cartillas'].values() if c['id_examen'] == examen]
        resultados = [r for r in self.a['resultados'].values() if r['id_examen'] == examen]
        return {'preguntas_revision': sum(1 for p in self.a['preguntas'].values() if p['estado'] == 'REVISION'),
                'cargas_pendientes': 0, 'cartillas_revision': sum(1 for c in cartillas if c['estado'] != 'VALIDADA'),
                'cartillas': len(cartillas), 'resultados': len(resultados),
                'calculos_revision': sum(1 for r in resultados if r['estado'] == 'CALCULADO'),
                'por_publicar': sum(1 for r in resultados if r['estado'] == 'REVISADO'), 'publicado': examen in self.a['publicaciones']}

    def habilitar_preguntas(self, examen, habilitar):
        if examen not in self.a['examenes']:
            raise ValueError('Selecciona un examen válido.')
        self.a['examenes'][examen]['admite_preguntas'] = int(habilitar)

    def consultar(self, examen):
        from types import SimpleNamespace
        actual = self.contexto_examen(examen)
        versiones = [v for v in self.a['versiones'].values() if v['id_examen'] == examen]
        claves = [{'id_version': v['id_version'], 'respuestas': self.a['claves'].get(v['id_version'], {})} for v in versiones]
        return SimpleNamespace(examenes=self.examenes(), actual=actual, preguntas=[], versiones=versiones, claves=claves)

    def distribucion(self, examen):
        return []

    def configurar(self, *args):
        return None

    def crear_clave(self, version, respuestas, motivo, usuario):
        if version not in self.a['versiones']:
            raise ValueError('La versión no existe.')
        self.a['claves'][version] = dict(respuestas)

    # ICatalogoExamenes
    def examenes(self, por_fecha=False):
        filas = []
        for e in sorted(self.a['examenes'].values(), key=lambda e: e['id_examen'], reverse=True):
            s = self.a['simulacros'][e['id_simulacro']]
            filas.append(dict(e, area=self.organizacion.nombres_areas([e['id_area']]).get(e['id_area'], ''),
                              simulacro=s['nombre'], estado_simulacro=s['estado']))
        return filas


# ---------------------------------------------------------------- Evaluación
class EvaluacionEnMemoria:
    """Implementa ICargasOMR, IRevisionLecturasRepositorio, ICalculoRepositorio e IPendientesEvaluacion."""

    def __init__(self, almacen):
        self.a = almacen

    # cargas OMR
    def listar(self, examen_id, pagina=1, estado=''):
        return [dict(c) for c in self.a['cargas'].values() if c['examen_id'] == examen_id and (not estado or c['estado'] == estado)]

    def resumen(self, examen_id):
        cargas = self.listar(examen_id)
        return {estado: sum(1 for c in cargas if c['estado'] == estado) for estado in sorted({c['estado'] for c in cargas})}

    def obtener(self, entrada_id):
        carga = self.a['cargas'].get(entrada_id)
        return dict(carga) if carga else None

    def historial(self, entrada_id):
        return []

    def opciones_identificacion(self, examen_id):
        return [], []

    # revisión de lecturas
    def _vigentes(self, examen):
        return {c['id_cartilla']: c for c in self.a['cartillas'].values() if c['id_examen'] == examen}

    def lecturas(self, examen):
        cartillas = self._vigentes(examen)
        estudiantes = self.a['estudiantes']
        return [dict(r, estudiante=f"{estudiantes[cartillas[r['id_cartilla']]['id_estudiante']]['nombres']}",
                     estado_cartilla=cartillas[r['id_cartilla']]['estado'], correccion=self.a['correcciones'].get(r['id_respuesta_detectada']))
                for r in self.a['respuestas'].values() if r['id_cartilla'] in cartillas]

    def historial_lecturas(self, examen):
        return []

    def corregir(self, respuesta_id, resolucion, marca, motivo, usuario):
        if respuesta_id not in self.a['respuestas']:
            raise ValueError('La respuesta no existe.')
        self.a['correcciones'][respuesta_id] = {'resolucion': resolucion, 'marca': marca, 'motivo': motivo, 'por': usuario}

    def validar_cartilla(self, cartilla_id):
        cartilla = self.a['cartillas'].get(cartilla_id)
        if not cartilla:
            raise ValueError('La cartilla no existe.')
        pendientes = [r for r in self.a['respuestas'].values()
                      if r['id_cartilla'] == cartilla_id and r['requiere_revision'] and r['id_respuesta_detectada'] not in self.a['correcciones']]
        if pendientes:
            raise ValueError('Resuelve las lecturas que requieren revisión antes de validar la cartilla.')
        cartilla['estado'] = 'VALIDADA'

    def resultados(self, examen):
        return [r for r in self.a['resultados'].values() if r['id_examen'] == examen]

    def resultado(self, examen, resultado):
        r = self.a['resultados'].get(resultado)
        return r if r and r['id_examen'] == examen else None

    def detalle_coordinador(self, resultado):
        return self.a['resultados'][resultado]['detalle'] if resultado in self.a['resultados'] else []

    def revisar_resultado(self, resultado, usuario):
        r = self.a['resultados'].get(resultado)
        if not r or r['estado'] != 'CALCULADO':
            raise ValueError('Solo se revisan resultados calculados.')
        r['estado'] = 'REVISADO'

    # cálculo (la regla de calificación llega inyectada desde la aplicación)
    def _filas(self, cartilla):
        clave = self.a['claves'][cartilla['id_version']]
        filas = []
        for r in sorted((r for r in self.a['respuestas'].values() if r['id_cartilla'] == cartilla['id_cartilla']), key=lambda r: r['numero_pregunta']):
            correccion = self.a['correcciones'].get(r['id_respuesta_detectada']) or {}
            filas.append({'id_examen_pregunta': r['numero_pregunta'], 'id_version_pregunta': r['numero_pregunta'], 'puntaje': Decimal(1),
                          'id_materia': r['id_materia'], 'id_respuesta_detectada': r['id_respuesta_detectada'], 'lectura': r['respuesta_detectada'],
                          'id_correccion': 1 if correccion else None, 'resolucion': correccion.get('resolucion'),
                          'corregida': correccion.get('marca'), 'clave': clave[r['numero_pregunta']]})
        return filas

    def calcular(self, examen, usuario, calificador):
        if self.a['examenes'].get(examen, {}).get('estado') != 'APROBADO':
            raise ValueError('El examen debe estar aprobado.')
        validadas = [c for c in self._vigentes(examen).values() if c['estado'] == 'VALIDADA']
        if not validadas:
            raise ValueError('No hay cartillas vigentes validadas.')
        con_resultado = {r['id_cartilla'] for r in self.a['resultados'].values()}
        nuevas = [c for c in validadas if c['id_cartilla'] not in con_resultado]
        for cartilla in nuevas:
            desglose = calificador(self._filas(cartilla), PENALIZACION)
            estudiante = self.a['estudiantes'][cartilla['id_estudiante']]
            id_resultado = self.a.siguiente_id()
            self.a['resultados'][id_resultado] = {
                'id_resultado': id_resultado, 'id_examen': examen, 'id_cartilla': cartilla['id_cartilla'], 'id_estudiante': estudiante['id_estudiante'],
                'estudiante': f"{estudiante['nombres']} {estudiante['apellidos']}", 'codigo_estudiante': estudiante['codigo_estudiante'],
                'correctas': desglose.correctas, 'incorrectas': desglose.incorrectas, 'blancos': desglose.blancos,
                'puntaje': desglose.puntaje_total, 'estado': 'CALCULADO',
                'detalle': [{'numero_pregunta': d['id_examen_pregunta'], 'marcada': d['marcada'], 'clave': d['clave'], 'tipo': d['tipo'],
                             'correcta': d['correcta'], 'puntaje': d['obtenido']} for d in desglose.detalles]}
        return len(nuevas)

    # IPendientesEvaluacion
    def lecturas_por_revisar(self):
        return sum(1 for r in self.a['respuestas'].values() if r['requiere_revision'] and r['id_respuesta_detectada'] not in self.a['correcciones'])

    def calculos_por_revisar(self):
        return sum(1 for r in self.a['resultados'].values() if r['estado'] == 'CALCULADO')

    def resultados_por_publicar(self):
        return sum(1 for r in self.a['resultados'].values() if r['estado'] == 'REVISADO')


# ---------------------------------------------------------------- Publicación y Ranking
class PublicacionEnMemoria:
    """Implementa IPublicacionRepositorio e IResultadosEstudianteRepositorio."""

    def __init__(self, almacen):
        self.a = almacen

    def publicar(self, examen, usuario):
        resultados = [r for r in self.a['resultados'].values() if r['id_examen'] == examen]
        if not resultados or any(r['estado'] != 'REVISADO' for r in resultados):
            raise ValueError('Todos los resultados del examen deben estar revisados antes de publicar.')
        for r in resultados:
            r['estado'] = 'PUBLICADO'
        self.a['publicaciones'][examen] = {'publicado_por': usuario, 'fecha': datetime(2026, 12, 14, 12, 0)}

    def ranking(self, examen):
        if examen not in self.a['publicaciones']:
            return []
        filas = sorted((r for r in self.a['resultados'].values() if r['id_examen'] == examen), key=lambda r: -r['puntaje'])
        ranking, posicion, anterior = [], 0, None
        for indice, r in enumerate(filas, start=1):
            if r['puntaje'] != anterior:
                posicion, anterior = indice, r['puntaje']
            ranking.append({'posicion': posicion, 'codigo_estudiante': r['codigo_estudiante'], 'estudiante': r['estudiante'],
                            'puntaje': r['puntaje'], 'porcentaje': round(Decimal(100) * r['correctas'] / max(1, len(r['detalle'])), 2),
                            'aciertos': r['correctas'], 'errores': r['incorrectas'], 'en_blanco': r['blancos']})
        return ranking

    def datos_director(self, ciclo):
        from types import SimpleNamespace
        publicados = [r for r in self.a['resultados'].values() if r['estado'] == 'PUBLICADO']
        puntajes = [r['puntaje'] for r in publicados]
        resumen = {'estudiantes': len({r['id_estudiante'] for r in publicados}),
                   'promedio': sum(puntajes) / len(puntajes) if puntajes else 0, 'maximo': max(puntajes, default=0), 'minimo': min(puntajes, default=0)}
        return SimpleNamespace(ciclos=list(self.a['ciclos'].values()), filas=publicados and [{'examen': e, 'participantes': len(publicados)}
                                                                                           for e in self.a['publicaciones']] or [], resumen=resumen)

    def _del_usuario(self, usuario):
        estudiantes = {e['id_estudiante'] for e in self.a['estudiantes'].values() if e['id_usuario'] == usuario}
        return [r for r in self.a['resultados'].values() if r['estado'] == 'PUBLICADO' and r['id_estudiante'] in estudiantes]

    def mis_resultados(self, usuario):
        return [{k: v for k, v in r.items() if k != 'detalle'} for r in self._del_usuario(usuario)]

    def mi_resultado(self, usuario, resultado):
        return next(({k: v for k, v in r.items() if k != 'detalle'} for r in self._del_usuario(usuario) if r['id_resultado'] == resultado), None)

    def detalle(self, usuario, resultado):
        return next((r['detalle'] for r in self._del_usuario(usuario) if r['id_resultado'] == resultado), [])

    def materias(self, usuario, resultado):
        return []


def construir_servicios_demo():
    """ServiciosWeb con los servicios de aplicación reales sobre adaptadores en memoria."""
    protector = ProtectorCredencialesWerkzeug()
    almacen = AlmacenDemo(protector)
    eventos = BusEventos()
    cuentas = CuentasEnMemoria(almacen)
    organizacion = OrganizacionEnMemoria(almacen)
    banco = BancoEnMemoria(almacen)
    diseno = DisenoEnMemoria(almacen, organizacion)
    evaluacion = EvaluacionEnMemoria(almacen)
    publicacion = PublicacionEnMemoria(almacen)
    eventos.suscribir(RolesAsignados, PerfilesDocentesAppService(organizacion).al_asignar_roles)
    servicios = ServiciosWeb(
        acceso=CuentaUsuarioAppService(cuentas, protector),
        usuarios=GestionUsuariosAppService(cuentas, protector, organizacion, eventos),
        estudiantes=EstudianteAppService(organizacion),
        organizacion=OrganizacionAppService(organizacion),
        panel=PanelPendientesAppService(banco, evaluacion),
        simulacros=SimulacroAppService(diseno, diseno, organizacion),
        diseno=DisenoExamenAppService(diseno),
        preguntas=PreguntaAppService(banco),
        autoria=AutoriaPreguntasAppService(banco, diseno, organizacion),
        cartillas=ImportacionCartillasAppService(evaluacion, preparador=None, lector=None, catalogo_examenes=diseno),
        revision_lecturas=RevisionLecturasAppService(evaluacion, diseno),
        calculo=CalculoResultadoAppService(evaluacion),
        publicacion=PublicacionExamenAppService(publicacion, diseno),
        resultados_estudiante=ResultadosEstudianteAppService(publicacion),
    )
    return servicios, almacen


def crear_app_demo():
    """Aplicación Flask completa (web + API) sobre los adaptadores en memoria."""
    from app import crear_app
    servicios, almacen = construir_servicios_demo()
    aplicacion = crear_app(servicios=servicios)
    aplicacion.extensions['almacen_demo'] = almacen
    return aplicacion
