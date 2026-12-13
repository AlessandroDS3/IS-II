"""Ejecuta pruebas de aceptación en un esquema MySQL temporal."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

# El lector OMR se ejecuta en CPU dentro del servidor de pruebas. Limitar sus hilos
# evita que el runtime nativo quede activo después de cerrar el servidor en Windows.
os.environ['OPENCV_OPENCL_RUNTIME'] = 'disabled'
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import cv2
import pymysql
from werkzeug.serving import make_server
from werkzeug.security import generate_password_hash

SISTEMA = Path(__file__).resolve().parents[1]
RAIZ = SISTEMA.parent
POSTMAN = SISTEMA / 'postman'
sys.path.insert(0, str(SISTEMA))

import app as aplicacion
from run import configuracion_mysql, leer_clave


def cargar_sql(conexion, archivo, esquema):
    delimitador = ';'
    lineas = []
    with conexion.cursor() as cursor:
        for linea in (RAIZ / archivo).read_text(encoding='utf-8-sig').splitlines():
            if not linea.strip() or linea.lstrip().startswith('--'):
                continue
            if linea.upper().startswith('DELIMITER '):
                delimitador = linea.split()[1]
                continue
            lineas.append(linea.replace('sistema_evaluacion', esquema))
            if linea.rstrip().endswith(delimitador):
                cursor.execute('\n'.join(lineas).rstrip()[:-len(delimitador)])
                while cursor.nextset():
                    pass
                lineas.clear()
    if lineas:
        raise ValueError(f'Sentencia pendiente en {archivo}')


def guardar_entorno(url, entorno, temporal):
    configuracion = json.loads((POSTMAN / 'entornos/local.postman_environment.json').read_text(encoding='utf-8'))
    for variable in configuracion['values']:
        variable['value'] = entorno.get(variable['key'], variable['value'])
    existentes = {v['key'] for v in configuracion['values']}
    configuracion['values'].extend({'key': k, 'value': str(v), 'enabled': True}
                                  for k, v in entorno.items() if k not in existentes)
    next(v for v in configuracion['values'] if v['key'] == 'baseUrl')['value'] = url
    archivo = temporal / 'BDD.postman_environment.json'
    archivo.write_text(json.dumps(configuracion), encoding='utf-8')
    return archivo


def colecciones(archivo, temporal, filtro, reportes=None):
    newman = shutil.which('newman')
    comando = [newman] if newman else [shutil.which('npm.cmd') or 'npm', 'exec', '--yes', '--package=newman@6', '--', 'newman']
    archivos = sorted((POSTMAN / 'colecciones').glob(f'{filtro}*.postman_collection.json'))
    if not archivos:
        raise ValueError('No se encontró la colección solicitada.')
    fallos = 0
    for coleccion in archivos:
        reporte = temporal / 'resultado.json'
        argumentos = [*comando, 'run', str(coleccion), '-e', str(archivo),
                      '--reporter-json-export', str(reporte)]
        if reportes is None:
            argumentos.extend(['-r', 'json'])
        else:
            nombre = f'postman-{coleccion.name.removesuffix(".postman_collection.json")}.xml'
            junit = temporal / nombre
            argumentos.extend(['-r', 'json,junit', '--reporter-junit-export', str(junit)])
        resultado = subprocess.run(argumentos, cwd=RAIZ)
        if not reporte.exists():
            raise RuntimeError('Newman no escribió el resultado.')
        if reportes is not None:
            shutil.copyfile(junit, reportes / nombre)
        run = json.loads(reporte.read_text(encoding='utf-8'))['run']
        reporte.unlink()
        print(f"{coleccion.stem}: {run['stats']['requests']['total']} solicitudes, "
              f"{run['stats']['assertions']['total']} aserciones, {len(run['failures'])} fallos", flush=True)
        for fallo in run['failures']:
            print('  ', fallo.get('source', {}).get('name'), fallo['error']['message'], flush=True)
        fallos += bool(resultado.returncode or run['failures'])
    return fallos


def ejecutar_selenium(archivo, reportes):
    funcionales = SISTEMA / 'tests/funcionales'
    comando = [sys.executable, '-m', 'pytest', '-q', '-s',
               str(funcionales / '_navegador_aceptacion.py'), str(funcionales / 'test_acceso_web.py')]
    if reportes is not None:
        comando.extend(['--junitxml', str(reportes / 'selenium.xml')])
    entorno = {**os.environ, 'SISTEMA_ENTORNO_ACEPTACION': str(archivo)}
    return subprocess.run(comando, cwd=RAIZ, env=entorno).returncode


def ejecutar(modo, filtro, reportes=None):
    cv2.setNumThreads(1)
    if modo in ('rendimiento', 'seguridad') and reportes is None:
        raise ValueError('Indica --reportes para conservar el informe de la ejecución.')
    if reportes is not None:
        reportes = reportes.resolve()
        reportes.mkdir(parents=True, exist_ok=True)
    url_mysql = configuracion_mysql(leer_clave())
    esquema = 'bdd_academico_' + uuid4().hex
    conexion = pymysql.connect(host=url_mysql.host, port=url_mysql.port, user=url_mysql.username,
                               password=url_mysql.password or '', charset='utf8mb4', autocommit=True)
    with conexion.cursor() as cursor:
        cursor.execute(f'CREATE DATABASE `{esquema}` CHARACTER SET utf8mb4')
    try:
        cargar_sql(conexion, 'nueva_base_de_datos.sql', esquema)
        cargar_sql(conexion, 'datos_iniciales.sql', esquema)
        cuentas = ('coordinador', 'docente', 'director', 'estudiante')
        entorno = {'clave_' + cuenta: uuid4().hex for cuenta in cuentas}
        with conexion.cursor() as cursor:
            for cuenta in cuentas:
                cursor.execute('UPDATE usuarios SET password_hash=%s WHERE username=%s',
                               (generate_password_hash(entorno['clave_' + cuenta]), cuenta))
        with TemporaryDirectory() as carpeta:
            temporal = Path(carpeta)
            aplicacion.DATOS_PRIVADOS = temporal / 'archivos'
            from datos import preparar
            entorno.update(preparar(url_mysql.set(database=esquema), RAIZ))
            app = aplicacion.crear_app(database_url=url_mysql.set(database=esquema))
            app.config['SECRET_KEY'] = uuid4().hex + uuid4().hex
            servidor = make_server('127.0.0.1', 0, app, threaded=True)
            hilo = Thread(target=servidor.serve_forever, daemon=True)
            hilo.start()
            url = f'http://127.0.0.1:{servidor.server_port}'
            try:
                if modo in ('rendimiento', 'seguridad'):
                    from calidad import rendimiento, seguridad

                    prueba = rendimiento if modo == 'rendimiento' else seguridad
                    prueba(url, entorno, temporal, reportes)
                    return 0
                archivo = guardar_entorno(url, entorno, temporal)
                if modo == 'servidor':
                    print(f'Portal: {url}\nEntorno para importar en Postman: {archivo}', flush=True)
                    input('Pulsa Entrar para detener el servidor y retirar los datos de prueba. ')
                    return 0
                fallos = colecciones(archivo, temporal, filtro, reportes) if modo != 'selenium' else 0
                if modo != 'postman':
                    fallos += bool(ejecutar_selenium(archivo, reportes))
            finally:
                servidor.shutdown()
                servidor.server_close()
                hilo.join()
            return int(bool(fallos))
    finally:
        with conexion.cursor() as cursor:
            cursor.execute(f'DROP DATABASE `{esquema}`')
        conexion.close()


if __name__ == '__main__':
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument('--solo', choices=('postman', 'selenium', 'rendimiento', 'seguridad', 'servidor', 'todo'),
                          default='todo')
    opciones.add_argument('--coleccion', default='', help='Prefijo del nombre de colección, por ejemplo 01')
    opciones.add_argument('--reportes', type=Path, help='Directorio donde se guardan los informes')
    args = opciones.parse_args()
    sys.exit(ejecutar(args.solo, args.coleccion, args.reportes))
