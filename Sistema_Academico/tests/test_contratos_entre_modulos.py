"""Comunicación entre módulos por contratos y eventos (semana 2: modularización física).

Las implementaciones SQL de los puertos publicados se prueban contra SQLite en memoria con solo las tablas
del módulo dueño: si un puerto intentara leer una tabla ajena, la consulta fallaría.
"""
from datetime import date

import pytest
from sqlalchemy import create_engine, text

from compartido.aplicacion.eventos import BusEventos
from modulos.banco_preguntas.infraestructura.persistencia.pendientes_banco_sql import PendientesBancoSQL
from modulos.diseno_evaluaciones.aplicacion.simulacro_app_service import SimulacroAppService
from modulos.diseno_evaluaciones.infraestructura.persistencia.catalogo_examenes_sql import CatalogoExamenesSQL
from modulos.identidad_acceso.aplicacion.gestion_usuarios_app_service import GestionUsuariosAppService
from modulos.identidad_acceso.contrato import RolesAsignados
from modulos.organizacion_academica.aplicacion.panel_pendientes_app_service import PanelPendientesAppService
from modulos.organizacion_academica.aplicacion.perfiles_docentes_app_service import PerfilesDocentesAppService
from modulos.organizacion_academica.infraestructura.persistencia.consulta_organizacion_sql import ConsultaOrganizacionSQL
from modulos.organizacion_academica.infraestructura.persistencia.perfil_docente_sql import PerfilDocenteSQL
from tests.conftest import RepositorioFalso


def _motor(*ddl):
    motor = create_engine('sqlite://')
    with motor.begin() as conexion:
        for sentencia in ddl:
            conexion.execute(text(sentencia))
    return motor


@pytest.fixture
def motor_organizacion():
    return _motor(
        "CREATE TABLE areas(id_area INTEGER PRIMARY KEY, nombre TEXT, estado TEXT)",
        "CREATE TABLE ciclos_preparacion(id_ciclo INTEGER PRIMARY KEY, nombre TEXT, estado TEXT)",
        "CREATE TABLE estudiantes(id_estudiante INTEGER PRIMARY KEY, id_usuario INTEGER)",
        "CREATE TABLE docentes(id_docente INTEGER PRIMARY KEY, id_usuario INTEGER)",
        "INSERT INTO areas VALUES (1,'Sociales','ACTIVO'),(2,'Biomédicas','INACTIVO'),(3,'Ingenierías','ACTIVO')",
        "INSERT INTO ciclos_preparacion VALUES (7,'Ciclo 2026-I','ACTIVO'),(8,'Ciclo 2025-II','INACTIVO')",
        "INSERT INTO estudiantes VALUES (1, 40)",
    )


def test_consulta_organizacion_solo_usa_sus_tablas(motor_organizacion):
    consulta = ConsultaOrganizacionSQL(motor_organizacion)
    assert [a['nombre'] for a in consulta.areas()] == ['Biomédicas', 'Ingenierías', 'Sociales']
    assert [a['id_area'] for a in consulta.areas(solo_activas=True)] == [3, 1]
    assert consulta.ciclos(solo_activos=True) == [{'id_ciclo': 7, 'nombre': 'Ciclo 2026-I'}]
    assert consulta.nombres_areas([3, 1, None, 3]) == {1: 'Sociales', 3: 'Ingenierías'}
    assert consulta.nombres_areas([]) == {}
    assert consulta.nombres_ciclos([8]) == {8: 'Ciclo 2025-II'}
    assert consulta.cuenta_vinculada_a_estudiante(40) is True
    assert consulta.cuenta_vinculada_a_estudiante(41) is False


