# language: es
Característica: Autenticación sin estado con JWT (semana 3: desacoplar el cliente del servidor)
  Como cliente SPA o aplicación móvil quiero autenticarme con un token
  para consumir la API sin depender de la sesión ni de las cookies del servidor.

  Antecedentes:
    Dado que la API está en ejecución con datos de demostración

  Escenario: Obtener un token con credenciales válidas
    Cuando envío una petición POST a "/api/v1/auth/token" con el cuerpo:
      """
      {"usuario": "coordinador", "contrasena": "Demo-2026"}
      """
    Entonces el código de respuesta es 200
    Y el campo "tipo" de la respuesta es "Bearer"
    Y el campo "expira_en" de la respuesta es "3600"

  Escenario: Consumir la API con el token y sin cookie de sesión
    Dado que obtuve un token como "coordinador"
    Cuando envío una petición GET a "/api/v1/estudiantes"
    Entonces el código de respuesta es 200

  Escenario: Un token alterado se rechaza
    Dado que obtuve un token como "coordinador"
    Y que el token fue alterado
    Cuando envío una petición GET a "/api/v1/estudiantes"
    Entonces el código de respuesta es 401
    Y el mensaje de error contiene "Token inválido"

  Escenario: El token de una cuenta desactivada deja de funcionar
    Dado que obtuve un token como "docente"
    Y que la cuenta "docente" fue desactivada
    Cuando envío una petición GET a "/api/v1/docente/preguntas"
    Entonces el código de respuesta es 401

  Escenario: El rol del token se respeta
    Dado que obtuve un token como "estudiante"
    Cuando envío una petición GET a "/api/v1/estudiantes"
    Entonces el código de respuesta es 403
