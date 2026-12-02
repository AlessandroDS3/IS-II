"""Implementación de IPendientesEvaluacion sobre las tablas de Evaluación."""
from sqlalchemy import text

from modulos.evaluacion.dominio.estado_calculo import EstadoCalculo

SQL_LECTURAS_POR_REVISAR = text("""SELECT COUNT(*) FROM respuestas_detectadas r
    JOIN cartillas c ON c.id_cartilla=r.id_cartilla
    JOIN examen_preguntas ep ON ep.id_version_examen=c.id_version AND ep.numero_pregunta=r.numero_pregunta
    WHERE c.vigente=1 AND c.estado NOT IN ('VALIDADA','ANULADA')
    AND r.id_procesamiento=(SELECT MAX(pc.id_procesamiento) FROM procesamiento_cartilla pc WHERE pc.id_cartilla=c.id_cartilla)
    AND r.requiere_revision=1
    AND NOT EXISTS (SELECT 1 FROM correcciones_manual cm WHERE cm.id_respuesta_detectada=r.id_respuesta_detectada)""")
SQL_RESULTADOS_EN_ESTADO = text('SELECT COUNT(*) FROM resultados_examen WHERE estado=:estado AND vigente=1')


class PendientesEvaluacionSQL:
    def __init__(self, motor):
        self.motor = motor

    def _contar(self, sql, parametros=None):
        with self.motor.connect() as conexion:
            return conexion.execute(sql, parametros or {}).scalar_one()

    def lecturas_por_revisar(self):
        return self._contar(SQL_LECTURAS_POR_REVISAR)

    def calculos_por_revisar(self):
        return self._contar(SQL_RESULTADOS_EN_ESTADO, {'estado': EstadoCalculo.CALCULADO.value})

    def resultados_por_publicar(self):
        return self._contar(SQL_RESULTADOS_EN_ESTADO, {'estado': EstadoCalculo.REVISADO.value})
