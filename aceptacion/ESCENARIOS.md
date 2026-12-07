# Casos de aceptación de la API académica

Cada colección corresponde a un módulo. Dentro de una colección, las carpetas agrupan funcionalidades y cada solicitud ejecuta un escenario. Los cuerpos, campos, archivos, variables y aserciones están en las colecciones importables. Las rutas de las tablas son relativas a `/api/v1`.

Las cuentas y los exámenes de prueba se preparan en un esquema temporal. El procedimiento de ejecución figura en el README del proyecto.

## Identidad y acceso

### Autenticación

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Iniciar sesión como coordinador | una cuenta activa de coordinador | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |
| Rechazar credenciales incorrectas | una contraseña inválida | `POST /auth/token` | HTTP 401. Se recibe el motivo en `error`. |

### Gestión de usuarios

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Crear usuario con éxito | un coordinador y un nombre de usuario nuevo | `POST /usuarios` | HTTP 201. Entrega el ID de la cuenta creada |
| Rechazar usuario duplicado | la misma cuenta creada en el escenario anterior | `POST /usuarios` | HTTP 409. Se recibe el motivo en `error`. |
| Verificar cuenta persistida | la cuenta registrada por el coordinador | `GET /usuarios` | HTTP 200. La lista contiene el usuario creado |
| Cambiar los roles de la cuenta creada | una cuenta docente creada por el coordinador | `PUT /usuarios/{{cuentaId}}/roles` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Asignar un rol reservado requiere dirección | una cuenta administrada por el coordinador | `PUT /usuarios/{{cuentaId}}/roles` | HTTP 403. Se recibe el motivo en `error`. |
| Entrar con la cuenta recién creada | la cuenta activa con su nuevo rol | `POST /auth/token` | HTTP 200. Obtiene el rol estudiante |
| Desactivar la cuenta de prueba | el ID de la cuenta creada | `PUT /usuarios/{{cuentaId}}/estado` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Invalidar acceso de la cuenta desactivada | un token emitido antes de la desactivación | `GET /mis-resultados` | HTTP 401. Se recibe el motivo en `error`. |

## Organización académica

### Autenticación

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Iniciar sesión como coordinador | una cuenta activa de coordinador | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |

### Matrícula de estudiantes

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Matrícula de estudiantes con acceso | un coordinador autenticado | `GET /estudiantes` | HTTP 200. Devuelve estudiantes |
| Solicitar datos sin autenticación | una petición sin token | `GET /estudiantes` | HTTP 401. Se recibe el motivo en `error`. |
| Registrar matrícula | un código de estudiante nuevo | `POST /estudiantes` | HTTP 201. Identificador positivo |
| Rechazar matrícula duplicada | un código ya matriculado | `POST /estudiantes` | HTTP 409. Se recibe el motivo en `error`. |
| Editar los nombres del estudiante | el estudiante recién matriculado | `PUT /estudiantes/{{alumno}}` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Confirmar edición de la ficha | la matrícula editada | `GET /estudiantes/{{alumno}}` | HTTP 200. La ficha contiene el nombre actualizado |
| Consultar grupos y áreas disponibles | un estudiante con matrícula activa | `GET /estudiantes/{{alumno}}/asignaciones` | HTTP 200. Devuelve opciones de área y de grupo |
| Rechazar asignación sin fecha | una matrícula sin fecha de inicio de asignación | `POST /estudiantes/{{alumno}}/asignaciones` | HTTP 400. Se recibe el motivo en `error`. |
| Rechazar vínculo con usuario inexistente | un nombre de usuario inexistente | `PUT /estudiantes/{{alumno}}/cuenta` | HTTP 400. Se recibe el motivo en `error`. |
| Desactivar estudiante | un estudiante activo recién matriculado | `PUT /estudiantes/{{alumno}}/estado` | HTTP 204. La operación se completa sin cuerpo de respuesta. |

