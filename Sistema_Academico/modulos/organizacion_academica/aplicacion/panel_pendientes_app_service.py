"""Pendientes que el coordinador debe atender, compuestos a partir de los contratos de los módulos dueños.

Antes era una sola consulta SQL de Organización Académica sobre tablas de Banco, Diseño y Evaluación
(responsabilidad mal ubicada + base de datos compartida). Ahora cada módulo cuenta lo suyo.
"""
from modulos.banco_preguntas.contrato import IPendientesBanco
from modulos.evaluacion.contrato import IPendientesEvaluacion


class PanelPendientesAppService:
    def __init__(self, banco: IPendientesBanco, evaluacion: IPendientesEvaluacion):
        self.banco = banco
        self.evaluacion = evaluacion

    def consultar_pendientes(self):
        return {'preguntas': self.banco.preguntas_en_revision(),
                'lecturas': self.evaluacion.lecturas_por_revisar(),
                'calculos': self.evaluacion.calculos_por_revisar(),
                'publicaciones': self.evaluacion.resultados_por_publicar()}