def test_catalogo_de_examenes_completa_el_area_por_el_contrato_de_organizacion():
    motor_diseno = _motor(
        "CREATE TABLE simulacros(id_simulacro INTEGER PRIMARY KEY, nombre TEXT, estado TEXT)",
        "CREATE TABLE examenes(id_examen INTEGER PRIMARY KEY, id_simulacro INTEGER, id_area INTEGER, nombre TEXT, "
        "fecha_programada TEXT, estado TEXT, admite_preguntas INTEGER)",
        "INSERT INTO simulacros VALUES (1,'Simulacro 1','ABIERTO')",
        "INSERT INTO examenes VALUES (10,1,3,'Examen Ingenierías','2026-05-01','APROBADO',0),"
        "(11,1,1,'Examen Sociales','2026-06-01','BORRADOR',1)",
    )
    organizacion = RepositorioFalso(nombres_areas={1: 'Sociales', 3: 'Ingenierías'})
    catalogo = CatalogoExamenesSQL(motor_diseno, organizacion)
    examenes = catalogo.examenes()
    assert [(e['id_examen'], e['area'], e['simulacro']) for e in examenes] == [
        (11, 'Sociales', 'Simulacro 1'), (10, 'Ingenierías', 'Simulacro 1')]
    assert [e['id_examen'] for e in catalogo.examenes(por_fecha=True)] == [11, 10]


def test_pendientes_del_banco_cuenta_solo_preguntas_en_revision():
    motor = _motor("CREATE TABLE preguntas(id_pregunta INTEGER PRIMARY KEY, estado TEXT)",
                   "INSERT INTO preguntas VALUES (1,'REVISION'),(2,'APROBADA'),(3,'REVISION')")
    assert PendientesBancoSQL(motor).preguntas_en_revision() == 2


def test_el_panel_compone_los_pendientes_de_cada_modulo_dueno():
    banco = RepositorioFalso(preguntas_en_revision=4)
    evaluacion = RepositorioFalso(lecturas_por_revisar=2, calculos_por_revisar=1, resultados_por_publicar=0)
    assert PanelPendientesAppService(banco, evaluacion).consultar_pendientes() == {
        'preguntas': 4, 'lecturas': 2, 'calculos': 1, 'publicaciones': 0}


def test_listar_simulacros_completa_ciclo_y_area_sin_join():
    simulacros = RepositorioFalso(simulacros=([{'id_simulacro': 1, 'nombre': 'S', 'fecha': date(2026, 5, 1), 'id_ciclo': 7}],
                                              [{'id_examen': 10, 'id_simulacro': 1, 'id_area': 3}]))
    organizacion = RepositorioFalso(nombres_ciclos={7: 'Ciclo 2026-I'}, nombres_areas={3: 'Ingenierías'},
                                    ciclos=['ciclos'], areas=['areas'])
    sims, examenes, ciclos, areas = SimulacroAppService(simulacros, RepositorioFalso(), organizacion).listar()
    assert sims[0]['ciclo'] == 'Ciclo 2026-I'
    assert examenes[0]['area'] == 'Ingenierías'
    assert (ciclos, areas) == (['ciclos'], ['areas'])


class Protector:
    @staticmethod
    def generar_hash(clave):
        return 'hash:' + clave


def test_crear_un_docente_publica_un_evento_y_organizacion_crea_su_perfil(motor_organizacion):
    """Antes Identidad insertaba directamente en la tabla docentes (de Organización Académica)."""
    eventos = BusEventos()
    perfiles = PerfilesDocentesAppService(PerfilDocenteSQL(motor_organizacion))
    eventos.suscribir(RolesAsignados, perfiles.al_asignar_roles)
    cuentas = GestionUsuariosAppService(RepositorioFalso(crear=55), Protector(), RepositorioFalso(), eventos)

    cuentas.crear({'username': 'doc', 'nombres': 'Ana', 'apellidos': 'Paz', 'contrasena': 'clave-1234',
                   'roles': ['DOCENTE']}, False)
    cuentas.crear({'username': 'coord', 'nombres': 'Luis', 'apellidos': 'Rey', 'contrasena': 'clave-1234',
                   'roles': ['COORDINADOR']}, False)
    perfiles.al_asignar_roles(RolesAsignados(55, ('DOCENTE',)))  # idempotente

    with motor_organizacion.connect() as conexion:
        assert conexion.execute(text('SELECT id_usuario FROM docentes')).scalars().all() == [55]


def test_cambiar_roles_de_cuenta_de_estudiante_se_rechaza_por_el_contrato():
    cuentas = GestionUsuariosAppService(RepositorioFalso(), Protector(),
                                        RepositorioFalso(cuenta_vinculada_a_estudiante=True), BusEventos())
    with pytest.raises(ValueError, match='vinculada a un estudiante'):
        cuentas.cambiar_roles(3, ['DOCENTE'], False, 1)