### Organización de catálogos

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Crear un área académica | un código y nombre de área nuevos | `POST /catalogos` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Localizar área por código | el área creada por el coordinador | `GET /catalogos` | HTTP 200. El área figura en el catálogo |
| Editar área académica | el área de prueba registrada | `PUT /catalogos/{{idAreaNueva}}` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Desactivar área académica | el área de prueba editada | `PUT /catalogos/{{idAreaNueva}}/estado` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Rechazar una materia sin docente | una asignación sin identificador de docente | `PUT /asignaciones-docentes` | HTTP 400. Se recibe el motivo en `error`. |

## Banco de preguntas

### Autenticación

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Iniciar sesión como coordinador | una cuenta activa de coordinador | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |
| Iniciar sesión como docente | una cuenta activa de docente | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |

### Revisión de preguntas

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Revisión de preguntas con acceso | un coordinador autenticado | `GET /preguntas` | HTTP 200. Devuelve preguntas |
| Solicitar datos sin autenticación | una petición sin token | `GET /preguntas` | HTTP 401. Se recibe el motivo en `error`. |
| Rechazar filtro desconocido | un estado ajeno al catálogo de preguntas | `GET /preguntas?estado=FICTICIO` | HTTP 400. Se recibe el motivo en `error`. |

### Autoría docente

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Consultar materias y preguntas propias | un docente con materia asignada | `GET /docente/preguntas` | HTTP 200. Tiene una materia asignada |
| Registrar tema docente | un docente asignado a la materia del entorno | `POST /docente/temas` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Redactar borrador con imagen | un examen abierto y dos alternativas válidas | `POST /docente/preguntas` | HTTP 201. Obtiene el ID del borrador |
| Consultar la versión del borrador | el borrador propio recién creado | `GET /docente/preguntas/{{pregunta}}` | HTTP 200. El estado es borrador y conserva la imagen |
| Leer imagen propia | una imagen adjunta a la pregunta del docente | `GET /docente/imagenes/{{imagen}}` | HTTP 200. El contenido es una imagen PNG |
| Enviar el borrador a revisión | el docente conserva la versión consultada | `PUT /docente/preguntas/{{pregunta}}` | HTTP 200. Se conserva el ID de pregunta |
| Localizar la versión pendiente | una pregunta enviada a revisión | `GET /preguntas?estado=REVISION` | HTTP 200. La revisión aparece en el banco |
| Aprobar la versión pendiente | el coordinador conoce la versión vigente | `POST /preguntas/{{pregunta}}/revisiones` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Rechazar revisión repetida | la pregunta ya aprobada | `POST /preguntas/{{pregunta}}/revisiones` | HTTP 400. Se recibe el motivo en `error`. |
| Consultar imagen como coordinador | la imagen revisada por coordinación | `GET /preguntas/imagenes/{{imagen}}` | HTTP 200. |
| Consultar estadísticas docentes | un docente autenticado | `GET /docente/estadisticas` | HTTP 200. Devuelve estadísticas |

## Diseño de evaluaciones

### Autenticación

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Iniciar sesión como coordinador | una cuenta activa de coordinador | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |

### Programación de simulacros

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Programación de simulacros con acceso | un coordinador autenticado | `GET /simulacros` | HTTP 200. Devuelve simulacros |
| Solicitar datos sin autenticación | una petición sin token | `GET /simulacros` | HTTP 401. Se recibe el motivo en `error`. |
| Programar simulacro con un área | un ciclo activo y un área seleccionada | `POST /simulacros` | HTTP 201. Se genera el ID del simulacro |
| Rechazar una fecha inválida | una fecha que no corresponde a un día de calendario | `POST /simulacros` | HTTP 400. Se recibe el motivo en `error`. |
| Rechazar la misma área dos veces | un simulacro ya asociado al área | `POST /simulacros/{{sim}}/areas` | HTTP 400. Se recibe el motivo en `error`. |
| Localizar el examen generado | el simulacro recién creado | `GET /simulacros/{{sim}}` | HTTP 200. El examen pertenece al simulacro |
| Habilitar recepción de preguntas | el examen recién creado en borrador | `PUT /examenes/{{ex}}/recepcion` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Rechazar examen sin área | una solicitud sin área académica | `POST /examenes` | HTTP 400. Se recibe el motivo en `error`. |

