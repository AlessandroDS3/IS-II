"""Coordina el cálculo inicial de los resultados de un examen."""
from modulos.evaluacion.dominio.calificador_resultados import calificar
from modulos.evaluacion.dominio.i_calculo_repositorio import ICalculoRepositorio


class CalculoResultadoAppService:
    def __init__(self, repositorio: ICalculoRepositorio, calificador=calificar):
        self.repositorio = repositorio
        self.calificador = calificador

    def calcular_resultados(self, examen_id, usuario_id):
        if not examen_id:
            raise ValueError('Selecciona un examen.')
        return self.repositorio.calcular(examen_id, usuario_id, self.calificador)
