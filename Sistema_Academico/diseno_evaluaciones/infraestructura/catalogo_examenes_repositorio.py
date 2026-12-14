"""Catálogo de exámenes: única consulta de exámenes que se ofrece a otros módulos."""
from compartido.persistencia.repositorio_sql import RepositorioSQL

SQL_EXAMENES_CON_AREA = 'SELECT e.id_examen,e.nombre,a.nombre AS area FROM examenes e JOIN areas a ON a.id_area=e.id_area ORDER BY e.id_examen DESC'


class CatalogoExamenesRepositorio(RepositorioSQL):
    """Implementa diseno_evaluaciones.api.ICatalogoExamenes."""

    def examenes(self):
        return self._consultar(SQL_EXAMENES_CON_AREA)
