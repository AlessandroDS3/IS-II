"""Bus de eventos de dominio en proceso: comunicación entre módulos sin dependencias directas.

Un módulo publica un hecho ocurrido (por ejemplo, identidad_acceso.contrato.RolesAsignados) y los módulos
interesados se suscriben desde su modulo.py. El emisor no conoce a los receptores ni sus tablas.
Hoy es síncrono (mismo proceso); al separar módulos en servicios se reemplaza por un broker de mensajes.
"""
from collections import defaultdict


class BusEventos:
    def __init__(self):
        self._manejadores = defaultdict(list)

    def suscribir(self, tipo_evento, manejador):
        self._manejadores[tipo_evento].append(manejador)

    def publicar(self, evento):
        for manejador in self._manejadores[type(evento)]:
            manejador(evento)
