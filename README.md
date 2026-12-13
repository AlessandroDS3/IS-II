# Sistema académico

Aplicación Flask con MySQL organizada como **monolito modular**: un paquete por contexto delimitado (DDD), cada
uno con sus capas internas (`dominio`, `aplicacion`, `infraestructura`, `presentacion`). El programa está en la carpeta
`Sistema_Academico`.

El portal de HTML y JavaScript en `/` consume la API REST de los seis módulos. Los paneles de coordinador,
director, docente y estudiante usan el mismo contrato OpenAPI que documenta Swagger UI.
Las cuentas con varios roles pueden elegir su perfil al ingresar.

## Estructura

| Paquete | Contenido |
|---|---|
| `identidad_acceso/` | Cuentas, roles, inicio de sesión y protección de rutas |
| `organizacion_academica/` | Estudiantes, docentes, áreas, ciclos, grupos y materias |
| `banco_preguntas/` | Redacción, versiones y revisión de preguntas |
| `diseno_evaluaciones/` | Simulacros, exámenes, configuración, claves y catálogo de exámenes |
| `evaluacion/` | Carga de cartillas, lectura OMR, revisión de lecturas y cálculo de resultados |
| `publicacion_ranking/` | Publicación de resultados, ranking, reportes y resultados del estudiante |
| `compartido/` | Kernel compartido (`Letra`), base de repositorios SQL, utilidades web, plantillas y migraciones |
| `app.py`, `rutas.py` | Raíz de composición: crea los servicios y registra las rutas de cada módulo |

Un módulo solo usa otro a través de su `api.py`. Estas reglas se verifican en `tests/test_arquitectura_modular.py`.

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
   | `SISTEMA_SECRET_KEY` | Clave de firma JWT, común a los procesos del backend. Usa al menos 32 bytes aleatorios | Temporal por proceso |
   | `SISTEMA_COOKIE_SECURE` | Cookie segura de la interfaz clásica opcional | desactivado |
   | `SISTEMA_DATABASE_URL` | URL completa de SQLAlchemy (alternativa a las anteriores al usar `app.py`) | — |

4. Inicia la aplicación y abre http://127.0.0.1:5000/:

   ```powershell
   .\.venv\Scripts\python.exe .\Sistema_Academico\run.py
   ```

## Documentación de la API REST

