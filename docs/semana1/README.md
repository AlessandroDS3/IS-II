# Semana 1 (1/12): smells de diseño y arquitectura, y modularización lógica

Actividades de la práctica cubiertas: **A** (tareas e issues), **B.1 a B.6** (inspección, reporte de smells,
lenguaje ubicuo, módulos y contextos delimitados, modularización lógica y evaluación) y **B.7** (reejecución de
pruebas).

## 1. Inspección de la calidad (B.1 y B.2)

### 1.1 SonarQube

El análisis con SonarQube 9.9 LTS (`C:\sonarqube`) y SonarScanner (`C:\sonarscanner`) usa el archivo
[`sonar-project.properties`](../../sonar-project.properties) de la raíz del repositorio:

```powershell
C:\sonarqube\bin\windows-x86-64\StartSonar.bat
```

```powershell
$env:SONAR_TOKEN = "<token generado en http://localhost:9000/account/security>"
```

```powershell
C:\sonarscanner\bin\sonar-scanner.bat "-Dsonar.token=$env:SONAR_TOKEN"
```

> El token es personal: cada integrante genera el suyo y **no** se versiona. Las capturas del panel de SonarQube
> (*Issues*: code smells, bugs y vulnerabilities) se agregan a `docs/semana1/evidencias/sonarqube/`.

### 1.2 Análisis estático complementario (ruff, radon y bandit)

Ejecutado sobre el código original (rama `main`) y sobre el código rediseñado. Las salidas completas están en
[`evidencias/`](evidencias/).

| Herramienta | Regla o métrica | Antes (`main`) | Después (S1) | Observación |
|---|---|---|---|---|
| ruff | `E501` línea demasiado larga | 928 | 972 | Las rutas de importación nuevas (`modulos.<ctx>...`) son más largas |
| ruff | `PLR2004` valores mágicos | 115 | 115 | Se concentran en el motor OMR |
| ruff | `PLR0913` demasiados argumentos | 18 | 19 | `CalculoResultadosRepositorio._calcular_cartilla` recibe ahora el calificador |
| radon | Bloques con complejidad C o peor | 23 (media C=16.5) | 23 (media C=16.5) | `_resumen_consolidado` E(35) y `_marca_dominante_verificable` E(32) |
| bandit | `B608` SQL armado con *f-strings* (Medium) | 11 | 11 | Nombres de tabla tomados de una lista blanca, sin datos del usuario |
| Revisión manual + prueba propia | Imports prohibidos entre contextos o capas | **9** | **0** | 5 módulo→módulo, 3 núcleo web→dominio o infraestructura, 1 presentación→dominio; los módulo→módulo y núcleo→módulo los vigila `tests/test_arquitectura.py` |
| Script propio | SQL que usa tablas de otro módulo | 74 | 74 | Objetivo de la semana 2 (modularización física) |

La modularización lógica no cambia las métricas *locales* (es un movimiento de código). Sí elimina las
dependencias que violaban DDD y Clean Architecture, que las herramientas de reglas por archivo no detectan. Por
eso la práctica pide complementar con una revisión manual.

## 2. Reporte de *design smells* y *architectural smells* (B.3 y entregable 7)

Los responsables son una propuesta según la autoría de cada contexto en el historial de git. Se ajustan al
asignar las tareas en GitHub Projects.

