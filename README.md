# Sistema académico

Aplicación Flask con MySQL organizada como **monolito modular**: un paquete por contexto delimitado (DDD), cada
uno con sus capas internas (`dominio`, `aplicacion`, `infraestructura`, `presentacion`). El programa está en la carpeta
`Sistema_Academico`.

El arranque normal muestra la interfaz clásica de Flask, con sus paneles de coordinador, director, docente
y estudiante. También está disponible el portal de HTML y JavaScript, que consume la API REST de los seis
módulos según el contrato OpenAPI documentado en Swagger UI. Las cuentas con varios roles pueden elegir
su perfil al ingresar.

## Índice

- [Equipo de trabajo](#equipo-de-trabajo)
- [Propósito](#propósito)
- [Funcionalidades](#funcionalidades)
- [Estructura](#estructura)
- [Modelo de dominio](#modelo-de-dominio)
- [Arquitectura](#arquitectura)
  - [Diagrama UML de paquetes](#diagrama-uml-de-paquetes)
- [Módulos y servicios REST](#módulos-y-servicios-rest)
- [Ejecutar](#ejecutar)
  - [Ejecutar con Docker](#ejecutar-con-docker)
- [Documentación de la API REST](#documentación-de-la-api-rest)
- [Pruebas](#pruebas)
- [Pipeline de CI/CD](#pipeline-de-cicd)
  - [Despliegue](#despliegue)
  - [Gestión de issues](#gestión-de-issues)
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

## Propósito

El sistema apoya el ciclo completo de un simulacro de admisión: programar
el simulacro, reunir y aprobar las preguntas, leer las cartillas de respuestas con visión por computadora,
calificar, y publicar los resultados y el ranking. Conserva el historial de
correcciones de cada lectura.

## Funcionalidades

![Diagrama de casos de uso con los actores coordinador, docente, estudiante y director](docs/arquitectura/casos_de_uso.svg)

El director también puede realizar las tareas del coordinador.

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
| `run.py`, `wsgi.py` | Inicio local y entrada del servidor de despliegue |

Los imports Python entre módulos pasan por sus interfaces públicas en `api.py`. Las reglas de dependencias
se verifican en [las pruebas de arquitectura](Sistema_Academico/tests/test_arquitectura_modular.py).

## Modelo de dominio

El diagrama muestra las entidades y relaciones principales de los seis contextos. Las flechas punteadas
indican referencias mediante identificadores entre contextos. Cada versión de examen fija el orden de
las preguntas y la versión de su contenido que se usará en la evaluación. `VersionExamen` y `PreguntaDeExamen` representan las
tablas `versiones_examen` y `examen_preguntas`.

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
        class CuentaUsuario {
            +int id
            +str nombre_usuario
            +list roles
            +bool activa
            +asignar_roles()
            +desactivar()
            +cambiar_credencial()
        }
        class Rol {
            <<enumeration>>
            ESTUDIANTE
            DOCENTE
            COORDINADOR
            DIRECTOR
        }
    }
    namespace OrganizacionAcademica {
        class Estudiante {
            +int id
            +str codigo
            +str nombres
            +EstadoRegistro estado
            +cambiar_asignacion()
            +vincular_cuenta()
        }
        class Grupo {
            +int id
            +str nombre
            +str horario
            +str aula
        }
        class Ciclo {
            +int id
            +str nombre
            +date fecha_inicio
            +date fecha_fin
            +agregar_grupo()
            +finalizar()
        }
    }
    namespace BancoPreguntas {
        class Pregunta {
            +int id
            +int autor_id
            +int materia_id
            +EstadoPregunta estado
            +enviar_a_revision()
            +aprobar_inicialmente()
            +devolver_a_borrador()
        }
        class VersionPregunta {
            +int numero
            +str enunciado
            +str alternativa_correcta
            +bool sellada
            +sellar()
        }
    }
    namespace DisenoEvaluaciones {
        class Simulacro {
            +int id
            +str nombre
            +date fecha_aplicacion
            +EstadoSimulacro estado
            +registrar_examen()
            +confirmar()
        }
        class Examen {
            +validar_configuracion()
            +validar_revision_clave()
            +ordenar_versiones()
        }
        class VersionExamen {
            +int id_version
            +str codigo_version
        }
        class PreguntaDeExamen {
            +int numero_pregunta
            +int id_version_pregunta
            +Decimal puntaje
        }
    }
    namespace Evaluacion {
        class Participacion {
            +int id
            +int estudiante_id
            +int examen_id
            +recibir_cartilla()
            +reemplazar_cartilla()
            +confirmar_lectura()
        }
        class Cartilla {
            +int numero_recepcion
            +str imagen
            +bool vigente
        }
        class LecturaCartilla {
            +int id
            +str version_lector
            +EstadoLectura estado
        }
        class CalculoResultado {
            +Decimal puntaje_total
            +int aciertos
            +int incorrectas
            +int blancos
            +marcar_revisado()
        }
    }
    namespace PublicacionRanking {
        class PublicacionExamen {
            +int examen_id
            +int version_publicacion
            +Decimal puntaje_maximo
            +actualizar_resultados_vigentes()
        }
        class EntradaPublicada {
            +int estudiante_id
            +Decimal puntaje
            +int puesto
        }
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

## Módulos y servicios REST

Todas las URL empiezan con `/api/v1`. Los parámetros entre llaves van en la ruta, los demás en la consulta (`GET`)
o en el cuerpo. Donde se indica el rol Coordinador también se acepta Director. El contrato completo, con tipos,
campos opcionales y códigos de estado, está en [openapi.yaml](Sistema_Academico/openapi.yaml).

### Identidad y acceso

Autentica las cuentas y controla qué puede hacer cada rol. Modelos clave: `CuentaUsuario` (agregado), `Rol`.

<details>
<summary>5 operaciones</summary>

| Método | URL | Operación | Parámetros | Rol |
|---|---|---|---|---|
| POST | `/auth/token` | Iniciar sesión | `usuario`, `contrasena` | Público |
| GET | `/usuarios` | Consultar usuarios | — | Coordinador |
| POST | `/usuarios` | Crear usuario | `username`, `nombres`, `apellidos`, `contrasena`, `roles` | Coordinador |
| PUT | `/usuarios/{id}/roles` | Cambiar roles | `id`, `roles` | Coordinador |
| PUT | `/usuarios/{id}/estado` | Cambiar estado de cuenta | `id`, `estado` | Coordinador |

</details>

### Organización académica

Administra estudiantes, docentes, ciclos, grupos, áreas y materias. Modelos clave: `Estudiante` y `Ciclo` (agregados), `Grupo`, `Docente`, `EjeTematico`, `Materia`.

<details>
<summary>13 operaciones</summary>

| Método | URL | Operación | Parámetros | Rol |
|---|---|---|---|---|
| GET | `/estudiantes` | Consultar estudiantes | `q` | Coordinador |
| POST | `/estudiantes` | Registrar estudiante | `codigo`, `nombres`, `apellidos`, `dni`, `email`, `telefono` | Coordinador |
| GET | `/estudiantes/{id}` | Consultar ficha del estudiante | `id` | Coordinador |
| PUT | `/estudiantes/{id}` | Editar estudiante | `id`, `codigo`, `nombres`, `apellidos`, `dni`, `email`, `telefono` | Coordinador |
| PUT | `/estudiantes/{id}/estado` | Cambiar estado del estudiante | `id`, `estado` | Coordinador |
| PUT | `/estudiantes/{id}/cuenta` | Vincular cuenta de estudiante | `id`, `usuario` | Coordinador |
| GET | `/estudiantes/{id}/asignaciones` | Consultar asignaciones | `id` | Coordinador |
| POST | `/estudiantes/{id}/asignaciones` | Asignar grupo y área | `id`, `grupo`, `area`, `fecha` | Coordinador |
| GET | `/catalogos` | Consultar organización académica | — | Coordinador |
| POST | `/catalogos` | Crear elemento de catálogo | `tipo`, `nombre`, `codigo`, `horario`, `aula`, `fecha_inicio`, `fecha_fin`, `id_eje`, `id_ciclo` | Coordinador |
| PUT | `/catalogos/{id}` | Editar elemento de catálogo | `id`, `tipo`, `nombre`, `codigo`, `horario`, `aula`, `fecha_inicio`, `fecha_fin`, `id_eje`, `id_ciclo` | Coordinador |
| PUT | `/catalogos/{id}/estado` | Cambiar estado en catálogo | `id`, `tipo`, `estado` | Coordinador |
| PUT | `/asignaciones-docentes` | Asignar o retirar materia de docente | `docente`, `materia`, `accion` | Coordinador |

</details>

### Banco de preguntas

Permite redactar, versionar y aprobar las preguntas de los exámenes. Modelos clave: `Pregunta` (agregado), `VersionPregunta`, `RevisionPregunta`.

<details>
<summary>10 operaciones</summary>

| Método | URL | Operación | Parámetros | Rol |
|---|---|---|---|---|
| GET | `/preguntas` | Consultar banco de preguntas | `examen`, `materia`, `area`, `eje`, `estado` | Coordinador |
| POST | `/preguntas/{id}/revisiones` | Revisar pregunta | `id`, `version`, `accion`, `observacion` | Coordinador |
| GET | `/docente/preguntas` | Consultar mis preguntas | `estado`, `materia`, `examen` | Docente |
| POST | `/docente/preguntas` | Redactar pregunta | `enunciado`, `respuesta`, `accion`, `areas`, `tema_nuevo`, `materia`, `tema`, `examen`, `alternativa_A`…`alternativa_E`, `imagen_ENUNCIADO`, `imagen_A`…`imagen_E` | Docente |
| GET | `/docente/preguntas/{id}` | Consultar versión de mi pregunta | `id`, `version` | Docente |
| PUT | `/docente/preguntas/{id}` | Editar borrador | `id`, `enunciado`, `respuesta`, `accion`, `areas`, `tema_nuevo`, `materia`, `tema`, `version`, `examen`, `alternativa_A`…`alternativa_E`, `imagen_ENUNCIADO`, `imagen_A`…`imagen_E` | Docente |
| POST | `/docente/temas` | Registrar tema | `materia`, `nombre` | Docente |
| GET | `/docente/estadisticas` | Consultar mis estadísticas | — | Docente |
| GET | `/docente/imagenes/{id}` | Ver imagen de mi pregunta | `id` | Docente |
| GET | `/preguntas/imagenes/{id}` | Ver imagen de pregunta | `id` | Coordinador |

</details>

### Diseño de evaluaciones

Programa simulacros y define las preguntas, puntajes y claves de cada examen. Modelos clave: `Simulacro` (agregado), `Examen`, `RevisionClave`, `ConjuntoCalificacion`.

<details>
<summary>10 operaciones</summary>

| Método | URL | Operación | Parámetros | Rol |
|---|---|---|---|---|
| GET | `/simulacros` | Consultar simulacros | — | Coordinador |
| POST | `/simulacros` | Programar simulacro | `nombre`, `fecha`, `ciclo`, `areas` | Coordinador |
| POST | `/simulacros/{id}/areas` | Agregar áreas al simulacro | `id`, `areas` | Coordinador |
| GET | `/simulacros/{id}` | Consultar avance del simulacro | `id`, `examen` | Coordinador |
| POST | `/examenes` | Crear examen por área | `nombre`, `fecha`, `area`, `simulacro` | Coordinador |
| PUT | `/examenes/{id}/recepcion` | Abrir o cerrar recepción de preguntas | `id`, `accion` | Coordinador |
| GET | `/examenes/{id}/configuracion` | Consultar configuración del examen | `id` | Coordinador |
| PUT | `/examenes/{id}/configuracion` | Configurar examen | `id`, `preguntas`, `puntajes`, `versiones`, `penalizacion` | Coordinador |
| POST | `/versiones/{id}/claves` | Registrar clave | `id`, `respuestas`, `motivo` | Coordinador |
| POST | `/versiones/{id}/claves/csv` | Importar clave desde CSV | `id`, `archivo`, `motivo` | Coordinador |

</details>

### Evaluación

Lee las cartillas, permite corregir las lecturas y calcula los resultados. Modelos clave: `Participacion` (agregado), `Cartilla`, `LecturaCartilla`, `CalculoResultado`.

<details>
<summary>18 operaciones</summary>

| Método | URL | Operación | Parámetros | Rol |
|---|---|---|---|---|
| GET | `/pendientes` | Consultar pendientes de evaluación | — | Coordinador |
| GET | `/cargas` | Consultar cargas de cartillas | `examen`, `pagina`, `estado` | Coordinador |
| POST | `/cargas` | Importar cartillas | `examen`, `archivos` | Coordinador |
| GET | `/cargas/{id}` | Consultar detalle de carga | `id` | Coordinador |
| GET | `/cargas/{id}/imagen` | Descargar imagen de carga | `id`, `historial` | Coordinador |
| PUT | `/cargas/{id}/imagen` | Reemplazar imagen | `id`, `motivo`, `imagen` | Coordinador |
| PUT | `/cargas/{id}/identificacion` | Identificar cartilla | `id`, `estudiante`, `version` | Coordinador |
| POST | `/cargas/{id}/reintentos` | Reintentar lectura | `id`, `motivo` | Coordinador |
| POST | `/cargas/{id}/registro` | Registrar cartilla identificada | `id`, `motivo` | Coordinador |
| POST | `/cargas/{id}/descarte` | Descartar entrada | `id`, `motivo` | Coordinador |
| GET | `/lecturas` | Consultar lecturas | `examen` | Coordinador |
| GET | `/cartillas/{id}/imagen` | Descargar cartilla registrada | `id` | Coordinador |
| POST | `/lecturas/{id}/correcciones` | Corregir lectura | `id`, `motivo`, `resolucion`, `marca` | Coordinador |
| POST | `/cartillas/{id}/validacion` | Validar cartilla | `id` | Coordinador |
| GET | `/resultados` | Consultar resultados calculados | `examen` | Coordinador |
| GET | `/resultados/{id}` | Consultar detalle de resultado | `id`, `examen` | Coordinador |
| POST | `/resultados/{id}/revision` | Revisar resultado | `id` | Coordinador |
| POST | `/examenes/{id}/calculos` | Calcular resultados | `id` | Coordinador |

</details>

### Publicación y ranking

Publica los resultados y ofrece rankings, informes y consultas del estudiante. Modelos clave: `PublicacionExamen` (agregado), `EntradaPublicada`.

<details>
<summary>8 operaciones</summary>

| Método | URL | Operación | Parámetros | Rol |
|---|---|---|---|---|
| GET | `/ranking` | Consultar ranking publicado | `examen` | Coordinador |
| POST | `/examenes/{id}/publicacion` | Publicar resultados | `id` | Coordinador |
| GET | `/examenes/{id}/ranking.csv` | Descargar ranking en CSV | `id` | Coordinador |
| GET | `/examenes/{id}/ranking.xlsx` | Descargar ranking en Excel | `id` | Coordinador |
| GET | `/direccion/estadisticas` | Consultar estadísticas institucionales | `ciclo` | Director |
| GET | `/direccion/reporte.csv` | Descargar informe institucional | `ciclo` | Director |
| GET | `/mis-resultados` | Consultar mis resultados publicados | — | Estudiante |
| GET | `/mis-resultados/{id}` | Consultar mi resultado | `id` | Estudiante |

</details>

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

### Ejecutar con Docker

Con Docker Desktop en marcha, define las dos claves y levanta la aplicación con su propia base de datos MySQL:

```powershell
$env:SISTEMA_MYSQL_PASSWORD = 'una-clave-larga'
$env:SISTEMA_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
docker compose up -d --build --wait
```

La aplicación queda en http://127.0.0.1:8081/. La contraseña de MySQL se fija al crear el volumen de datos, así que
debes conservar la misma en los siguientes arranques. Los datos y las imágenes se guardan en volúmenes:
`docker compose down` los conserva y `docker compose down -v` los borra.

| Variable opcional | Uso | Valor por defecto |
|---|---|---|
| `SISTEMA_PUERTO_WEB` | Puerto local de la aplicación | `8081` |
| `SISTEMA_PORTAL_REST` | `1` muestra el portal REST en lugar de la interfaz clásica | interfaz clásica |
| `SISTEMA_VERSION` | Etiqueta de las imágenes | `local` |

Las cuentas de `datos_iniciales.sql` son de prueba. Cambia sus contraseñas antes de exponer la aplicación en una red.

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

El job `Sistema-Academico-local` carga el [Jenkinsfile](Jenkinsfile) desde la rama `main`.
Jenkins sondea Git cada minuto y ejecuta el pipeline cuando detecta un commit nuevo. Para consultar GitHub,
configura el job como **Pipeline script from SCM** y deja vacío `REPOSITORIO_LOCAL`.

```mermaid
---
config:
  flowchart:
    rankSpacing: 30
---
flowchart TD
    Push["Push a main"] --> SCM["Sondeo de Git en Jenkins"]
    SCM --> Codigo["Código fuente"] --> Dependencias["Dependencias con Poetry"]
    Dependencias --> Unitarias["Pruebas y cobertura con pytest"]
    Unitarias --> Construccion["Construcción de wheel y sdist"]
    Construccion --> Aceptacion["Pruebas de aceptación con Newman y Selenium"]
    Aceptacion --> Sonar["SonarQube y Quality Gate"]
    Sonar --> Carga["Rendimiento con JMeter"]
    Carga --> Seguridad["Seguridad pasiva con OWASP ZAP"]
    Seguridad --> Entrega["Despliegue con Docker Compose"]
    Entrega --> Evidencia["Publicación de JUnit, evidencias y aviso por correo"]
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
| Despliegue con Docker | Solo si todo lo anterior pasó: construye las imágenes con el número de build, reemplaza los contenedores y espera a que `/salud` confirme la conexión con MySQL. |
| Publicación de resultados | El bloque `post` publica los resultados JUnit, archiva los paquetes e informes generados y avisa al equipo por correo, también si falla una etapa. |

El agente Windows requiere Python 3.13, Chrome, MySQL 8, Newman 6 o Node.js con npm, Java, SonarScanner en `PATH`
y Docker Desktop en marcha.
Configura `SONAR_HOST_URL`, `JMETER_HOME` con el directorio de JMeter 5.6.3 y `ZAP_JAR` con la ruta al JAR de ZAP.
Jenkins obtiene el token de análisis de la credencial de texto secreto `sistema-academico-sonar-ci`
y el acceso a MySQL de `sistema-academico-mysql-ci`.

### Despliegue

La etapa usa dos credenciales de Jenkins de tipo **texto secreto**:

| ID | Contenido |
|---|---|
| `sistema-academico-mysql-despliegue` | Contraseña de la base de datos desplegada. No la cambies después del primer despliegue |
| `sistema-academico-secret-key` | Clave de firma de JWT y sesiones, con al menos 32 bytes aleatorios |

Para recibir avisos, configura el servidor SMTP en Jenkins y define la variable global `CORREO_EQUIPO` con los
correos separados por comas. Sin esa variable, el pipeline funciona igual y no envía correos.

Los scripts SQL solo se cargan en el primer despliegue. Un cambio posterior del esquema se aplica con los
[scripts de actualización](Sistema_Academico/compartido/persistencia/migraciones/MIGRACIONES.md).

### Gestión de issues

El equipo planifica en el [tablero de GitHub Projects](https://github.com/users/AlessandroDS3/projects/2), con las
etapas TO-DO, CURRENT, ITERATION, IN PROGRESS, FIX VALIDATION y DONE.

1. Cada requisito, mejora o corrección se registra como issue con una etiqueta (`enhancement`, `code smell`, `bug`…),
   un responsable y una lista de verificación.
2. El trabajo se hace en una rama de la funcionalidad y sus commits citan el issue, por ejemplo `Fix #24`.
3. La rama se integra en `development` y después en `main` mediante pull request.
4. Si el pipeline falla, el equipo recibe el aviso y registra o reabre el issue correspondiente.
5. Las versiones terminadas se publican en [Releases](https://github.com/AlessandroDS3/IS-II/releases).

### Resultados

El build **#10** de Jenkins terminó en `SUCCESS` desde `main`.

- Pasaron 148 pruebas de pytest, 270 aserciones de Newman y 12 pruebas de Selenium.
- SonarQube aprobó el Quality Gate con 95,3 % de cobertura en código nuevo y 51,9 % de cobertura global.
- JMeter registró 80 solicitudes sin errores. Jenkins archivó los informes de JMeter y del análisis pasivo de ZAP.
- Docker Compose inició MySQL y la aplicación. La comprobación de `/salud` devolvió HTTP 200.

[Commit verificado en el build #10](https://github.com/AlessandroDS3/IS-II/commit/4195761e470c4f2a885224a13f7cf0b6da3cdd2a)

## Datos privados y credenciales

Las imágenes de cartillas y preguntas se guardan en `Sistema_Academico/datos_privados/` y las credenciales en
`*.local`; ambos están excluidos por `.gitignore` y no deben subirse al repositorio.

## Base de datos

El orden de los scripts de actualización está en `Sistema_Academico/compartido/persistencia/migraciones/MIGRACIONES.md`.
El motor de lectura de cartillas está documentado en `Sistema_Academico/evaluacion/infraestructura/vision/addison_omr/SECUENCIA.md`.
