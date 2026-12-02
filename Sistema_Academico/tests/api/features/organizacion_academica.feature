# language: es
Característica: Gestión de estudiantes (módulo Organización Académica)

  Antecedentes:
    Dado que la API está en ejecución con datos de demostración
    Y que inicié sesión como "coordinador"

  Escenario: Listar estudiantes filtrando por apellido
    Cuando envío una petición GET a "/api/v1/estudiantes?q=quispe"
    Entonces el código de respuesta es 200
    Y la respuesta es una lista con 1 elementos
    Y el campo "0.codigo_estudiante" de la respuesta es "E001"

  Escenario: Registrar estudiante con éxito
    Cuando envío una petición POST a "/api/v1/estudiantes" con el cuerpo:
      """
      {"codigo": "E003", "nombres": "Carla", "apellidos": "Huanca", "dni": "70000003"}
      """
    Entonces el código de respuesta es 201
    Y al consultar "/api/v1/estudiantes?q=huanca" la respuesta es una lista con 1 elementos

  Escenario: Registrar estudiante sin éxito por datos obligatorios
    Cuando envío una petición POST a "/api/v1/estudiantes" con el cuerpo:
      """
      {"codigo": "", "nombres": "Sin", "apellidos": "Codigo"}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "obligatorios"

  Escenario: Consultar un estudiante inexistente
    Cuando envío una petición GET a "/api/v1/estudiantes/999"
    Entonces el código de respuesta es 404

  Escenario: El panel del coordinador compone los pendientes de cada módulo
    Cuando envío una petición GET a "/api/v1/coordinador/pendientes"
    Entonces el código de respuesta es 200
    Y el campo "preguntas" de la respuesta es "2"
    Y el campo "lecturas" de la respuesta es "1"
