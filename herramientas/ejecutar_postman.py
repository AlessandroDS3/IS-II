"""Ejecuta las colecciones Postman de docs/semana2/postman como prueba funcional (Newman).

1. Arranca el servidor de demostración (datos en memoria, siempre limpios) en el puerto 5050.
2. Ejecuta las colecciones 01..06 en orden con Newman y guarda los reportes en docs/semana2/evidencias.
3. Detiene el servidor. Termina con código 0 solo si todas las colecciones pasan.

Requisitos: Node.js. Usa `npx newman` (o la ruta indicada en la variable NEWMAN).
Uso (desde la raíz del repositorio):  .venv\\Scripts\\python.exe herramientas\\ejecutar_postman.py
Con MySQL en lugar de la demo:  ... herramientas\\ejecutar_postman.py --entorno entorno_local_mysql  (servidor ya iniciado)
"""
import os
import shlex
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
POSTMAN = RAIZ / 'docs' / 'semana2' / 'postman'
EVIDENCIAS = RAIZ / 'docs' / 'semana2' / 'evidencias'
URL_DEMO = 'http://127.0.0.1:5050/api/v1'


def esperar(url, segundos=30):
    limite = time.time() + segundos
    while time.time() < limite:
        try:
            with urllib.request.urlopen(url, timeout=2):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    entorno = sys.argv[sys.argv.index('--entorno') + 1] if '--entorno' in sys.argv else 'entorno_demo'
    newman = shlex.split(os.environ.get('NEWMAN', 'npx --yes newman@6'), posix=False)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)
    servidor = None
    if entorno == 'entorno_demo':
        servidor = subprocess.Popen([sys.executable, str(RAIZ / 'Sistema_Academico' / 'demo' / 'servidor_demo.py')],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not esperar(URL_DEMO):
            servidor.terminate()
            sys.exit('El servidor de demostración no respondió.')
    resultados = {}
    try:
        for coleccion in sorted(POSTMAN.glob('0*.postman_collection.json')):
            nombre = coleccion.name.removesuffix('.postman_collection.json')
            comando = newman + ['run', str(coleccion), '-e', str(POSTMAN / f'{entorno}.postman_environment.json'),
                                '--reporters', 'cli,json', '--reporter-json-export', str(EVIDENCIAS / f'newman_{nombre}.json'),
                                '--color', 'off']
            salida = subprocess.run(comando, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                    shell=os.name == 'nt')
            (EVIDENCIAS / f'newman_{nombre}.txt').write_text(salida.stdout + salida.stderr, encoding='utf-8')
            resultados[nombre] = salida.returncode
            print(f'{nombre:28} {"PASA" if salida.returncode == 0 else "FALLA"}')
    finally:
        if servidor:
            servidor.terminate()
    sys.exit(0 if resultados and not any(resultados.values()) else 1)


if __name__ == '__main__':
    main()