| # | Categoría | Descripción | Módulo o componente | Responsable | Prioridad | Estrategia de rediseño | Estado |
|---|---|---|---|---|---|---|---|
| 1 | Clean Architecture (*architectural*: organización por capas técnicas) | Paquetes `dominio/`, `aplicacion/`, `infraestructura/` y `presentacion/` globales: cada funcionalidad está repartida en cuatro carpetas y cualquier archivo puede importar cualquier otro | Sistema completo | AlessandroDS3 | Alta | *Package by feature*: `modulos/<contexto>/{dominio,aplicacion,infraestructura,presentacion}` + `compartido/` | ✅ S1 |
| 2 | DDD (dependencia directa entre contextos) | `diseno_evaluaciones.dominio.revision_clave` y dos servicios importan `banco_preguntas.dominio.letra` | Diseño de Evaluaciones, Evaluación | AlessandroDS3 | Alta | Las letras A–E son lenguaje publicado común: se movieron al *shared kernel* `compartido/dominio/letra.py` | ✅ S1 |
| 3 | DDD (fuga del modelo de dominio) | `evaluacion/.../calculo_resultados_repositorio` importa `ConjuntoCalificacion` y `ESTADOS_CON_CLAVE` del dominio de Diseño | Evaluación → Diseño | Jesus | Alta | Cada módulo expone un `contrato.py`; Evaluación importa solo `modulos.diseno_evaluaciones.contrato` | ✅ S1 |
| 4 | SOLID (SRP/DIP): lógica de negocio en infraestructura | El repositorio SQL invoca la regla de dominio `calificar()` | Evaluación | Jesus | Alta | La regla se inyecta desde la capa de aplicación (`CalculoResultadoAppService(calificador=calificar)`, patrón *Strategy*); el repositorio solo persiste | ✅ S1 |
| 5 | Clean Architecture (regla de dependencias) | El controlador web de evaluación importa `decodificar_lectura` del dominio | Evaluación | XXGianX | Media | Se expone `ImportacionCartillasAppService.lectura()`; la presentación solo habla con la aplicación | ✅ S1 |
| 6 | Clean Architecture (presentación → infraestructura) | `soporte_web` (presentación) importa `infraestructura.archivos.validador_imagenes`, y `rutas_web` importa el dominio de identidad | Núcleo web | Claudia | Media | El validador pasa al kernel `compartido/infraestructura/`; la autorización se consume vía `identidad_acceso.contrato` | ✅ S1 |
| 7 | *Hub-like dependency* / estructura densa | `app.py` importaba 30 clases concretas de las cuatro capas para cablear todo el sistema | Raíz de composición | AlessandroDS3 | Media | Cada módulo arma sus dependencias en `modulo.py` (`construir_servicios`, `registrar`); `app.py` solo recorre `MODULOS` | ✅ S1 |
| 8 | Código muerto / modelo anémico | 8 clases vacías generadas desde UML (`Cuadernillo`, `ItemExamen`, `PesoEje`, `ResultadoPregunta`...) sin ningún uso | Diseño, Evaluación | AlessandroDS3 | Baja | Eliminadas; el modelo real vive en los agregados y puertos existentes | ✅ S1 |
| 9 | Interfaz ambigua (*service locator*) | `ServiciosWeb` expone 15 servicios tipados como `Any`; cualquier controlador puede pedir cualquiera | Núcleo web | Claudia | Media | Cada módulo recibe solo sus servicios en `registrar`; en S3 la UI compone datos por la API pública | ⏳ S3 |
| 10 | DDD: base de datos compartida (*shared database*) | 74 consultas SQL usan tablas de otro contexto (JOIN `examenes`–`areas`, `usuarios`–`docentes`, etc.) | Todos los repositorios | Todo el equipo | Alta | Propiedad de tablas por módulo + consultas entre módulos solo a través de puertos de contrato (sin JOIN entre esquemas) | ⏳ S2 |
| 11 | Duplicación (*shared kernel* con consulta de negocio) | `RepositorioSQL.examenes()` (JOIN `examenes`+`areas`) está en el kernel y se repite en cargas, lecturas y publicación | Kernel, Evaluación, Publicación | ElyudCalcina | Media | Un solo puerto `CatalogoExamenes` publicado por Diseño de Evaluaciones | ⏳ S2 |
| 12 | Reglas de negocio en la base de datos | Publicación (`sp_publicar_examen`) y fijación de estructuras (más de 30 *triggers*) viven en MySQL, fuera del dominio | Publicación, Diseño | ElyudCalcina | Media | Documentar las reglas; el dominio replica la regla del ranking (`ClasificadorRanking`) y se prueba con pruebas unitarias | ⏳ continuo |
| 13 | Acoplamiento cliente-servidor | Los controladores devuelven HTML (Jinja) y autentican con cookie de sesión: ni una SPA ni una app móvil pueden reutilizar la lógica | Presentación | MndyTingles.Tg | Alta | API REST JSON por módulo + JWT + cliente SPA | ⏳ S2/S3 |
| 14 | Composición de módulos en la UI | La página de resultados del coordinador (módulo Evaluación) usa el servicio de Publicación (`servicios.publicacion.ranking`) | Evaluación → Publicación | XXGianX | Media | Cada API devuelve solo datos de su módulo; el cliente compone las vistas | ⏳ S3 |
| 15 | Método largo / complejidad ciclomática | `_resumen_consolidado` E(35), `_marca_dominante_verificable` E(32), `corregir_cuadricula_local` D(25) | Motor OMR (infraestructura de Evaluación) | Jesus | Baja | *Extract method* por etapa; queda aislado detrás del puerto `ILectorCartillas` | 📋 backlog |
| 16 | Seguridad (SQL dinámico, B608) | SQL con *f-strings* para nombres de tabla o columna | Organización, Identidad, Banco | ehuarsam | Media | Verificado: los nombres provienen de diccionarios constantes (lista blanca) y los valores van como parámetros enlazados | ✅ revisado |
| 17 | Estado en memoria del proceso | `LimitadorIntentos` guarda los intentos fallidos en memoria: no funciona con varios procesos o instancias | Identidad | Claudia | Baja | Puerto de almacenamiento del limitador (Redis o tabla) cuando se despliegue con varias réplicas | 📋 backlog |
| 18 | Lista larga de parámetros | 19 funciones con más de 5 parámetros (`PLR0913`), sobre todo en repositorios | Varios | Todo el equipo | Baja | *Introduce parameter object* (por ejemplo, `DatosCorreccion`) | 📋 backlog |

