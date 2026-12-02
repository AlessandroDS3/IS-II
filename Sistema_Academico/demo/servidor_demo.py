"""Servidor de demostración: la aplicación completa (web, API REST y documentación) con datos en memoria.

Sirve para ejecutar las colecciones Postman sin MySQL:
    ..\.venv\Scripts\python.exe demo\servidor_demo.py          (desde Sistema_Academico)
Cuentas: coordinador, director, docente y estudiante; contraseña en demo/memoria.py (CONTRASENA_DEMO).
Los datos se reinician en cada arranque.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('SISTEMA_SECRET_KEY', 'clave-solo-para-la-demostracion')

from demo.memoria import crear_app_demo  # noqa: E402

if __name__ == '__main__':
    puerto = int(os.environ.get('SISTEMA_PORT', '5050'))
    print(f'Servidor de demostración en http://127.0.0.1:{puerto}/api/v1 (datos en memoria)')
    crear_app_demo().run(host='127.0.0.1', port=puerto, debug=False)
