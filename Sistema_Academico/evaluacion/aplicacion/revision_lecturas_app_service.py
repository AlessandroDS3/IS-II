"""Casos de uso del coordinador para revisar lecturas, validar cartillas y revisar resultados."""
from compartido.dominio.letra import LETRAS
from diseno_evaluaciones.api import ICatalogoExamenes
from evaluacion.aplicacion.historial_operadores import historial_con_operadores
from evaluacion.dominio.estado_respuesta import EstadoRespuesta
from evaluacion.dominio.i_revision_lecturas_repositorio import IRevisionLecturasRepositorio
from identidad_acceso.api import IConsultaUsuarios

RESOLUCIONES = tuple(r.value for r in EstadoRespuesta)


class RevisionLecturasAppService:
    def __init__(self, repositorio: IRevisionLecturasRepositorio, catalogo: ICatalogoExamenes | None = None, *,
                 usuarios: IConsultaUsuarios):
        self.repositorio = repositorio
        self.catalogo = catalogo
        self.usuarios = usuarios

    def corregir(self, respuesta, resolucion, marca, motivo, usuario):
        motivo = (motivo or '').strip()
        marca = (marca or '').strip().upper()
        if resolucion not in RESOLUCIONES:
            raise ValueError('Selecciona una resolución válida.')
        es_marca_unica = resolucion == EstadoRespuesta.MARCA_UNICA
        if es_marca_unica and marca not in LETRAS:
            raise ValueError('Selecciona una respuesta de A a E.')
        if not motivo:
            raise ValueError('Indica el motivo de la corrección.')
        self.repositorio.corregir(respuesta, resolucion, marca if es_marca_unica else None, motivo, usuario)

    def examenes(self):
        return self.catalogo.examenes()

    def lecturas(self, examen):
        return self.repositorio.lecturas(examen)

    def historial_lecturas(self, examen):
        return historial_con_operadores(self.repositorio.historial_lecturas(examen), self.usuarios)

    def validar_cartilla(self, cartilla):
        return self.repositorio.validar_cartilla(cartilla)

    def imagen_cartilla(self, cartilla):
        return self.repositorio.imagen_cartilla(cartilla)

    def resultados(self, examen):
        return self.repositorio.resultados(examen)

    def resultado(self, examen, resultado):
        return self.repositorio.resultado(examen, resultado)

    def detalle_coordinador(self, resultado):
        return self.repositorio.detalle_coordinador(resultado)

    def revisar_resultado(self, resultado, usuario):
        return self.repositorio.revisar_resultado(resultado, usuario)