### Configuración y claves

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Configurar examen con una pregunta aprobada | una versión de pregunta aprobada y una materia por 100 puntos | `PUT /examenes/{{ex}}/configuracion` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Consultar el cuadernillo aprobado | un examen configurado con una versión A | `GET /examenes/{{ex}}/configuracion` | HTTP 200. El examen está aprobado y tiene versión A |
| Rechazar clave con letra fuera de rango | una clave con respuesta Z | `POST /versiones/{{versionEx}}/claves` | HTTP 400. Se recibe el motivo en `error`. |
| Confirmar clave de la versión | una pregunta y la letra A válida | `POST /versiones/{{versionEx}}/claves` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Importar nueva revisión desde CSV | el archivo de una respuesta incluido en aceptacion | `POST /versiones/{{versionEx}}/claves/csv` | HTTP 204. La operación se completa sin cuerpo de respuesta. |

## Evaluación

### Autenticación

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Iniciar sesión como coordinador | una cuenta activa de coordinador | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |

### Revisión de lecturas

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Revisión de lecturas con acceso | un coordinador autenticado | `GET /lecturas` | HTTP 200. Devuelve lecturas |
| Solicitar datos sin autenticación | una petición sin token | `GET /lecturas` | HTTP 401. Se recibe el motivo en `error`. |

### Importación de cartillas

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Consultar carga del examen | el examen de prueba y su lectura controlada | `GET /cargas?examen={{examenEvaluar}}` | HTTP 200. La lectura está pendiente de revisar |
| Importar plantilla de cartilla | un archivo PNG y un examen distinto al de la lectura controlada | `POST /cargas` | HTTP 201. Se importa una página nueva |
| Omitir página duplicada | la misma plantilla ya importada en el examen | `POST /cargas` | HTTP 201. Se omite el duplicado |
| Localizar imagen importada | la carga de plantilla realizada por el coordinador | `GET /cargas?examen={{bancoId}}` | HTTP 200. Existe la entrada de la plantilla |
| Consultar historial de la carga | el ID de una página recién importada | `GET /cargas/{{imagenCarga}}` | HTTP 200. Incluye el estado de la entrada y el historial |
| Descargar la imagen privada de carga | un coordinador y un PNG importado | `GET /cargas/{{imagenCarga}}/imagen` | HTTP 200. La descarga es una imagen PNG |
| Rechazar reintento sin motivo | una carga existente sin motivo de reintento | `POST /cargas/{{imagenCarga}}/reintentos` | HTTP 400. Se recibe el motivo en `error`. |
| Rechazar reemplazo que no es imagen | un CSV en lugar de la foto de reemplazo | `PUT /cargas/{{imagenCarga}}/imagen` | HTTP 400. Se recibe el motivo en `error`. |
| Descartar página de prueba | la carga sin registrar y un motivo de descarte | `POST /cargas/{{imagenCarga}}/descarte` | HTTP 204. La operación se completa sin cuerpo de respuesta. |

### Identificación y validación de cartillas

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Identificar lectura controlada | una lectura revisable, un estudiante activo y una versión del examen | `PUT /cargas/{{cargaEvaluar}}/identificacion` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Registrar cartilla identificada | la identificación guardada del caso anterior | `POST /cargas/{{cargaEvaluar}}/registro` | HTTP 201. Se crea una cartilla |
| Consultar imagen de la cartilla registrada | el ID recibido en el registro | `GET /cartillas/{{cartilla}}/imagen` | HTTP 200. |
| Impedir validación con respuesta pendiente | la cartilla recién registrada todavía requiere revisión | `POST /cartillas/{{cartilla}}/validacion` | HTTP 400. Se recibe el motivo en `error`. |
| Consultar la respuesta detectada | el examen de la cartilla registrada | `GET /lecturas?examen={{examenEvaluar}}` | HTTP 200. Contiene la respuesta de la cartilla |
| Confirmar la marca A | una respuesta detectada que requiere revisión | `POST /lecturas/{{lectura}}/correcciones` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Validar cartilla corregida | la única respuesta revisada por coordinación | `POST /cartillas/{{cartilla}}/validacion` | HTTP 204. La operación se completa sin cuerpo de respuesta. |

