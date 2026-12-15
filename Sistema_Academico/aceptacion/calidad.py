"""Ejecuta carga acotada y revisión pasiva en el servidor de aceptación local."""
import csv
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from secrets import token_urlsafe
import socket
import subprocess
from time import monotonic, sleep
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def _token(url, entorno):
    cuerpo = json.dumps({'usuario': 'coordinador', 'contrasena': entorno['clave_coordinador']}).encode()
    solicitud = Request(url + '/api/v1/auth/token', data=cuerpo, headers={'Content-Type': 'application/json'})
    with urlopen(solicitud, timeout=10) as respuesta:
        return json.load(respuesta)['access_token']


def rendimiento(url, entorno, temporal, reportes):
    carpeta = reportes / 'jmeter'
    carpeta.mkdir()
    jmeter = Path(os.environ['JMETER_HOME']) / 'bin/jmeter.bat'
    plan = Path(__file__).with_name('rendimiento.jmx')
    propiedades = temporal / 'jmeter-local.properties'
    propiedades.write_text(f'isii.port={urlsplit(url).port}\nisii.token={_token(url, entorno)}\n', encoding='ascii')
    muestras = carpeta / 'muestras.jtl'
    subprocess.run([str(jmeter), '-n', '-t', str(plan), '-q', str(propiedades), '-l', str(muestras),
                    '-j', str(temporal / 'jmeter.log'), '-e', '-o', str(carpeta / 'dashboard')],
                   check=True, timeout=120)
    with muestras.open(encoding='utf-8', newline='') as archivo:
        resultados = list(csv.DictReader(archivo))
    errores = sum(row['success'] != 'true' for row in resultados)
    print(f'JMeter: {len(resultados)} muestras, {errores} errores', flush=True)
    if len(resultados) != 80 or errores:
        raise RuntimeError('JMeter no completó las 80 solicitudes previstas sin errores.')


def _esperar_zap(consulta, proceso, segundos=240):
    # El primer arranque con un perfil nuevo puede descargar los complementos de ZAP.
    limite = monotonic() + segundos
    while proceso.poll() is None and monotonic() < limite:
        try:
            if consulta():
                return
        except OSError:
            pass
        sleep(1)
    raise RuntimeError('ZAP no quedó disponible o no terminó su revisión pasiva.')


def _cerrar_zap(proceso):
    if proceso.poll() is None:
        if os.name == 'nt':
            # java.exe puede ser un lanzador: hay que cerrar también el proceso que crea.
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(proceso.pid)], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            proceso.terminate()
        proceso.wait(timeout=15)


def seguridad(url, entorno, temporal, reportes):
    carpeta = reportes / 'zap'
    carpeta.mkdir()
    with socket.socket() as reserva:
        reserva.bind(('127.0.0.1', 0))
        puerto = reserva.getsockname()[1]
    clave = token_urlsafe(24)
    jar = Path(os.environ['ZAP_JAR']).resolve(strict=True)
    api = f'http://127.0.0.1:{puerto}'

    def zap(ruta):
        with urlopen(Request(api + ruta, headers={'X-ZAP-API-Key': clave}), timeout=8) as respuesta:
            return respuesta.read()

    with (temporal / 'zap.log').open('wb') as log:
        proceso = subprocess.Popen(['java', '-jar', str(jar), '-daemon', '-host', '127.0.0.1',
                                    '-port', str(puerto), '-dir', str(temporal / 'zap'),
                                    '-config', f'api.key={clave}', '-config', 'autoupdate.checkOnStart=false'],
                                   cwd=jar.parent, stdout=log, stderr=subprocess.STDOUT)
        try:
            _esperar_zap(lambda: json.loads(zap('/JSON/core/view/version/')).get('version'), proceso)
            token = _token(url, entorno)
            rutas = ('/', '/api/v1/docs', '/api/v1/openapi.json', '/api/v1/estudiantes', '/api/v1/pendientes')
            for ruta in rutas:
                proxy = HTTPConnection('127.0.0.1', puerto, timeout=15)
                try:
                    headers = {'Authorization': f'Bearer {token}'} if ruta in rutas[3:] else {}
                    proxy.request('GET', url + ruta, headers=headers)
                    respuesta = proxy.getresponse()
                    respuesta.read()
                    if respuesta.status != 200:
                        raise RuntimeError(f'El recorrido por ZAP recibió HTTP {respuesta.status} en {ruta}.')
                finally:
                    proxy.close()

            _esperar_zap(lambda: int(json.loads(zap('/JSON/pscan/view/recordsToScan/'))['recordsToScan']) == 0, proceso)
            informe = zap('/OTHER/core/other/htmlreport/')
            if token.encode() in informe or clave.encode() in informe:
                raise RuntimeError('El informe de ZAP contiene un valor de autenticación temporal.')
            (carpeta / 'informe.html').write_bytes(informe)
            consulta = urlencode({'baseurl': url})
            alertas = json.loads(zap('/JSON/alert/view/alertsSummary/?' + consulta))
            (carpeta / 'resumen.json').write_text(json.dumps(alertas, indent=2), encoding='utf-8')
            print(f'ZAP pasivo: {len(rutas)} solicitudes, {alertas["alertsSummary"]}', flush=True)
        finally:
            try:
                zap('/JSON/core/action/shutdown/')
                proceso.wait(timeout=15)
            except (OSError, subprocess.TimeoutExpired):
                _cerrar_zap(proceso)