El contrato **OpenAPI 3.0.3** se genera a partir del registro de los controladores Flask (código primero).
Documenta las operaciones de los seis módulos, sus roles, parámetros, cuerpos, códigos HTTP y formatos de respuesta.
Con el servidor iniciado, abre [Swagger UI](http://127.0.0.1:5000/api/v1/docs) o descarga el
[contrato JSON](http://127.0.0.1:5000/api/v1/openapi.json) para importarlo en Swagger Editor.
El repositorio también incluye el [contrato en YAML](Sistema_Academico/openapi.yaml) para consultarlo sin iniciar Flask.

Para probar una ruta protegida desde Swagger UI, ejecuta `POST /auth/token` con una cuenta de prueba.
Pega el `access_token` en **Authorize** sin el prefijo `Bearer` y abre la operación que quieras ejecutar.
Swagger UI 5.36.0 se sirve con el proyecto y funciona sin conexión a servicios externos.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\Sistema_Academico\requirements-dev.txt
cd Sistema_Academico
..\.venv\Scripts\python.exe -m pytest tests
```

### Pruebas de aceptación del laboratorio

Desde la raíz del repositorio, instala las dependencias de desarrollo como indica el apartado anterior.
Para el recorrido completo se necesitan MySQL 8 con permisos para crear un esquema temporal, Chrome y Newman 6
o Node.js con npm. El ejecutor utiliza la configuración local de MySQL indicada arriba.

```powershell
.\.venv\Scripts\python.exe Sistema_Academico\aceptacion\ejecutar.py
```

El ejecutor prepara cuentas y exámenes de prueba, arranca la aplicación en un puerto local libre y ejecuta
las seis colecciones Postman mediante Newman y las pruebas Selenium de `Sistema_Academico/tests/funcionales/`.
Al terminar retira el esquema y los archivos de esa ejecución. Se puede elegir `--solo postman`, `--solo selenium`
o una colección individual, por ejemplo `--solo postman --coleccion 03`.

### Pruebas de aceptación en Jenkins

La etapa **Pruebas de aceptación** requiere un agente Windows con Chrome, MySQL 8 y Newman 6 (o Node.js con npm).
Configura en Jenkins la credencial de tipo **usuario y contraseña** con ID `sistema-academico-mysql-ci`.
La cuenta de MySQL debe tener permisos para crear y eliminar el esquema temporal de la ejecución.
Jenkins pasa la credencial al ejecutor como variables de entorno. Si MySQL usa otro host o puerto,
configura `SISTEMA_MYSQL_HOST` y `SISTEMA_MYSQL_PORT` en el agente.

El mismo comando se puede ejecutar localmente con `--reportes reportes/aceptacion` para generar
un XML JUnit por colección Postman y un XML con las pruebas Selenium. Jenkins publica esos XML junto
con los resultados de pytest. El entorno Postman y los informes JSON de Newman se generan en un directorio temporal.

Las colecciones verifican un tiempo inferior a 3500 ms por solicitud y a 15000 ms para las operaciones
que procesan imágenes de cartillas. Estos límites se aplican al entorno de aceptación local.

### Pipeline del tercer parcial

Configura `Sistema-Academico-local` como **Pipeline script from SCM**, con el `Jenkinsfile` de
`refactor/monolito-modular`. El sondeo de Git detecta los commits publicados en esa rama. Para la
ejecución desde GitHub, deja vacío `REPOSITORIO_LOCAL`.

El agente necesita SonarScanner en `PATH`, la variable `SONAR_HOST_URL` y una credencial de texto secreto
con ID `sistema-academico-sonar-ci`. SonarQube importa `reportes/cobertura.xml` y Jenkins registra el
resultado del Quality Gate. El agente también necesita `JMETER_HOME` con el directorio de JMeter 5.6.3,
Java y `ZAP_JAR` con la ruta del archivo JAR de OWASP ZAP.

JMeter ejecuta 80 consultas autenticadas repartidas entre estudiantes y pendientes, con 8 usuarios,
5 iteraciones y 4 segundos de subida. Jenkins archiva el JTL y el panel HTML en `reportes/jmeter/`.
ZAP revisa de forma pasiva cinco solicitudes de lectura del entorno temporal, incluidas dos rutas con JWT.
Jenkins archiva el informe HTML y el resumen de alertas en `reportes/zap/`.

### Pruebas en Postman Desktop

Para ejecutar las solicitudes desde el workspace de **Postman Desktop**, inicia el mismo entorno de prueba
en modo interactivo.

```powershell
.\.venv\Scripts\python.exe Sistema_Academico\aceptacion\ejecutar.py --solo servidor
```

1. En tu workspace, importa las seis colecciones desde `Sistema_Academico/postman/colecciones/` y el archivo de entorno temporal
   que el comando muestra en la terminal. Selecciona ese entorno antes de enviar solicitudes.
2. Configura la raíz del repositorio como directorio de trabajo de Postman para que pueda leer la imagen de
   cartilla y el CSV. Ejecuta las carpetas de cada colección en orden. La primera solicitud obtiene el JWT
   y las siguientes usan los identificadores creados o preparados por la prueba.
3. Pulsa Entrar en la terminal al terminar. Inicia otro entorno para repetir los escenarios que validan o publican
   calificaciones. `Sistema_Academico/postman/entornos/local.postman_environment.json` sirve como plantilla para otra instalación.

Los escenarios en formato **Dado, Cuando y Entonces** y los resultados de ejecución se incluyen en el
documento Word de entrega del apartado C.

### Autenticación de clientes

Envía un objeto JSON con `usuario` y `contrasena` a `POST /api/v1/auth/token`. Un ingreso válido devuelve
`access_token`, `token_type`, `expires_in` y el perfil de la cuenta. Envía el token en `Authorization: Bearer <token>`.
El JWT dura 30 minutos. El backend comprueba la cuenta activa y sus roles vigentes en cada operación protegida.
El portal guarda el token en la pestaña y lo elimina al salir. Un token ya emitido sigue sujeto a su vencimiento
y al estado de la cuenta. Las rutas clásicas siguen disponibles para la regresión mediante
`crear_app(interfaz_clasica=True)`. El arranque normal con `run.py` abre el portal REST.

## Datos privados y credenciales

Las imágenes de cartillas y preguntas se guardan en `Sistema_Academico/datos_privados/` y las credenciales en
`*.local`; ambos están excluidos por `.gitignore` y no deben subirse al repositorio.

## Base de datos

El orden de los scripts de actualización está en `Sistema_Academico/compartido/persistencia/migraciones/MIGRACIONES.md`.
El motor de lectura de cartillas está documentado en `Sistema_Academico/evaluacion/infraestructura/vision/addison_omr/SECUENCIA.md`.
