"""Casos de uso de publicación de resultados, ranking y estadísticas institucionales."""
from modulos.diseno_evaluaciones.contrato import ICatalogoExamenes
from modulos.publicacion_ranking.dominio.i_publicacion_repositorio import IPublicacionRepositorio


class PublicacionExamenAppService:
    def __init__(self, repositorio: IPublicacionRepositorio, catalogo_examenes: ICatalogoExamenes):
        self.repositorio = repositorio
        self.catalogo_examenes = catalogo_examenes

    def examenes(self):
        return self.catalogo_examenes.examenes()

    def publicar(self, examen, usuario):
        if not examen:
            raise ValueError('Selecciona un examen.')
        return self.repositorio.publicar(examen, usuario)

    def ranking(self, examen):
        return self.repositorio.ranking(examen) if examen else []

    def estadisticas_director(self, ciclo):
        return self.repositorio.datos_director(ciclo)
