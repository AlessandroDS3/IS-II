# language: es
Característica: Gestión de usuarios y acceso (módulo Identidad y Acceso)
  Como coordinador quiero administrar cuentas por la API REST
  para que el cliente web y móvil no dependan de páginas HTML.

  Antecedentes:
    Dado que la API está en ejecución con datos de demostración

  Escenario: Iniciar sesión con credenciales válidas
    Cuando inicio sesión como "coordinador" con la contraseña de demostración
    Entonces el código de respuesta es 200
    Y el campo "usuario.roles.0" de la respuesta es "COORDINADOR"

  Escenario: Iniciar sesión con contraseña incorrecta
    Cuando inicio sesión como "coordinador" con la contraseña "incorrecta"
    Entonces el código de respuesta es 401
    Y el mensaje de error contiene "incorrectos"

  Escenario: Consultar un recurso protegido sin sesión
    Cuando envío una petición GET a "/api/v1/usuarios"
    Entonces el código de respuesta es 401

  Escenario: Crear usuario con éxito
    Dado que inicié sesión como "coordinador"
    Cuando envío una petición POST a "/api/v1/usuarios" con el cuerpo:
      """
      {"username": "nuevo.docente", "nombres": "Rosa", "apellidos": "Ccama", "contrasena": "clave-2026", "roles": ["DOCENTE"]}
      """
    Entonces el código de respuesta es 201
    Y el campo "username" de la respuesta es "nuevo.docente"
    Y el módulo Organización Académica registró el perfil docente de "nuevo.docente"

  Escenario: Crear usuario sin éxito por contraseña débil
    Dado que inicié sesión como "coordinador"
    Cuando envío una petición POST a "/api/v1/usuarios" con el cuerpo:
      """
      {"username": "debil", "nombres": "A", "apellidos": "B", "contrasena": "corta", "roles": ["DOCENTE"]}
      """
    Entonces el código de respuesta es 400
    Y el mensaje de error contiene "8 caracteres"

  Escenario: Un estudiante no puede administrar usuarios
    Dado que inicié sesión como "estudiante"
    Cuando envío una petición GET a "/api/v1/usuarios"
    Entonces el código de respuesta es 403
