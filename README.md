# Sistema académico

Aplicación Flask con MySQL organizada como **monolito modular** (Domain-Driven Design): un módulo por contexto
delimitado en `Sistema_Academico/modulos/`, cada uno con sus capas (presentación, aplicación, dominio e
infraestructura) y un `contrato.py` público, más un núcleo compartido en `Sistema_Academico/compartido/`.

| Módulo | Responsabilidad |
|---|---|
| `identidad_acceso` | Cuentas, roles, autenticación y autorización |
| `organizacion_academica` | Estudiantes, docentes, áreas, ejes, materias, ciclos y grupos |
| `banco_preguntas` | Autoría y revisión de preguntas versionadas |
| `diseno_evaluaciones` | Simulacros, exámenes, versiones, claves y política de puntaje |
| `evaluacion` | Carga y lectura OMR de cartillas, correcciones y cálculo de resultados |
| `publicacion_ranking` | Publicación, ranking, reportes y resultados del estudiante |

Cada módulo es dueño de sus tablas; los datos de otro contexto se obtienen por los puertos de su `contrato.py`
o por eventos de dominio, nunca escribiendo en tablas ajenas. Cada módulo expone además una API REST JSON
bajo `/api/v1`.

La documentación del rediseño (Práctica 08) está en [`docs/`](docs/) por semana.

## Ejecutar

1. Instala Python 3.11 o superior y MySQL 8. Para una instalación nueva, ejecuta `nueva_base_de_datos.sql`
   y después `datos_iniciales.sql` en MySQL.
2. Crea el entorno virtual e instala las dependencias desde la raíz del repositorio:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r .\Sistema_Academico\requirements.txt
   ```

3. Configura la conexión con variables de entorno (o guarda la contraseña en `Sistema_Academico\mysql_clave.local`,
   archivo local que **no se versiona**):

   | Variable | Uso | Valor por defecto |
   |---|---|---|
   | `SISTEMA_MYSQL_PASSWORD` | Contraseña de MySQL | (obligatoria o `mysql_clave.local`) |
   | `SISTEMA_MYSQL_USER` / `SISTEMA_MYSQL_HOST` / `SISTEMA_MYSQL_PORT` / `SISTEMA_MYSQL_DB` | Conexión | `root` / `localhost` / `3306` / `sistema_evaluacion` |
   | `SISTEMA_SECRET_KEY` | Clave de sesión de Flask | Temporal (se pierde al reiniciar; defínela siempre en producción) |
   | `SISTEMA_COOKIE_SECURE` | `1` para enviar la cookie de sesión solo por HTTPS | desactivado |
   | `SISTEMA_DATABASE_URL` | URL completa de SQLAlchemy (alternativa a las anteriores al usar `app.py`) | — |

4. Inicia la aplicación y abre http://127.0.0.1:5000/:

   ```powershell
   .\.venv\Scripts\python.exe .\Sistema_Academico\run.py
   ```

## Interfaces

| URL | Qué es |
|---|---|
| `/app/` | Cliente SPA nuevo (carpeta `cliente_spa/`): consume solo la API con un token JWT |
| `/api/v1` | API REST JSON de los módulos (`POST /api/v1/auth/token` entrega el token) |
| `/api/docs` | Documentación OpenAPI en Swagger UI |
| `/` | Web HTML original (se reemplaza progresivamente) |

Variables nuevas: `SISTEMA_JWT_SECRET`, `SISTEMA_JWT_VIGENCIA` (segundos), `SISTEMA_CORS_ORIGENES` (si el
cliente se publica en otro dominio) y `SISTEMA_DATABASE_URL_<MODULO>` (conexión propia de un módulo).

## Ejecutar sin MySQL (demostración)

```powershell
.\.venv\Scripts\python.exe .\Sistema_Academico\demo\servidor_demo.py
```

Levanta la aplicación con datos en memoria en http://127.0.0.1:5050: cliente SPA en `/app/`, documentación de la
API (Swagger UI) en `/api/docs` y web HTML original en `/` (cuentas `coordinador`, `director`,
`docente` y `estudiante`; la contraseña está en `Sistema_Academico/demo/memoria.py`).

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\Sistema_Academico\requirements-dev.txt
cd Sistema_Academico
..\.venv\Scripts\python.exe -m pytest tests
```

Las pruebas de aceptación de la API están en `tests/api/` (Gherkin + pytest-bdd) y en las colecciones
Postman de `docs/semana2/postman` (`.venv\Scripts\python.exe herramientas\ejecutar_postman.py`).

`tests/test_arquitectura.py` hace cumplir las reglas del monolito modular: un módulo solo importa el
`contrato.py` de otro, se respeta la regla de dependencias entre capas y el dominio no depende de frameworks.

## Datos privados y credenciales

Las imágenes de cartillas y preguntas se guardan en `Sistema_Academico/datos_privados/` y las credenciales en
`*.local`; ambos están excluidos por `.gitignore` y no deben subirse al repositorio.

## Base de datos

El orden de los scripts de actualización está en `Sistema_Academico/migraciones/MIGRACIONES.md`.
El motor de lectura de cartillas está documentado en `Sistema_Academico/modulos/evaluacion/infraestructura/vision/addison_omr/SECUENCIA.md`.
