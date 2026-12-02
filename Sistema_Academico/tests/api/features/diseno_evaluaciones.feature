# language: es
Característica: Simulacros y exámenes (módulo Diseño de Evaluaciones)

  Antecedentes:
    Dado que la API está en ejecución con datos de demostración
    Y que inicié sesión como "coordinador"

  Escenario: Listar simulacros con el nombre del ciclo y del área
    Cuando envío una petición GET a "/api/v1/simulacros"
    Entonces el código de respuesta es 200
    Y el campo "simulacros.0.ciclo" de la respuesta es "Ciclo 2026-II"

  Escenario: Crear simulacro con éxito
    Cuando envío una petición POST a "/api/v1/simulacros" con el cuerpo:
      """
      {"nombre": "Simulacro de enero", "fecha": "2027-01-15", "ciclo": 1, "areas": [1, 2]}
      """
    Entonces el código de respuesta es 201

  Escenario: Crear simulacro sin éxito por áreas repetidas
    Cuando envío una petición POST a "/api/v1/simulacros" con el cuerpo:
      """
      {"nombre": "Simulacro repetido", "fecha": "2027-01-15", "ciclo": 1, "areas": [1, 1]}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "áreas"

  Escenario: Consultar la siguiente etapa del examen
    Cuando envío una petición GET a "/api/v1/examenes/10/resumen"
    Entonces el código de respuesta es 200
    Y el campo "siguiente_etapa.etapa" de la respuesta es "banco_preguntas"

  Escenario: Registrar una clave con una letra inválida
    Cuando envío una petición POST a "/api/v1/versiones/100/clave" con el cuerpo:
      """
      {"respuestas": {"1": "A", "2": "Z"}, "motivo": "Corrección de la clave"}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "entre A y E"