### Cálculo y revisión de resultados

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Calcular la calificación | una cartilla validada y una clave confirmada | `POST /examenes/{{examenEvaluar}}/calculos` | HTTP 200. Se calcula un nuevo resultado |
| Evitar duplicar el cálculo | un examen ya calificado | `POST /examenes/{{examenEvaluar}}/calculos` | HTTP 200. Se conservan los resultados vigentes |
| Localizar resultado calculado | un examen calificado | `GET /resultados?examen={{examenEvaluar}}` | HTTP 200. El resultado tiene 100 puntos |
| Consultar detalle de calificación | un resultado del examen de prueba | `GET /resultados/{{resultado}}?examen={{examenEvaluar}}` | HTTP 200. La única respuesta es correcta |
| Marcar resultado como revisado | el resultado calculado pendiente de revisión | `POST /resultados/{{resultado}}/revision` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Consultar pendientes del coordinador | una revisión de resultado ya terminada | `GET /pendientes` | HTTP 200. Hay resultados pendientes de publicación |

## Publicación y ranking

### Autenticación

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Iniciar sesión como coordinador | una cuenta activa de coordinador | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |
| Iniciar sesión como director | una cuenta activa de director | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |
| Iniciar sesión como estudiante | una cuenta activa de estudiante | `POST /auth/token` | HTTP 200. La cuenta obtiene un JWT Bearer con vencimiento |

### Ranking publicado

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Ranking publicado con acceso | un coordinador autenticado | `GET /ranking` | HTTP 200. Devuelve ranking |
| Solicitar datos sin autenticación | una petición sin token | `GET /ranking` | HTTP 401. Se recibe el motivo en `error`. |

### Publicación de resultados

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Rechazar publicación prematura | un examen sin cartillas vigentes revisadas | `POST /examenes/{{bancoId}}/publicacion` | HTTP 409. Se recibe el motivo en `error`. |
| Publicar calificaciones revisadas | un examen con su cartilla validada y resultado revisado | `POST /examenes/{{examenPublicar}}/publicacion` | HTTP 204. La operación se completa sin cuerpo de respuesta. |
| Consultar la primera posición | el examen de prueba publicado | `GET /ranking?examen={{examenPublicar}}` | HTTP 200. El estudiante publicado ocupa el primer lugar |
| Exportar ranking CSV | un ranking publicado | `GET /examenes/{{examenPublicar}}/ranking.csv` | HTTP 200. El archivo contiene la cabecera y el estudiante |
| Exportar ranking Excel | un ranking publicado | `GET /examenes/{{examenPublicar}}/ranking.xlsx` | HTTP 200. La descarga es un libro Excel |

### Estadísticas de dirección

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Consultar indicadores institucionales | una directora autenticada y un examen publicado | `GET /direccion/estadisticas` | HTTP 200. El resumen incluye al estudiante publicado |
| Exportar informe de dirección | la cuenta con rol director | `GET /direccion/reporte.csv` | HTTP 200. El informe contiene su cabecera |
| Restringir estadísticas al director | un coordinador sin rol director | `GET /direccion/estadisticas` | HTTP 403. Se recibe el motivo en `error`. |

### Consulta personal de resultados

| Escenario | Dado | Cuando | Entonces |
|---|---|---|---|
| Consultar resultados propios | un estudiante vinculado a la calificación publicada | `GET /mis-resultados` | HTTP 200. La calificación aparece en la cuenta del estudiante |
| Consultar detalle personal publicado | el estudiante propietario del resultado | `GET /mis-resultados/{{resultadoPublicar}}` | HTTP 200. Se devuelve la respuesta de la única pregunta |
| Rechazar consulta de un resultado no visible | un resultado inexistente para este estudiante | `GET /mis-resultados/2147483647` | HTTP 404. Se recibe el motivo en `error`. |
