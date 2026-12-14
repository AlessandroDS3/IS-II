# Sistema académico

Aplicación Flask con MySQL organizada como **monolito modular**: un paquete por contexto delimitado (DDD), cada
uno con sus capas internas (`dominio`, `aplicacion`, `infraestructura`, `presentacion`). El programa está en la carpeta
`Sistema_Academico`.

El arranque normal muestra la interfaz clásica de Flask, con sus paneles de coordinador, director, docente
y estudiante. También está disponible el portal de HTML y JavaScript, que consume la API REST de los seis
módulos según el contrato OpenAPI documentado en Swagger UI. Las cuentas con varios roles pueden elegir
su perfil al ingresar.

El sistema apoya la preparación de simulacros, la administración de preguntas, la lectura de cartillas
y la calificación y publicación de resultados y rankings.

## Índice

- [Equipo de trabajo](#equipo-de-trabajo)
- [Estructura](#estructura)
- [Modelo de dominio](#modelo-de-dominio)
- [Arquitectura](#arquitectura)
  - [Diagrama UML de paquetes](#diagrama-uml-de-paquetes)
- [Ejecutar](#ejecutar)
- [Documentación de la API REST](#documentación-de-la-api-rest)
- [Pruebas](#pruebas)
- [Pipeline de CI/CD](#pipeline-de-cicd)
- [Datos privados y credenciales](#datos-privados-y-credenciales)
- [Base de datos](#base-de-datos)

## Equipo de trabajo

| Integrante | Módulo de trabajo |
|---|---|
| Chayña Calcina, Elyud Chayña | Publicación y ranking |
| Delgado Chavez, Stephano Gian Pierre | Organización académica |
| Huarsaya Márquez, Estrella | Banco de preguntas |
| Mamani Salazar, Diego de Alessandro | Diseño de evaluaciones |
| Pérez Villasante, Jesus Gustavo | Evaluación |
| Quisocala Cruz, Claudia Roxana | Identidad y acceso |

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

Los imports Python entre módulos pasan por sus interfaces públicas en `api.py`. Las reglas de dependencias
se verifican en [las pruebas de arquitectura](Sistema_Academico/tests/test_arquitectura_modular.py).

## Modelo de dominio

El diagrama muestra las entidades y relaciones principales de los seis contextos. Las flechas punteadas
indican referencias mediante identificadores entre contextos. Cada versión de examen fija el orden de
las preguntas y la versión de su contenido que se usará en la evaluación.

```mermaid
---
config:
  class:
    hideEmptyMembersBox: true
    nodeSpacing: 18
    rankSpacing: 28
---
classDiagram
    direction TB

    namespace IdentidadAcceso {
        class CuentaUsuario
        class Rol
    }
    namespace OrganizacionAcademica {
        class Estudiante
        class Grupo
        class Ciclo
    }
    namespace BancoPreguntas {
        class Pregunta
        class VersionPregunta
    }
    namespace DisenoEvaluaciones {
        class Simulacro
        class Examen
        class VersionExamen
        class PreguntaDeExamen
    }
    namespace Evaluacion {
        class Participacion
        class Cartilla
        class LecturaCartilla
        class CalculoResultado
    }
    namespace PublicacionRanking {
        class PublicacionExamen
        class EntradaPublicada
    }

    CuentaUsuario --> Rol
    Estudiante ..> CuentaUsuario : opcional
    Grupo --> Ciclo
    Pregunta "1" *-- "0..*" VersionPregunta
    Simulacro ..> Ciclo
    Simulacro "1" --> "0..*" Examen
    Examen "1" *-- "0..*" VersionExamen
    VersionExamen "1" *-- "0..*" PreguntaDeExamen
    PreguntaDeExamen ..> VersionPregunta
    Participacion ..> Estudiante
    Participacion ..> Examen
    Participacion "1" *-- "0..*" Cartilla
    LecturaCartilla --> Cartilla
    CalculoResultado --> LecturaCartilla
    PublicacionExamen ..> Examen
    PublicacionExamen "1" *-- "0..*" EntradaPublicada
    EntradaPublicada ..> CalculoResultado
```

## Arquitectura

Flask sirve el portal y registra los controladores REST de cada contexto. Los controladores validan los
datos de entrada y llaman a los servicios de aplicación. Estos coordinan el dominio y sus puertos, que
la infraestructura implementa con SQLAlchemy, el lector de cartillas y el almacenamiento de archivos.

```mermaid
---
config:
  flowchart:
    nodeSpacing: 20
    rankSpacing: 32
---
flowchart TB
    Portal["Portal web<br/>HTML, CSS y JavaScript"]
    Swagger["Swagger UI"]

    subgraph Backend["Monolito modular Flask"]
        Composicion["Raíz de composición<br/>app.py y rutas.py"]
        Presentacion["Presentación<br/>API REST y OpenAPI"]
        Aplicacion["Aplicación<br/>Servicios y casos de uso"]
        Dominio["Dominio<br/>Entidades y reglas de negocio"]
        Puertos["Puertos<br/>Interfaces de repositorio y servicios"]
        Infraestructura["Infraestructura<br/>Adaptadores SQL, OMR y archivos"]

        Composicion -.->|"Registra"| Presentacion
        Composicion -.->|"Configura"| Infraestructura
        Presentacion --> Aplicacion
        Aplicacion --> Dominio
        Aplicacion --> Puertos
        Infraestructura -.->|"Implementa"| Puertos
    end

    Portal -->|"HTTP y JWT"| Presentacion
    Swagger -->|"OpenAPI"| Presentacion
    Infraestructura --> MySQL[("MySQL 8 compartido")]
    Infraestructura --> Archivos["Imágenes y evidencias"]
```

### Diagrama UML de paquetes

![Diagrama UML de los seis módulos y sus dependencias](docs/arquitectura/paquetes.png)

El diagrama exportado de StarUML muestra las dependencias directas entre los seis contextos. Cada flecha
sale del paquete consumidor y apunta al módulo que publica la interfaz `api.py`. Los seis contextos usan
utilidades de `compartido`.

Por ejemplo, Evaluación usa `ICatalogoExamenes` de Diseño de Evaluaciones e `IConsultaUsuarios` de Identidad
y Acceso. La persistencia usa un esquema MySQL común y algunas consultas todavía combinan tablas de
varios contextos.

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

   Este comando abre la interfaz clásica. Para usar el portal REST en la misma dirección, agrega
   `--portal-rest` al comando de inicio.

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
El portal REST guarda el token en la pestaña y lo elimina al salir. Un token ya emitido sigue sujeto a su
vencimiento y al estado de la cuenta. La interfaz clásica usa sesiones de Flask. Swagger y OpenAPI están
disponibles en ambos modos de inicio.

## Pipeline de CI/CD

El job `Sistema-Academico-local` carga el [Jenkinsfile](Jenkinsfile) desde la rama `refactor/monolito-modular`.
Jenkins sondea Git cada minuto y ejecuta el pipeline cuando detecta un commit nuevo. Para consultar GitHub,
configura el job como **Pipeline script from SCM** y deja vacío `REPOSITORIO_LOCAL`.

```mermaid
---
config:
  flowchart:
    rankSpacing: 30
---
flowchart TD
    Push["Push a refactor/monolito-modular"] --> SCM["Sondeo de Git en Jenkins"]
    SCM --> Codigo["Código fuente"] --> Dependencias["Dependencias con Poetry"]
    Dependencias --> Unitarias["Pruebas y cobertura con pytest"]
    Unitarias --> Construccion["Construcción de wheel y sdist"]
    Construccion --> Aceptacion["Pruebas de aceptación con Newman y Selenium"]
    Aceptacion --> Sonar["SonarQube y Quality Gate"]
    Sonar --> Carga["Rendimiento con JMeter"]
    Carga --> Seguridad["Seguridad pasiva con OWASP ZAP"]
    Seguridad --> Evidencia["Publicación de JUnit y archivo de evidencias"]
    Evidencia -.-> Entrega["Despliegue con Docker pendiente"]
```

| Etapa de Jenkins | Ejecución y evidencia |
|---|---|
| Código fuente | Obtiene la revisión publicada desde el repositorio configurado en el job. |
| Dependencias | Usa Python 3.13 y Poetry 2.4.3. Comprueba `poetry.lock` e instala las dependencias del proyecto y las pruebas. |
| Pruebas y cobertura | Ejecuta pytest y genera `reportes/pytest.xml`, `reportes/cobertura.xml` y el informe HTML de cobertura. |
| Construcción | Empaqueta el proyecto en `.whl` y `.tar.gz` dentro de `dist/`. |
| Pruebas de aceptación | Ejecuta las seis colecciones Postman con Newman y los recorridos de Selenium en MySQL temporal. Publica sus XML JUnit en `reportes/aceptacion/`. |
| SonarQube | Ejecuta SonarScanner, importa `reportes/cobertura.xml`, espera el Quality Gate y archiva `.scannerwork/report-task.txt`. |
| Rendimiento con JMeter | Ejecuta 80 consultas autenticadas a estudiantes y pendientes, con 8 usuarios, 5 iteraciones y 4 segundos de subida. Archiva el JTL y el panel HTML en `reportes/jmeter/`. |
| Seguridad pasiva con ZAP | Revisa cinco solicitudes de lectura, incluidas dos con JWT. Archiva el HTML y el resumen de alertas en `reportes/zap/`. |
| Publicación de resultados | El bloque `post` publica los resultados JUnit y archiva los paquetes e informes generados, también si falla una etapa. |

El agente Windows requiere Chrome, MySQL 8, Newman 6 o Node.js con npm, Java y SonarScanner en `PATH`.
Configura `SONAR_HOST_URL`, `JMETER_HOME` con el directorio de JMeter 5.6.3 y `ZAP_JAR` con la ruta al JAR de ZAP.
Jenkins obtiene el token de análisis de la credencial de texto secreto `sistema-academico-sonar-ci`
y el acceso a MySQL de `sistema-academico-mysql-ci`.

El build local **#6** se disparó al detectar un cambio en Git y terminó en `SUCCESS` con 417 pruebas aprobadas
(135 de pytest, 270 de Newman y 12 de Selenium). SonarQube aprobó el Quality Gate con una cobertura del 50,5 %.
JMeter registró 80 solicitudes sin errores y Jenkins archivó los informes de JMeter y ZAP.
[Revisión verificada](https://github.com/AlessandroDS3/IS-II/commit/d43f959)

El equipo gestiona las tareas del proyecto en GitHub Projects e Issues. El despliegue automático con Docker
y la publicación de la release quedan pendientes. [Tablero del equipo](https://github.com/users/AlessandroDS3/projects/2) · [Releases](https://github.com/AlessandroDS3/IS-II/releases)

## Datos privados y credenciales

Las imágenes de cartillas y preguntas se guardan en `Sistema_Academico/datos_privados/` y las credenciales en
`*.local`; ambos están excluidos por `.gitignore` y no deben subirse al repositorio.

## Base de datos

El orden de los scripts de actualización está en `Sistema_Academico/compartido/persistencia/migraciones/MIGRACIONES.md`.
El motor de lectura de cartillas está documentado en `Sistema_Academico/evaluacion/infraestructura/vision/addison_omr/SECUENCIA.md`.