¿Qué principios se violaban? **SOLID**: SRP (repositorio con regla de negocio) y DIP (aplicación y presentación
dependiendo de detalles concretos). **DDD**: límites de contexto atravesados por imports y por SQL. **Clean
Architecture**: regla de dependencias invertida (presentación → dominio o infraestructura).

## 3. Lenguaje ubicuo (B.4)

| Término | Significado en el negocio | Contexto dueño |
|---|---|---|
| Cuenta, usuario, rol | Persona que ingresa al sistema con uno o más roles: Estudiante, Docente, Coordinador, Director | Identidad y Acceso |
| Ciclo de preparación, grupo | Periodo académico de la academia y sus secciones | Organización Académica |
| Área académica | Ingenierías, Biomédicas, Sociales...; define qué examen rinde el estudiante | Organización Académica |
| Eje temático, materia | Agrupación de materias (por ejemplo, Matemática → Álgebra) | Organización Académica |
| Pregunta, versión de pregunta, alternativa | Ítem del banco; cada edición crea una versión sellada con alternativas A–E | Banco de Preguntas |
| Revisión de pregunta | Decisión del coordinador: aprobar o devolver con observación | Banco de Preguntas |
| Simulacro | Evento de evaluación con un examen por área | Diseño de Evaluaciones |
| Examen, versión de examen (A, B...) | Prueba de un área; sus versiones cambian el orden de las preguntas | Diseño de Evaluaciones |
| Clave (revisión de clave) | Respuestas correctas de una versión, numeradas por revisión | Diseño de Evaluaciones |
| Política de puntaje | Puntaje por materia y penalización por respuesta incorrecta | Diseño de Evaluaciones |
| Carga OMR, entrada de importación | Página escaneada recibida antes de registrarse como cartilla | Evaluación |
| Cartilla, lectura, corrección manual | Hoja de respuestas, su lectura óptica y las rectificaciones del coordinador | Evaluación |
| Participación | Un estudiante rinde un único examen por simulacro con una cartilla vigente | Evaluación |
| Cálculo de resultado, desglose | Calificación de una cartilla validada: correctas, incorrectas, en blanco y puntaje | Evaluación |
| Publicación, ranking | Versión vigente y visible de los resultados, ordenada con empates | Publicación y Ranking |

## 4. Módulos, modelo de dominio y contextos delimitados (B.5)

| Módulo (contexto delimitado) | Agregados y entidades | Servicios de aplicación | Interfaz web |
|---|---|---|---|
| `identidad_acceso` | CuentaUsuario, Rol, Autorizacion, PoliticaContrasena, LimitadorIntentos | CuentaUsuario, GestionUsuarios | login, elegir rol, usuarios |
| `organizacion_academica` | Estudiante, Docente, AreaAcademica, EjeTematico, Materia, Ciclo, Grupo, AsignacionAcademica | Estudiante, Organizacion, PanelPendientes | panel del coordinador, estudiantes, catálogos |
| `banco_preguntas` | **Pregunta** (agregado), VersionPregunta, Alternativa, RevisionPregunta | Pregunta, AutoriaPreguntas | banco del coordinador, preguntas del docente |
| `diseno_evaluaciones` | **Simulacro** (agregado), Examen, RevisionClave, ConjuntoCalificacion, DistribucionMateria | Simulacro, DisenoExamen | simulacros, espacio del examen, configuración y claves |
| `evaluacion` | **ImportacionCartillas**, **Participacion** (agregados), Cartilla, LecturaCartilla, CalculoResultado | ImportacionCartillas, RevisionLecturas, CalculoResultado | cartillas, lecturas, resultados |
| `publicacion_ranking` | **PublicacionExamen** (agregado), EntradaPublicada, ClasificadorRanking | PublicacionExamen, ResultadosEstudiante | publicación, reportes, panel del director, panel del estudiante |
| `compartido` (*shared kernel*) | `Letra` (A–E), `RepositorioSQL`, validador de imágenes, soporte web | — | plantilla base, menú del examen |

