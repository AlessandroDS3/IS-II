"""Entrada para el servidor WSGI del despliegue. Usa las mismas variables de entorno que run.py.

SISTEMA_PORTAL_REST=1 muestra el portal REST en lugar de la interfaz clásica.
"""
import os

from app import crear_app
from run import configuracion_mysql, leer_clave

clave = leer_clave()
if clave is None:
    raise RuntimeError('Define SISTEMA_MYSQL_PASSWORD para iniciar la aplicación.')
app = crear_app(database_url=configuracion_mysql(clave), interfaz_clasica=os.environ.get('SISTEMA_PORTAL_REST') != '1')
