"""Módulos del monolito modular, uno por contexto delimitado (bounded context) de DDD.

Cada módulo agrupa sus capas (presentacion -> aplicacion -> dominio <- infraestructura) y expone:
- contrato.py: lo único que otros módulos pueden importar de él;
- modulo.py: construir_servicios(motor, configuracion) y registrar(app, proteger, servicios).
"""
