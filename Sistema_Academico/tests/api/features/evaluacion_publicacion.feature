# language: es
Característica: Calificación y publicación de resultados (módulos Evaluación y Publicación y Ranking)

  Antecedentes:
    Dado que la API está en ejecución con datos de demostración
    Y que inicié sesión como "coordinador"

  Escenario: Calcular los resultados de las cartillas validadas
    Cuando envío una petición POST a "/api/v1/examenes/10/calculo" con el cuerpo:
      """
      {}
      """
    Entonces el código de respuesta es 200
    Y el campo "resultados_calculados" de la respuesta es "1"
    Y al consultar "/api/v1/examenes/10/resultados" el campo "0.puntaje" es "1.75"

  Escenario: No se valida una cartilla con lecturas pendientes
    Cuando envío una petición POST a "/api/v1/cartillas/501/validacion" con el cuerpo:
      """
      {}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "requieren revisión"

  Escenario: Corregir una lectura exige un motivo
    Cuando envío una petición POST a "/api/v1/respuestas/5012/correccion" con el cuerpo:
      """
      {"resolucion": "MARCA_UNICA", "marca": "B"}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "motivo"

  Escenario: Flujo completo: corregir, validar, calcular, revisar y publicar
    Cuando envío una petición POST a "/api/v1/respuestas/5012/correccion" con el cuerpo:
      """
      {"resolucion": "MARCA_UNICA", "marca": "B", "motivo": "Doble marca, se confirma B"}
      """
    Y envío una petición POST a "/api/v1/cartillas/501/validacion" con el cuerpo:
      """
      {}
      """
    Y envío una petición POST a "/api/v1/examenes/10/calculo" con el cuerpo:
      """
      {}
      """
    Entonces el campo "resultados_calculados" de la respuesta es "2"
    Cuando reviso todos los resultados del examen 10
    Y envío una petición POST a "/api/v1/examenes/10/publicacion" con el cuerpo:
      """
      {}
      """
    Entonces el código de respuesta es 201
    Y al consultar "/api/v1/examenes/10/ranking" el campo "0.estudiante" es "Luis Mamani"

  Escenario: Publicar sin resultados revisados
    Cuando envío una petición POST a "/api/v1/examenes/10/publicacion" con el cuerpo:
      """
      {}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "revisados"

  Escenario: El estudiante solo ve resultados publicados
    Dado que inicié sesión como "estudiante"
    Cuando envío una petición GET a "/api/v1/estudiante/resultados"
    Entonces el código de respuesta es 200
    Y la respuesta es una lista con 0 elementos