**¿Y si dos módulos necesitan la misma entidad?** Cada contexto tiene su **propio modelo** con solo lo que
necesita. Por ejemplo, *Estudiante* completo (datos personales, historial de área y grupo) vive en
Organización Académica. Evaluación solo necesita `id_estudiante` + código + nombre para identificar una
cartilla, y Publicación solo el nombre para el ranking. No se comparten clases: se comparten **identificadores**
y lo que publica cada `contrato.py`. Lo mismo ocurre con *Examen*: Diseño gestiona su estructura y Evaluación
solo pregunta "¿tiene clave confirmada?" mediante `ESTADOS_CON_CLAVE`.

### Mapa de contextos

```mermaid
flowchart LR
    IA[Identidad y Acceso] -->|Rol, puede_acceder<br/>Open Host Service| OA[Organización Académica]
    IA --> BP[Banco de Preguntas]
    IA --> DE[Diseño de Evaluaciones]
    IA --> EV[Evaluación]
    IA --> PR[Publicación y Ranking]
    OA -->|id_area, id_materia| BP
    OA -->|id_area, id_ciclo| DE
    BP -->|id_version_pregunta| DE
    DE -->|ConjuntoCalificacion<br/>ESTADOS_CON_CLAVE| EV
    EV -->|resultados calculados| PR
    SK[(compartido:<br/>Letra, RepositorioSQL)] -.Shared Kernel.- BP & DE & EV
```

## 5. Modularización lógica realizada (B.5)

Antes (*package by layer*):

```text
Sistema_Academico/
├── dominio/{identidad_acceso,organizacion_academica,banco_preguntas,...}
├── aplicacion/{servicios,puertos}           ← 14 servicios de 6 contextos mezclados
├── infraestructura/{persistencia/repositories,archivos,seguridad,vision}
└── presentacion/{controllers,vistas}
```

Después (*package by feature*, monolito modular):

```text
Sistema_Academico/
├── app.py                         ← raíz de composición: recorre MODULOS
├── compartido/                    ← shared kernel (Letra, RepositorioSQL, soporte web)
├── modulos/
│   ├── identidad_acceso/
│   │   ├── contrato.py            ← lo ÚNICO importable por otros módulos
│   │   ├── modulo.py              ← construir_servicios() + registrar()
│   │   ├── dominio/  aplicacion/  infraestructura/  presentacion/web.py
│   ├── organizacion_academica/ ... banco_preguntas/ ... diseno_evaluaciones/
│   ├── evaluacion/  (incluye infraestructura/vision/addison_omr)
│   └── publicacion_ranking/
├── migraciones/                   ← scripts SQL incrementales
└── presentacion/vistas/           ← plantillas del cliente web actual
```

Se eliminaron las dependencias directas: un módulo solo importa `modulos.<otro>.contrato`. La regla está
automatizada en [`tests/test_arquitectura.py`](../../Sistema_Academico/tests/test_arquitectura.py) (26 casos):
contratos obligatorios, módulo → módulo solo por contrato, kernel → módulos solo por contrato, regla de capas
(dominio ← aplicación ← infraestructura/presentación) y dominio sin frameworks.

## 6. Evaluación de consistencia con los requisitos y DDD (B.6)

- Los requisitos funcionales no cambian: las 113 pruebas previas pasan sin modificar sus aserciones; solo cambian
  las rutas de importación.
- Cada módulo respeta la arquitectura en capas internamente (lo verifica la prueba de arquitectura).
- Pendiente para la semana 2: la base de datos sigue compartida (74 referencias SQL a tablas ajenas). La
  modularización es **lógica**, todavía no **física**.

## 7. Pruebas unitarias (B.7)

```powershell
cd Sistema_Academico
..\.venv\Scripts\python.exe -m pytest tests -q
```

Resultado: **139 pruebas pasan** (113 funcionales + 26 de arquitectura), sin base de datos y con dobles de prueba
(`RepositorioFalso`, `ServicioFalso`).

## 8. Tareas para GitHub Projects (A)

El tablero (plantilla Kanban: TO-DO → CURRENT ITERATION → IN PROGRESS → FIX VALIDATION → DONE) y los issues de
cada smell se crean con [`docs/github/crear_tareas.ps1`](../github/crear_tareas.ps1). Cada commit referencia su
issue con `Fix #<n>`.
