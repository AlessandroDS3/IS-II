# language: es
Característica: Revisión de preguntas (módulo Banco de Preguntas)

  Antecedentes:
    Dado que la API está en ejecución con datos de demostración

  Escenario: El coordinador filtra las preguntas en revisión
    Dado que inicié sesión como "coordinador"
    Cuando envío una petición GET a "/api/v1/preguntas?estado=REVISION"
    Entonces el código de respuesta es 200
    Y el campo "preguntas" de la respuesta tiene 2 elementos

  Escenario: Aprobar una pregunta en revisión
    Dado que inicié sesión como "coordinador"
    Cuando envío una petición POST a "/api/v1/preguntas/1/revision" con el cuerpo:
      """
      {"version": 11, "accion": "aprobar"}
      """
    Entonces el código de respuesta es 200
    Y al consultar "/api/v1/coordinador/pendientes" el campo "preguntas" es "1"

  Escenario: Devolver una pregunta sin observación
    Dado que inicié sesión como "coordinador"
    Cuando envío una petición POST a "/api/v1/preguntas/2/revision" con el cuerpo:
      """
      {"version": 21, "accion": "devolver"}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "observación"

  Escenario: El docente consulta solo sus preguntas
    Dado que inicié sesión como "docente"
    Cuando envío una petición GET a "/api/v1/docente/preguntas"
    Entonces el código de respuesta es 200
    Y la respuesta es una lista con 3 elementos
